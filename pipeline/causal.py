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
                   bytes=int(d.get("bytesOut", 0)), accepted=d.get("action", "ACCEPT") == "ACCEPT", ingested=ing)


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
def fw_sessions(path, name):
    """Firewall sessions with t_new and t_reply (first time the firewall had evidence of a reply), by conntrack id.
    Orphan UPDATE/DESTROY events (session began before logging) start a session flagged pre_existing."""
    ses, done = {}, []
    with open(path, errors="replace") as fh:
        for line in fh:
            e = parse_line(line)
            if not e:
                continue
            fid = (e["id"], e["key"]) if e["id"] else e["key"]
            s = ses.get(fid)
            if s is None or (e["ev"] == "NEW" and s["closed"]):       # conntrack id reuse after DESTROY
                if s is not None:
                    done.append(s)
                s = ses[fid] = dict(key=e["key"], fw=name, t_new=e["t"], t_reply=None, closed=False,
                                    pre_existing=e["ev"] != "NEW")
            replied = (e["ev"] == "UPDATE" and not e["unreplied"]) or e["assured"] or \
                      (e["ev"] == "DESTROY" and e["bytes_reply"] > 0)
            if replied and s["t_reply"] is None:
                s["t_reply"] = e["t"]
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
            if s["t_new"] > now:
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
            out.append(dict(key=key, fw="deny", t_new=t, t_reply=t, closed=True, pre_existing=False))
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
    return t, {f: get(f) for f in ("invalid_drop", "allowed_new", "conn_new", "inv_app_db", "inv_app_onprem",
                                   "cn_app_db", "cn_app_onprem")
               if f in present or f in ("invalid_drop", "allowed_new")}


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


def build(run_dir, window=60.0, spoke_cidr="10.0.1.0/24", lateness=LATENESS, drop_fn=None, emulate_unique=False,
          pre_fn=None):
    """emulate_unique: for runs recorded before protocol v3 (no per-pair unique counter), emulate the counter from the
    complete firewall log BEFORE any replay degradation (in healthy recorded runs the log is complete). Only for replay
    studies; never used on v3 runs."""
    meta = load_meta_v2(run_dir)
    online = drop_fn is None and pre_fn is None      # replay studies keep the offline session view (Sec. 8.12)
    if online:
        fidx, ridx = flow_index(run_dir, spoke_cidr)
        flows = []
        for k, recs in fidx.items():                  # first-record view, only to index keys by pair and time
            flows += [dict(key=k, start=r["start"], ingested=r["ingested"]) for r in recs]
    else:
        flows = flow_sessions(run_dir, spoke_cidr)
    fw = []
    for n in ("nva1", "nva2"):
        fw += fw_sessions(os.path.join(run_dir, f"fw_{n}.log"), n)
    denies = deny_sessions(run_dir)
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
        flows, fw = drop_fn(flows, fw)
    fw += denies
    logged_by_pair = defaultdict(list)          # forwarded or denied NEW events per pair (v3 completeness numerator)
    for x in fw:
        p = _pair_of(x["key"])
        if p and not x["pre_existing"]:
            logged_by_pair[p].append(x["t_new"])
    for p in logged_by_pair:
        logged_by_pair[p].sort()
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
                    fw_no_reply = not (m["t_reply"] is not None and m["t_reply"] <= T)
                    halfopen += fw_no_reply
                    # the reply reached the app (flow log) although the firewall never saw it: return path bypassed it
                    halfopen_byp += fw_no_reply and f["reply_ingested"] is not None and f["reply_ingested"] <= T
                    on2 += m["fw"] == "nva2"
            n = len(cur)
            cov = matched / n if n else None
            drops = delta(ct, cv["invalid_drop"], w0, w1, T)
            pc = "inv_" + pair.replace(">", "_")
            drops_pair = delta(ct, cv[pc], w0, w1, T) if pc in cv else drops   # v2: per-pair counter exists
            ctr = delta(ct, cv["conn_new" if use_unique else "allowed_new"], w0, w1, T)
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
                N_p, sa, sb = delta_span(ct, cv[cname], w0, w1, T)
                L_p = bisect_right(lp, sb) - bisect_right(lp, sa)
            elif emulate_unique:
                ep = emu.get(pair, [])
                N_p = bisect_left(ep, w1) - bisect_left(ep, w0) if ct[-1] >= w1 - 5 else None
            else:
                N_p = None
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


def properties(df):
    """Per-window verdict on the two properties: waypoint (coverage) and continuity (state signals)."""
    way = (df.coverage_adj < 0.95).values
    cont = ((df.fw_halfopen_frac > 0.2) | (df.invalid_drops > 100) | (df.share_shift > 0.3)).values
    return way.astype(int), cont.astype(int)
