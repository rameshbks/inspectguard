"""Causal (online) InspectGuard: evaluate every window only with telemetry that had arrived by its decision time.

For window w = [w0, w1) the decision is taken at T = w1 + LATENESS. At T the detector may use
  * flow-log records whose OCI ingestion time is <= T (the provider's real delivery delay is replayed),
  * firewall conntrack events with timestamp <= T (the collectors stream them in real time),
  * firewall counter samples with timestamp <= T.
Nothing observed after T can change the decision for w, so an alert issued at T is final.

Sessions (C5): forward records must be ACCEPTed and start in the workload subnet; a reverse record counts only if
ACCEPTed. Records of one 5-tuple separated by more than SESSION_GAP seconds are separate sessions (port reuse).
Each flow-log session is matched one-to-one to the closest unused firewall NEW event with the same 5-tuple within
MATCH_TOL seconds.

Signals per (window, pair) and two properties (C3):
  waypoint integrity   - coverage (corrected for firewall-log completeness when the completeness estimate is valid)
  stateful continuity  - half-open sessions (no reply evidence at the firewall by T), share shift, invalid drops
Missing telemetry yields state "degraded" rather than a healthy verdict (C4).
"""
import ipaddress
import json
import os
import re
from bisect import bisect_left, bisect_right
from collections import defaultdict
from datetime import datetime

import numpy as np
import pandas as pd

from pipeline.features import PAIR_NAME, label, load_meta, must_inspect_pairs, zone
from pipeline.parse import parse_line

LATENESS = float(os.environ.get("INSPECTGUARD_LATENESS", "90"))
MATCH_TOL = float(os.environ.get("INSPECTGUARD_MATCH_TOL", "30"))
SESSION_GAP = 30.0
PROTO = {6: "tcp", 17: "udp"}
MIN_COMPLETENESS = 0.5   # below this the firewall log is too incomplete to judge coverage -> degraded


# ---------------------------------------------------------------- flow logs
def flow_records(run_dir):
    """Yield dicts with key, start, end, bytes, accepted, ingested (epoch s) from the raw OCI download."""
    raw = json.load(open(os.path.join(run_dir, "flowlogs.json")))
    for it in raw.get("data", {}).get("results", []):
        lc = it.get("data", {}).get("logContent", {})
        d, o = lc.get("data", {}), lc.get("oracle", {})
        if d.get("status", "OK") != "OK" or d.get("protocol") not in PROTO:
            continue
        ing = o.get("ingestedtime")
        ing = datetime.fromisoformat(ing.replace("Z", "+00:00")).timestamp() if ing else d["endTime"] + 60
        yield dict(key=(d["sourceAddress"], d["destinationAddress"], int(d["sourcePort"]), int(d["destinationPort"]),
                        PROTO[d["protocol"]]), start=float(d["startTime"]), end=float(d["endTime"]),
                   bytes=int(d.get("bytesOut", 0)), packets=int(d.get("packets", 0) or 0),
                   accepted=d.get("action", "ACCEPT") == "ACCEPT", ingested=ing)


def flow_index(run_dir, spoke_cidr):
    """Accepted flow records of app-originated 5-tuples (fwd) and their reverse records (rev), sorted by start."""
    spoke = ipaddress.ip_network(spoke_cidr)
    fwd, rev = defaultdict(list), defaultdict(list)
    for r in flow_records(run_dir):
        if not r["accepted"]:
            continue
        k = r["key"]
        if ipaddress.ip_address(k[0]) in spoke:
            fwd[k].append(r)
        else:
            rev[(k[1], k[0], k[3], k[2], k[4])].append(r)
    for d in (fwd, rev):
        for k in d:
            d[k].sort(key=lambda r: r["start"])
    return fwd, rev


def _group(k, recs, rv):
    groups, cur = [], [recs[0]]
    for r in recs[1:]:
        if r["start"] > max(x["end"] for x in cur) + SESSION_GAP:
            groups.append(cur); cur = [r]
        else:
            cur.append(r)
    groups.append(cur)
    out = []
    for g in groups:
        s, e = g[0]["start"], max(x["end"] for x in g)
        reps = [r for r in rv if s - 1 <= r["start"] <= e + SESSION_GAP]
        out.append(dict(key=k, start=s, end=e, ingested=min(x["ingested"] for x in g),
                        reply_ingested=min((r["ingested"] for r in reps), default=None)))
    return out


def flow_sessions(run_dir, spoke_cidr):
    """App-originated sessions from ALL records (offline view). Each: key, start, first_ingested, reply_ingested.
    The online detector uses sessions_at() instead, which groups only records already ingested at decision time."""
    fwd, rev = flow_index(run_dir, spoke_cidr)
    out = []
    for k, recs in fwd.items():
        out += _group(k, recs, rev.get(k, []))
    return out


def sessions_at(fwd, rev, keys, w0, w1, T):
    """Causal session view at decision time T: sessions starting in [w0, w1), grouped from the records of `keys` that
    were ingested by T (a record ingested later can neither split nor merge a session already reported)."""
    out = []
    for k in keys:
        recs = [r for r in fwd[k] if r["ingested"] <= T and r["start"] < w1]
        if not recs:
            continue
        rv = [r for r in rev.get(k, []) if r["ingested"] <= T]
        out += [x for x in _group(k, recs, rv) if w0 <= x["start"] < w1]
    return out


# ---------------------------------------------------------------- firewall logs
AVAIL_BOUND = 1.0      # F03: availability of an event without a recorded arrival = kernel time + 1 s (observed max 0.85 s)
# F04 sensitivity (review of Draft 4b): extra delay added to EVERY firewall event's availability and to every counter /
# accounting sample (usable only DELAY s after it was taken). Defaults 0 = the reported configuration.
FW_EXTRA = float(os.environ.get("IG_FW_EXTRA_DELAY", "0"))
CTR_DELAY = float(os.environ.get("IG_CTR_DELAY", "0"))
COUNTER_SCALE = float(os.environ.get("IG_COUNTER_SCALE", "1"))   # review F09: <1 = counter misses that share
_KTS = re.compile(r"\s*\[(\d+\.\d+)\]")


def arrival_map(path):
    """{kernel timestamp string: collector arrival time} from arrival_<nva>.txt next to fw_<nva>.log (v3 runs)."""
    p = os.path.join(os.path.dirname(path), "arrival_" + os.path.basename(path)[3:].replace(".log", ".txt"))
    out = {}
    if os.path.exists(p):
        for line in open(p):
            f = line.split()
            if len(f) >= 2:
                try:
                    out[f[1]] = float(f[0])
                except ValueError:
                    pass
    return out


def fw_sessions(path, name):
    """Firewall sessions with t_new and t_reply (first time the firewall had evidence of a reply), by conntrack id.
    Orphan UPDATE/DESTROY events (session began before logging) start a session flagged pre_existing.
    avail_new / avail_reply: when the collector had the event (recorded arrival, else kernel time + AVAIL_BOUND);
    the detector uses an event only if it was AVAILABLE by the decision time (F03)."""
    ses, done = {}, []
    arr = arrival_map(path)
    with open(path, errors="replace") as fh:
        for line in fh:
            e = parse_line(line)
            if not e:
                continue
            mk = _KTS.match(line)
            avail = arr.get(mk.group(1)) if mk else None
            avail = (max(e["t"], avail) if avail is not None else e["t"] + AVAIL_BOUND) + FW_EXTRA
            fid = (e["id"], e["key"]) if e["id"] else e["key"]
            s = ses.get(fid)
            if s is None or (e["ev"] == "NEW" and s["closed"]):       # conntrack id reuse after DESTROY
                if s is not None:
                    done.append(s)
                s = ses[fid] = dict(key=e["key"], fw=name, t_new=e["t"], t_reply=None, closed=False,
                                    pre_existing=e["ev"] != "NEW", avail_new=avail, avail_reply=None)
            replied = (e["ev"] == "UPDATE" and not e["unreplied"]) or e["assured"] or \
                      (e["ev"] == "DESTROY" and e["bytes_reply"] > 0)
            if replied and s["t_reply"] is None:
                s["t_reply"] = e["t"]; s["avail_reply"] = avail
            if e["ev"] == "DESTROY":
                s["closed"] = True
    return done + list(ses.values())


class Matcher:
    """One-to-one, closest-in-time matching of flow-log sessions to firewall NEW events."""
    def __init__(self, fw):
        self.idx = defaultdict(list)
        for s in fw:
            if not s["pre_existing"]:
                self.idx[s["key"]].append(s)
        for v in self.idx.values():
            v.sort(key=lambda s: s["t_new"])
        self.used = set()

    def match(self, f, now):
        best, bd = None, MATCH_TOL
        for s in self.idx.get(f["key"], []):
            if s.get("avail_new", s["t_new"]) > now:      # not yet received by the collector
                break
            d = abs(s["t_new"] - f["start"])
            if d <= bd and id(s) not in self.used:
                best, bd = s, d
        if best is not None:
            self.used.add(id(best))
        return best


def deny_sessions(run_dir):
    """Policy denies logged by nftables (IG-DENY): the firewall saw and judged these sessions, so they count as
    inspected. Retransmitted SYNs of one attempt (same 5-tuple within 5 s) are one session."""
    out, last = [], {}
    kv = re.compile(r"(SRC|DST|SPT|DPT|PROTO)=(\S+)")
    for n in ("nva1", "nva2"):
        p = os.path.join(run_dir, f"deny_{n}.log")
        if not os.path.exists(p):
            continue
        for line in open(p, errors="replace"):
            try:
                t = float(line.split()[0])
            except (ValueError, IndexError):
                continue
            d = dict(kv.findall(line))
            if d.get("PROTO") != "TCP" or "SPT" not in d:
                continue
            key = (d["SRC"], d["DST"], int(d["SPT"]), int(d["DPT"]), "tcp")
            if key in last and t - last[key] < 5:
                continue
            last[key] = t
            out.append(dict(key=key, fw="deny", t_new=t, t_reply=t, closed=True, pre_existing=False,
                            avail_new=t + AVAIL_BOUND + FW_EXTRA, avail_reply=t + AVAIL_BOUND + FW_EXTRA))
    return out


def load_meta_v2(run_dir):
    """meta.json with violations from packet-level ground truth (gt_episodes.json) when present (protocol v2);
    otherwise the audit-log ground truth of v1."""
    gt = os.path.join(run_dir, "gt_episodes.json")
    if not os.path.exists(gt):
        return load_meta(run_dir)
    meta = json.load(open(os.path.join(run_dir, "meta.json")))
    meta["violations"] = [dict(pair=e["pair"], start=e["start"], end=e["end"] + 1.0, kind=e["property"])
                          for e in json.load(open(gt))["episodes"]]
    meta["ground_truth"] = "packet"
    return meta


# ---------------------------------------------------------------- counters
def counter_series(run_dir):
    rows = [json.loads(l) for l in open(os.path.join(run_dir, "counters.jsonl"))]
    t = np.array([r["t"] for r in rows])

    def get(field):
        return np.array([sum(r.get(n, {}).get(field, 0) for n in ("nva1", "nva2")) for r in rows])
    present = {k for r in rows[:5] for n in ("nva1", "nva2") for k in r.get(n, {})}
    out = {f: get(f) for f in ("invalid_drop", "allowed_new", "conn_new", "inv_app_db", "inv_app_onprem",
                               "cn_app_db", "cn_app_onprem")
           if f in present or f in ("invalid_drop", "allowed_new")}
    for f in ("cn_app_db", "cn_app_onprem"):            # per-appliance unique counters (v3.1 heartbeat)
        if f in present:
            for n in ("nva1", "nva2"):
                out[f"{f}@{n}"] = np.array([r.get(n, {}).get(f, 0) for r in rows])
    if COUNTER_SCALE != 1.0:                           # review F09 sensitivity: new-connection counters undercount
        for f in list(out):
            if f.startswith(("cn_app_", "conn_new", "allowed_new")):
                out[f] = out[f] * COUNTER_SCALE
    return t, out


def delta_span(t, v, a, b, now):
    """As delta(), also returning the sample times (ta, tb) the increase actually covers. The counters are sampled
    about once a second, so the increase covers (ta, tb] with ta <= a and tb <= b, not exactly [a, b)."""
    i0 = bisect_right(t, a) - 1
    i1 = bisect_right(t, min(b, now)) - 1
    if i0 < 0 or i1 <= i0 or t[i1] < b - 5:
        return None, a, b
    d = v[i1] - v[i0]
    return (d if d >= 0 else None), t[i0], t[i1]


def delta(t, v, a, b, now):
    """Counter increase over [a, b) using samples available by `now`; None if not observable."""
    i0 = bisect_right(t, a) - 1
    i1 = bisect_right(t, min(b, now)) - 1
    if i0 < 0 or i1 <= i0 or t[i1] < b - 5:
        return None
    d = v[i1] - v[i0]
    return d if d >= 0 else None          # counter reset -> unknown


# ---------------------------------------------------------------- build
def _pair_of(key):
    return PAIR_NAME.get((zone(key[0]), zone(key[1])))


# ---------------------------------------------------------------- F17: per-connection accounting (rule v3.2)
EST_MIN_PACKETS = 3      # a flow-log record must show at least this many packets
EST_MIN_DURATION = 20.0  # ... over at least this long, so two distinct 10-s accounting samples bracket it
EST_MIN_SESSIONS = 2     # alarm: >= 2 established sessions with traffic and no appliance packet increase
EST_MIN_SHARE = 0.5      # ... that are at least half of the pair's established sessions with traffic


def acct_series(run_dir):
    """{nva: (times[], {(src, sport, dst, dport): {sample_index: orig+reply packets}})} from acct_<nva>.log, or None."""
    out = {}
    for n in ("nva1", "nva2"):
        p = os.path.join(run_dir, f"acct_{n}.log")
        if not os.path.exists(p):
            continue
        times, table = [], defaultdict(dict)
        for line in open(p, errors="replace"):
            if line.startswith("### "):
                try:
                    times.append(float(line[4:]))
                except ValueError:
                    pass
                continue
            f = line.split()
            if len(f) == 6 and times:
                try:
                    table[(f[0], int(f[1]), f[2], int(f[3]))][len(times) - 1] = int(f[4]) + int(f[5])
                except ValueError:
                    pass
        out[n] = (np.array(times), table)
    return out or None


def est_counts(acct, recs, w0, w1, T):
    """Established sessions of one pair with flow-log traffic in [w0, w1) (records ingested by T), and how many of
    them show NO packet increase on any appliance over the record's interval although an appliance tracked them
    before the record started. Uses only accounting samples taken by T."""
    known = unins = 0
    seen = set()
    for r in recs:
        k = r["key"]; tk = (k[0], k[2], k[1], k[3])
        if tk in seen or r["ingested"] > T or r["end"] <= w0 or r["start"] >= w1:
            continue
        if r["packets"] < EST_MIN_PACKETS or r["end"] - r["start"] < EST_MIN_DURATION:
            continue
        deltas, tracked = [], False
        for n, (ts, table) in acct.items():
            hist = table.get(tk)
            if not hist:
                continue
            i0 = bisect_right(ts, r["start"]) - 1
            i1 = bisect_left(ts, r["end"])
            if i0 < 0 or i0 not in hist:
                continue                      # this appliance did not track the session before the record
            tracked = True
            if i1 >= len(ts) or ts[i1] > T or i1 <= i0:
                deltas.append(None); continue
            later = [hist[j] for j in range(i1, min(len(ts), i1 + 3)) if j in hist and ts[j] <= T]
            # entry no longer ESTABLISHED (closed normally, or expired) -> unknown, never "no increase"; a bypassed
            # session stays ESTABLISHED with frozen counters
            deltas.append((later[0] - hist[i0]) if later else None)
        if not tracked or any(d is None for d in deltas):
            continue
        seen.add(tk); known += 1
        unins += sum(d for d in deltas) == 0
    return known, unins


def est_active(recs, w0, w1, T, app_prefix="10.0.1."):
    """Review R03 (reporting only, not used by any rule): established-session candidates of one pair in [w0, w1):
    distinct app-originated 5-tuples with a flow record ingested by T that meets E's minimum packets and duration.
    est_known / est_active = A_E, the share of candidates with usable accounting evidence."""
    seen = set()
    for r in recs:
        k = r["key"]
        if r["ingested"] > T or r["end"] <= w0 or r["start"] >= w1:
            continue
        if r["packets"] < EST_MIN_PACKETS or r["end"] - r["start"] < EST_MIN_DURATION:
            continue
        if not str(k[0]).startswith(app_prefix):          # originating direction only, as est_counts matches it
            continue
        seen.add((k[0], k[2], k[1], k[3]))
    return len(seen)


_CACHE = {}


def _cached(fn, *args):
    """Per-process memo of parsed inputs (replay studies build the same run many times). Returns deep-enough copies:
    callers append to / filter these lists and the matcher keys on object identity, so dicts are copied too."""
    k = (fn.__name__,) + args
    if k not in _CACHE:
        if len(_CACHE) > 64:
            _CACHE.clear()
        _CACHE[k] = fn(*args)
    v = _CACHE[k]
    if isinstance(v, list):
        return [dict(x) for x in v]
    if isinstance(v, tuple) and len(v) == 2 and isinstance(v[0], dict):      # flow_index
        return tuple(defaultdict(list, {k_: [dict(r) for r in rs] for k_, rs in d.items()}) for d in v)
    return v


def build(run_dir, window=60.0, spoke_cidr="10.0.1.0/24", lateness=LATENESS, drop_fn=None, emulate_unique=False,
          pre_fn=None):
    """emulate_unique: for runs recorded before protocol v3 (no per-pair unique counter), emulate the counter from the
    complete firewall log BEFORE any replay degradation (in healthy recorded runs the log is complete). Only for replay
    studies; never used on v3 runs."""
    meta = load_meta_v2(run_dir)
    # online (causal) session view unless REALITY is changed by pre_fn (bypass/volume sensitivity replay).
    # Telemetry degradations (drop_fn) are applied to raw flow RECORDS before causal session assembly.
    online = pre_fn is None
    if online:
        fidx, ridx = _cached(flow_index, run_dir, spoke_cidr)
        if drop_fn:
            recs = [dict(r, _dir="f", _k=k) for k, rs in fidx.items() for r in rs] + \
                   [dict(r, _dir="r", _k=k) for k, rs in ridx.items() for r in rs]
            recs, fw_tmp = drop_fn(recs, [])
            fidx, ridx = defaultdict(list), defaultdict(list)
            for r in recs:
                (fidx if r["_dir"] == "f" else ridx)[r["_k"]].append(r)
            for d_ in (fidx, ridx):
                for k in d_:
                    d_[k].sort(key=lambda r: r["start"])
        flows = []
        for k, recs in fidx.items():                  # first-record view, only to index keys by pair and time
            flows += [dict(key=k, start=r["start"], ingested=r["ingested"]) for r in recs]
    else:
        flows = flow_sessions(run_dir, spoke_cidr)
    fw = []
    for n in ("nva1", "nva2"):
        fw += _cached(fw_sessions, os.path.join(run_dir, f"fw_{n}.log"), n)
    denies = _cached(deny_sessions, run_dir)
    if pre_fn:          # replay of a changed REALITY (bypass, volume): applied before the unique counter is emulated
        flows, fw = pre_fn(flows, fw)
    emu = defaultdict(list)
    if emulate_unique:
        for x in fw + denies:
            p = _pair_of(x["key"])
            if p and not x["pre_existing"]:
                emu[p].append(x["t_new"])
        for p in emu:
            emu[p].sort()
    if drop_fn:
        if online:
            _, fw = drop_fn([], fw)       # flow records were already degraded above
        else:
            flows, fw = drop_fn(flows, fw)
    fw += denies
    logged_by_pair = defaultdict(list)          # forwarded or denied NEW events per pair (v3 completeness numerator)
    logged_by_pair_nva = defaultdict(list)      # forwarded NEW events per (pair, appliance) (v3.1 heartbeat)
    for x in fw:
        p = _pair_of(x["key"])
        if p and not x["pre_existing"]:
            logged_by_pair[p].append(x["t_new"])
            if x["fw"] in ("nva1", "nva2"):
                logged_by_pair_nva[(p, x["fw"])].append(x["t_new"])
    for d_ in (logged_by_pair, logged_by_pair_nva):
        for p in d_:
            d_[p].sort()
    acct = acct_series(run_dir) if online else None
    fw_by_key = defaultdict(list)               # for the clock-offset diagnostic (v3.1)
    fw_avail = defaultdict(list)
    for x in sorted(fw, key=lambda x: x["t_new"]):
        if not x["pre_existing"] and x["fw"] != "deny":
            fw_by_key[x["key"]].append(x["t_new"]); fw_avail[x["key"]].append(x.get("avail_new", x["t_new"]))
    matcher = Matcher(fw)
    fwd_new = sorted(s["t_new"] for s in fw if not s["pre_existing"] and s["fw"] != "deny"
                     and zone(s["key"][0]) != "fw" and zone(s["key"][1]) != "fw")
    ct, cv = counter_series(run_dir)
    use_unique = "conn_new" in cv              # protocol v2: unique new connections; v1 runs: NEW-state packets
    inspect = must_inspect_pairs()
    t0, t1 = meta["t_start"], meta["t_start"] + meta["duration"]
    edges = np.arange(t0, t1 - window + 1e-9, window)
    by_pair = defaultdict(list)
    for f in flows:
        p = PAIR_NAME.get((zone(f["key"][0]), zone(f["key"][1])))
        if p in inspect and f["key"][4] == "tcp" and t0 <= f["start"] < t1:
            by_pair[p].append(f)
    rows = []
    pair_keys = defaultdict(set)
    if acct is not None:
        for k_ in fidx:
            p_ = _pair_of(k_)
            if p_:
                pair_keys[p_].add(k_)
    for pair in sorted(inspect):
        fl = sorted(by_pair[pair], key=lambda f: f["start"])
        fl_t = [f["start"] for f in fl]
        last_share = None
        for w0 in edges:
            w1 = w0 + window
            T = w1 + lateness
            if online:
                keys = {f["key"] for f in fl[bisect_left(fl_t, w0):bisect_left(fl_t, w1)] if f["ingested"] <= T}
                cur = sessions_at(fidx, ridx, keys, w0, w1, T)
            else:
                cur = [f for f in fl if w0 <= f["start"] < w1 and f["ingested"] <= T]
            matched = halfopen = halfopen_byp = on2 = 0
            for f in cur:
                m = matcher.match(f, T)
                if m:
                    matched += 1
                    fw_no_reply = not (m["t_reply"] is not None and m.get("avail_reply", m["t_reply"]) <= T)
                    halfopen += fw_no_reply
                    # the reply reached the app (flow log) although the firewall never saw it: return path bypassed it
                    halfopen_byp += fw_no_reply and f["reply_ingested"] is not None and f["reply_ingested"] <= T
                    on2 += m["fw"] == "nva2"
            n = len(cur)
            cov = matched / n if n else None
            # v3.1 clock diagnostic: offset of the nearest firewall NEW of the same 5-tuple within +-300 s
            offs = []
            for f in sorted(cur, key=lambda f: (f["start"], str(f["key"])))[:60]:   # deterministic sample
                ts = fw_by_key.get(f["key"])
                if ts:
                    i = bisect_left(ts, f["start"])
                    av = fw_avail[f["key"]]
                    cand = [ts[j] - f["start"] for j in (i - 1, i) if 0 <= j < len(ts) and av[j] <= T]
                    cand = [d_ for d_ in cand if abs(d_) <= 300]
                    if cand:
                        offs.append(min(cand, key=abs))
            clk_off = float(np.median(offs)) if len(offs) >= 5 else np.nan
            if acct is not None:                  # F17 established-session evidence (rule v3.2)
                recs = [r for k_ in pair_keys[pair] for r in fidx.get(k_, ()) if r["start"] < w1 and r["end"] > w0]
                est_known, est_unins = est_counts(acct, recs, w0, w1, T - CTR_DELAY)
                est_act = est_active(recs, w0, w1, T)
            else:
                est_known = est_unins = est_act = np.nan
            drops = delta(ct, cv["invalid_drop"], w0, w1, T - CTR_DELAY)
            pc = "inv_" + pair.replace(">", "_")
            drops_pair = delta(ct, cv[pc], w0, w1, T - CTR_DELAY) if pc in cv else drops   # v2: per-pair counter exists
            ctr = delta(ct, cv["conn_new" if use_unique else "allowed_new"], w0, w1, T - CTR_DELAY)
            logged = bisect_left(fwd_new, w1) - bisect_left(fwd_new, w0)
            kappa = min(1.0, logged / ctr) if ctr else None
            share = on2 / matched if matched else last_share
            shift = abs(share - last_share) if (share is not None and last_share is not None) else 0.0
            last_share = share if share is not None else last_share
            degraded = (drops is None) or (kappa is not None and kappa < MIN_COMPLETENESS)
            cov_adj = None if cov is None else (min(1.0, cov / kappa) if kappa and kappa >= MIN_COMPLETENESS else cov)
            # ---- protocol v3: per-pair completeness from the unique per-pair counter
            lp = logged_by_pair.get(pair, [])
            L_p = bisect_left(lp, w1) - bisect_left(lp, w0)
            cname = "cn_" + pair.replace(">", "_")
            if cname in cv:
                # completeness numerator over exactly the interval the counter increase covers (sample-aligned)
                N_p, sa, sb = delta_span(ct, cv[cname], w0, w1, T - CTR_DELAY)
                L_p = bisect_right(lp, sb) - bisect_right(lp, sa)
            elif emulate_unique:
                ep = emu.get(pair, [])
                N_p = bisect_left(ep, w1) - bisect_left(ep, w0) if ct[-1] >= w1 - 5 else None
            else:
                N_p = None
            # v3.1 per-appliance heartbeat: counter increase vs logged NEW events on each appliance
            per = {}
            for nv in ("nva1", "nva2"):
                cn_ = f"{cname}@{nv}"
                if cn_ in cv:
                    Nx, sa_, sb_ = delta_span(ct, cv[cn_], w0, w1, T - CTR_DELAY)
                    lx = logged_by_pair_nva.get((pair, nv), [])
                    per[nv] = (Nx, bisect_right(lx, sb_) - bisect_right(lx, sa_))
                else:
                    per[nv] = (None, None)
            rows.append(dict(
                run=meta["run_id"], scenario=meta["scenario"], seed=meta["seed"], kind=meta["kind"], pair=pair,
                t=w0, decision_t=T, n_new=n, matched=matched,
                coverage=1.0 if cov is None else cov, coverage_adj=1.0 if cov_adj is None else cov_adj,
                no_evidence=n == 0, fw_log_completeness=np.nan if kappa is None else kappa,
                fw_halfopen_frac=halfopen / matched if matched else 0.0,
                halfopen_bypass_frac=halfopen_byp / matched if matched else 0.0,
                nva2_share=share if share is not None else 0.0, share_shift=shift,
                invalid_drops=0 if drops is None else drops,
                invalid_drops_pair=0 if drops_pair is None else drops_pair, degraded=degraded,
                logged_pair=L_p, counter_pair=np.nan if N_p is None else N_p, drops_missing=drops_pair is None,
                N_nva1=np.nan if per["nva1"][0] is None else per["nva1"][0], L_nva1=per["nva1"][1],
                N_nva2=np.nan if per["nva2"][0] is None else per["nva2"][0], L_nva2=per["nva2"][1],
                clock_offset=clk_off, n_offsets=len(offs), est_known=est_known, est_uninspected=est_unins, est_active=est_act,
                label=label(meta, pair, w0, w1)))
    return pd.DataFrame(rows), meta


# ---------------------------------------------------------------- detectors
def rule(df, use_cov=True, use_half=True, use_share=True, use_drops=True, adj=True):
    c = df.coverage_adj if adj else df.coverage
    a = np.zeros(len(df), dtype=bool)
    if use_cov:
        a |= (c < 0.95).values
    if use_half:
        a |= (df.fw_halfopen_frac > 0.2).values
    if use_drops:
        a |= (df.invalid_drops > 100).values
    if use_share:
        a |= (df.share_shift > 0.3).values
    return a.astype(int)


def rule_v2(df):
    """Pre-specified on 2026-11-27 (PROTOCOL_v2.md) before the held-out runs.
    waypoint:   corrected coverage < 0.95
    continuity: drops on the pair > 100, OR reply bypassed the firewall (> 0.2 of matched sessions),
                OR firewall-share shift > 0.3 together with state-loss evidence (drops > 20)."""
    drops = df["invalid_drops_pair"] if "invalid_drops_pair" in df else df.invalid_drops
    way = df.coverage_adj < 0.95
    cont = (drops > 100) | (df.halfopen_bypass_frac > 0.2) | ((df.share_shift > 0.3) & (drops > 20))
    return way.values.astype(int), cont.values.astype(int), (way | cont).values.astype(int)


Z_ONE_SIDED = 2.326   # 99% one-sided


def wilson_upper(p, n, z=Z_ONE_SIDED):
    p, n = np.asarray(p, float), np.asarray(n, float)
    n = np.maximum(n, 1)
    c = p + z * z / (2 * n)
    r = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return np.minimum(1.0, (c + r) / (1 + z * z / n))


def rule_v21(df):
    """Protocol v2.1 (amended 2026-11-27 after the development stress test, before any held-out run was analysed).
    waypoint:   the 99% one-sided upper confidence bound of corrected coverage is below 0.95 (sample-size aware)
    continuity: pair drops > 100, OR (reply-bypass > 0.2 AND drops > 20), OR (share shift > 0.3 AND drops > 20)
    A real return-path bypass through a stateful firewall always produces invalid-state drops, so reply-bypass evidence
    alone (which lost reply events can fake) is not enough."""
    drops = df["invalid_drops_pair"] if "invalid_drops_pair" in df else df.invalid_drops
    way = (~df.no_evidence) & (wilson_upper(df.coverage_adj, df.n_new) < 0.95)
    cont = (drops > 100) | ((df.halfopen_bypass_frac > 0.2) & (drops > 20)) | ((df.share_shift > 0.3) & (drops > 20))
    return way.values.astype(int), cont.values.astype(int), (way | cont).values.astype(int)


def kappa_pair(df):
    """Per-pair log completeness L_p / N_p from the unique per-pair counter; 1 when the counter saw nothing (no log-loss
    evidence is possible then), NaN when the counter is missing."""
    N, L = df.counter_pair.astype(float), df.logged_pair.astype(float)
    k = np.where(N > 0, np.minimum(1.0, L / np.maximum(N, 1)), 1.0)
    return pd.Series(np.where(np.isnan(N), np.nan, k), index=df.index)


def waypoint_upper_v3(df, z=Z_ONE_SIDED):
    """Upper confidence bound of corrected coverage C~ = C / kappa_p, each ratio within its own time base:
      C = m / n         flow sessions starting in the window that matched a firewall event (flow-log cohort). Under random
                        firewall-log loss with retention r, m ~ Bin(n, c r), so the Wilson bound with n trials already
                        covers the variance that log loss adds;
      kappa_p = L / N   the pair's logged firewall connections per unique counted connection (firewall cohort).
    UB = Wilson(C, n) / kappa_p + z * C~ * sqrt((1 - kappa_p) / (kappa_p N))   (delta-method term for the noise in
    kappa_p; it is zero when the log is complete, where v3 reduces to the v2.1 bound). If the counter saw no connection
    (N = 0), kappa_p = 1: no log-loss evidence is possible and C itself is the estimate."""
    k = kappa_pair(df)
    n = df.n_new.astype(float); m = df.matched.astype(float); N = df.counter_pair.astype(float)
    C = np.where(n > 0, m / np.maximum(n, 1), 1.0)
    kk = np.where(k > 0, k, np.nan)
    Ct = C / kk
    ub = wilson_upper(C, n, z) / kk + z * Ct * np.sqrt(np.clip(1 - kk, 0, 1) / (kk * np.maximum(N, 1)))
    return pd.Series(ub, index=df.index), pd.Series(Ct, index=df.index), k


def rule_v3(df):
    """Protocol v3 verdict per window and pair: 'no_traffic', 'healthy', 'violation' or 'degraded'.
    waypoint:   upper bound (waypoint_upper_v3) below 0.95, given at least one flow session
    continuity: as v2.1, but the reply-bypass and share-shift terms are used only when kappa_p >= 0.5
    degraded:   per-pair unique counter or pair drop counter missing, or kappa_p < 0.5; alerts there are shown as
                'degraded' (not counted as detections or false alarms)."""
    ub, Ct, k = waypoint_upper_v3(df)
    D = df.invalid_drops_pair
    okk = (k >= MIN_COMPLETENESS).fillna(False)
    way = (df.n_new > 0) & (ub < 0.95) & k.notna()
    cont = (D > 100) | (okk & (df.halfopen_bypass_frac > 0.2) & (D > 20)) | (okk & (df.share_shift > 0.3) & (D > 20))
    degraded = k.isna() | (k < MIN_COMPLETENESS).fillna(True) | df.get("drops_missing", False)
    alert = way | cont
    state = np.where(alert & ~degraded, "violation", np.where(degraded, "degraded",
                     np.where((df.n_new == 0) & (D == 0), "no_traffic", "healthy")))
    return (way.values.astype(int), cont.values.astype(int), (alert & ~degraded).values.astype(int),
            alert.values.astype(int), state, ub.values, Ct.values, k.values)


CLOCK_TOL = 15.0       # v3.1: |firewall - flow-log| offset beyond half the 30-s match window makes coverage unknown
APPLIANCE_MIN = 5      # v3.1: an appliance with >= 5 counted connections must have logged >= half of them


def rule_v31(df):
    """Rule v3.1 (post-campaign, replay-evaluated; NOT the frozen rule): explicit verdict and reason for every
    pair-window, with independent health for the two properties.
      coverage  : unknown if the pair counter is missing, kappa_p < 0.5, an active appliance logged < 50% of its
                  counted connections (log/collector failure), or the firewall clock is offset > 15 s from flow
                  logs; otherwise W = Clopper-Pearson form of Eq. 1 < 0.95 (n > 0), or no_new_sessions (n = 0).
      continuity: unknown if the pair drop counter is missing; otherwise K as in v3 (H, S terms need kappa_p>=0.5).
      verdict   : violation if a reliable property alarms; degraded if any property is unknown and none alarms;
                  no_traffic if n = 0, N_p = 0 and D_p = 0; healthy otherwise. Missing evidence is never healthy."""
    from scipy.stats import beta
    n = df.n_new.values.astype(float); m = df.matched.values.astype(float)
    N = df.counter_pair.values; L = df.logged_pair.values
    k = np.where(np.isnan(N), np.nan, np.where(N > 0, np.minimum(1.0, L / np.maximum(N, 1)), 1.0))
    ks = np.where(np.isnan(k) | (k <= 0), 1e-9, k)
    cpu = np.where(m >= n, 1.0, beta.ppf(0.99, m + 1, np.maximum(n - m, 1)))
    Ct = (m / np.maximum(n, 1)) / ks
    U = cpu / ks + Z_ONE_SIDED * Ct * np.sqrt(np.clip(1 - ks, 0, None) / (ks * np.maximum(N, 1)))
    reasons = [[] for _ in range(len(df))]
    cov_unknown = np.zeros(len(df), bool)
    def flag(mask, why):
        for i in np.where(mask)[0]:
            reasons[i].append(why)
        return mask
    cov_unknown |= flag(np.isnan(N), "counter_missing")
    # review of Draft 5, F02: logs show new connections but the counter shows none -> contradictory populations;
    # coverage unknown instead of kappa_p = 1 (never occurred in the 52 + 16 runs; changes no reported verdict)
    cov_unknown |= flag((np.nan_to_num(N, nan=-1) == 0) & (np.nan_to_num(L) >= APPLIANCE_MIN), "counter_inconsistent")
    cov_unknown |= flag(~np.isnan(k) & (k < MIN_COMPLETENESS), "low_completeness")
    for nv in ("nva1", "nva2"):
        Nx = df[f"N_{nv}"].values; Lx = df[f"L_{nv}"].astype(float).values
        bad = ~np.isnan(Nx) & (Nx >= APPLIANCE_MIN) & (Lx < 0.5 * Nx)
        cov_unknown |= flag(bad, f"{nv}_log_missing")
    # flow evidence missing: the appliance counted >= APPLIANCE_MIN new connections of the pair but no flow session
    # was reported for the window (flow-log outage or ingestion delay) -> coverage unknown, never "no new sessions"
    cov_unknown |= flag((n == 0) & ~np.isnan(N) & (np.nan_to_num(N) >= APPLIANCE_MIN), "flow_evidence_missing")
    clk = df.clock_offset.values
    # trust the offset only if most sampled sessions have a nearby firewall event (true skew), not a few reused
    # 5-tuples among bypassed sessions
    share = df.n_offsets.values / np.maximum(np.minimum(n, 60), 1)
    cov_unknown |= flag(~np.isnan(clk) & (np.abs(clk) > CLOCK_TOL) & (share >= 0.5), "clock_offset")
    W = (n > 0) & (U < 0.95) & ~cov_unknown
    D = df.invalid_drops_pair.values
    cont_unknown = flag(df.drops_missing.values.astype(bool), "drop_counter_missing")
    okk = ~cov_unknown & ~np.isnan(k) & (k >= MIN_COMPLETENESS)
    K = ((D > 100) | (okk & (df.halfopen_bypass_frac.values > 0.2) & (D > 20))
         | (okk & (df.share_shift.values > 0.3) & (D > 20))) & ~cont_unknown
    alarm = W | K
    no_traffic = (n == 0) & (np.nan_to_num(N) == 0) & (D == 0)
    state = np.where(alarm, "violation", np.where(cov_unknown | cont_unknown, "degraded",
                     np.where(no_traffic, "no_traffic", "healthy")))
    for i in np.where(~alarm & ~cov_unknown & (n == 0) & ~no_traffic)[0]:
        reasons[i].append("no_new_sessions")
    for i in np.where(W)[0]:
        reasons[i].append("coverage_bound")
    for i in np.where(~W & ~cov_unknown & (n > 0) & (n < 30))[0]:
        reasons[i].append("low_power")          # healthy = no violation detected; < 30 sessions: weak test
    for i in np.where(K)[0]:
        reasons[i].append("pair_drops")
    return dict(way=W.astype(int), cont=K.astype(int), alert=alarm.astype(int), state=state, U=U, Ct=Ct, k=k,
                coverage_known=(~cov_unknown).astype(int), continuity_known=(~cont_unknown).astype(int),
                reason=[";".join(r) if r else "" for r in reasons])


def rule_v32(df):
    """Rule v3.2 = v3.1 plus the established-session test (review F17; frozen in PROTOCOL_S8.md before the S8 runs):
    E = est_uninspected >= 2 and >= half of the pair's established sessions with traffic. E is a coverage property
    (reported as waypoint, reason established_uninspected). Without accounting data (NaN) E is not evaluated."""
    r = rule_v31(df)
    ku = df.est_uninspected.values.astype(float) if "est_uninspected" in df else np.full(len(df), np.nan)
    kk = df.est_known.values.astype(float) if "est_known" in df else np.full(len(df), np.nan)
    E = ~np.isnan(ku) & (ku >= EST_MIN_SESSIONS) & (ku >= EST_MIN_SHARE * np.maximum(kk, 1))
    way = (r["way"] == 1) | E
    alert = way | (r["cont"] == 1)
    state = np.where(alert, "violation", r["state"])
    active = ~np.isnan(kk) & (kk > 0)                 # long-lived sessions carried traffic: not "no traffic"
    state = np.where((state == "no_traffic") & active, "healthy", state)
    reason = [(x + ";" if x else "") + "established_uninspected" if e else
              ((x + ";" if x else "") + "established_only" if (st == "no_traffic" and a) else x)
              for x, e, st, a in zip(r["reason"], E, r["state"], active)]
    return dict(r, way=way.astype(int), alert=alert.astype(int), state=state, reason=reason, est=E.astype(int))


def properties(df):
    """Per-window verdict on the two properties: waypoint (coverage) and continuity (state signals)."""
    way = (df.coverage_adj < 0.95).values
    cont = ((df.fw_halfopen_frac > 0.2) | (df.invalid_drops > 100) | (df.share_shift > 0.3)).values
    return way.astype(int), cont.astype(int)
