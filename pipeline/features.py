"""Reconcile flow records with firewall session records and build one feature vector per (window, zone pair).

Inputs per run directory (Tier B; Tier A produces the same files via pipeline/oci_flowlogs.py):
  flow_spoke.log, fw_nva1.log, fw_nva2.log, counters.jsonl, routes_*.log, meta.json
"""
import glob
import functools
import ipaddress
import json
import os
import subprocess
from bisect import bisect_left

import numpy as np
import pandas as pd

from pipeline.parse import read_flows

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INTENT_PATH = os.environ.get("INSPECTGUARD_INTENT", os.path.join(ROOT, "policy", "intent.json"))  # intent_oci.json for Tier A
INTENT = json.load(open(INTENT_PATH))
ZONES = {z: [ipaddress.ip_network(c) for c in cs] for z, cs in INTENT["zones"].items()}
PAIR_NAME = {tuple(v): k for k, v in INTENT["pairs"].items()}
FEATURES = ["n_new", "coverage", "coverage_adj", "fw_log_completeness", "unmatched", "unmatched_bytes_log", "noreply_frac", "fw_halfopen_frac",
            "nva2_share", "share_shift", "invalid_drops", "route_events", "coverage_delta"]
MATCH_TOL = float(os.environ.get("INSPECTGUARD_MATCH_TOL", "30"))
# seconds allowed between a flow's start in the flow log and at the firewall. Was 2 s; Oracle flow-log times are
# whole seconds and the firewall clock may drift, and the stress test showed 1 s of skew broke a 2 s window.
# A 5-tuple with an ephemeral client port does not repeat within 30 s, so the wider window does not mis-match.


@functools.lru_cache(maxsize=65536)
def zone(ip):
    a = ipaddress.ip_address(ip)
    for z, nets in ZONES.items():
        if any(a in n for n in nets):
            return z
    return None


def must_inspect_pairs():
    """Ask OPA (the single source of intent) which zone pairs must be inspected."""
    reps = INTENT["representatives"]
    res = set()
    for (s, d) in PAIR_NAME:
        q = subprocess.run(["opa", "eval", "-f", "raw", "-d", f"{ROOT}/policy/intent.rego", "-d", INTENT_PATH,
                            "-I", "data.inspectguard.intent.must_inspect"], input=json.dumps({"src": reps[s], "dst": reps[d]}),
                           capture_output=True, text=True)
        if q.stdout.strip() == "true":
            res.add(PAIR_NAME[(s, d)])
    return res


def pair_of(key):
    return PAIR_NAME.get((zone(key[0]), zone(key[1])))


def match_index(fw_flows):
    idx = {}
    for name, flows in fw_flows.items():
        for f in flows:
            idx.setdefault(f.key, []).append((f.t_new, name, f))
    for v in idx.values():
        v.sort(key=lambda x: x[0])
    return idx


def find_match(idx, f):
    cands = idx.get(f.key, [])
    ts = [c[0] for c in cands]
    i = bisect_left(ts, f.t_new - MATCH_TOL)
    if i < len(cands) and cands[i][0] <= f.t_new + MATCH_TOL:
        return cands[i]
    return None


def event_times(pattern):
    """Timestamps of route-change lines from `ip -ts monitor route` ("[2026-11-21T17:07:38.295960] ...")."""
    from datetime import datetime
    ts = []
    for p in glob.glob(pattern):
        for line in open(p, errors="replace"):
            if line.startswith("[") and "]" in line:
                try:
                    ts.append(datetime.fromisoformat(line[1:line.index("]")]).timestamp())
                except ValueError:
                    pass
    return sorted(ts)


def load_meta(run_dir):
    """meta.json with violation onsets taken from the cloud's own audit log when it is present (Tier A).

    The injector stamps a change after its last route-table update returns; the cloud starts applying the
    change at the first update, typically 30-45 s earlier. Ground truth therefore uses the first audited
    UpdateRouteTable of each change (within 120 s before the injector's stamp). Burst violations keep their
    length; span violations keep their end (the revert has finished by then)."""
    meta = json.load(open(os.path.join(run_dir, "meta.json")))
    audit = event_times(os.path.join(run_dir, "routes_oci.log"))
    if not audit or not meta.get("violations"):
        return meta
    stamps = [e["t"] for e in meta.get("events", []) if e.get("event") in ("apply", "revert")]

    def onset(t):
        near = [a for a in audit if t - 120 <= a <= t + 1]
        return min(near) if near else t

    out = []
    for v in meta["violations"]:
        v = dict(v)
        ev = next((t for t in stamps if abs(t - v["start"]) < 1e-3), None)
        if ev is not None:
            d = ev - onset(ev)
            span = any(abs(t - v["end"]) < 1e-3 for t in stamps)
            v["start"] -= d
            if not span:
                v["end"] -= d
        out.append(v)
    meta["violations"] = out
    meta["ground_truth"] = "audit"
    return meta


def build(run_dir, window=10.0, gated=True):
    meta = load_meta(run_dir)
    spoke = read_flows(f"{run_dir}/flow_spoke.log")
    fw = {n: read_flows(f"{run_dir}/fw_{n}.log") for n in ("nva1", "nva2")}
    idx = match_index(fw)
    inspect = must_inspect_pairs() if gated else set(PAIR_NAME.values())
    cnt = [json.loads(l) for l in open(f"{run_dir}/counters.jsonl")]
    routes = event_times(f"{run_dir}/routes_*.log")
    t0, t1 = meta["t_start"], meta["t_start"] + meta["duration"]
    edges = np.arange(t0, t1 - window + 1e-9, window)
    # Firewall log completeness per window: sessions written to the firewall logs vs the firewall's own counter of
    # new forwarded connections (an independent source). Lost log lines lower it; a bypass lowers both equally.
    fwd_new = sorted(f.t_new for fl_ in fw.values() for f in fl_ if zone(f.key[0]) != "fw" and zone(f.key[1]) != "fw")
    def allowed(c):
        return sum(c.get(k, {}).get("allowed_new", 0) for k in ("nva1", "nva2"))
    rows = []
    for pair in sorted(inspect):
        fl = [f for f in spoke if pair_of(f.key) == pair and f.key[4] == "tcp" and t0 <= f.t_new < t1]
        hist, last_share = [], None
        for w0 in edges:
            w1 = w0 + window
            cur = [f for f in fl if w0 <= f.t_new < w1]
            matched, unmatched_bytes, halfopen, on_nva2 = 0, 0, 0, 0
            for f in cur:
                m = find_match(idx, f)
                if m:
                    matched += 1
                    halfopen += 0 if m[2].replied else 1   # firewall saw no reply at all (a refused connection still replies)
                    on_nva2 += m[1] == "nva2"
                else:
                    unmatched_bytes += f.bytes_orig + f.bytes_reply
            n = len(cur)
            cov = matched / n if n else 1.0
            c_in = [c for c in cnt if w0 <= c["t"] < w1]
            c_prev = [c for c in cnt if c["t"] < w0]
            def inv(c):
                return sum(c.get(k, {}).get("invalid_drop", 0) for k in ("nva1", "nva2"))
            drops = (inv(c_in[-1]) - inv(c_prev[-1])) if c_in and c_prev else 0
            rev = sum(1 for t in routes if w0 <= t < w1)
            ctr = (allowed(c_in[-1]) - allowed(c_prev[-1])) if c_in and c_prev else 0
            logged = bisect_left(fwd_new, w1) - bisect_left(fwd_new, w0)
            completeness = min(1.0, logged / ctr) if ctr > 0 else 1.0
            prev = hist[-10:]
            share = on_nva2 / matched if matched else (last_share or 0.0)
            shift = abs(share - last_share) if last_share is not None else 0.0
            last_share = share
            rows.append(dict(
                run=meta["run_id"], scenario=meta["scenario"], seed=meta["seed"], pair=pair, t=w0,
                n_new=n, coverage=cov, fw_log_completeness=completeness,
                coverage_adj=min(1.0, cov / completeness) if completeness > 0 else cov, unmatched=n - matched, unmatched_bytes_log=np.log1p(unmatched_bytes),
                noreply_frac=(sum(1 for f in cur if not f.replied) / n) if n else 0.0,
                fw_halfopen_frac=halfopen / matched if matched else 0.0,
                nva2_share=share, share_shift=shift,
                invalid_drops=max(drops, 0), route_events=rev,
                coverage_delta=cov - (np.mean(prev) if prev else 1.0),
                label=label(meta, pair, w0, w1), kind=meta["kind"],
            ))
            hist.append(cov)
    return pd.DataFrame(rows)


def label(meta, pair, w0, w1):
    """1 if a violation span covers at least half of the window for this pair."""
    cover = 0.0
    for v in meta["violations"]:
        if v["pair"] == pair:
            cover += max(0.0, min(w1, v["end"]) - max(w0, v["start"]))
    return int(cover >= (w1 - w0) / 2)


def build_all(runs_glob, window=10.0):
    dfs = [build(d, window) for d in sorted(glob.glob(runs_glob)) if os.path.exists(f"{d}/meta.json")]
    return pd.concat(dfs, ignore_index=True) if dfs else pd.DataFrame()
