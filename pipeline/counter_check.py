"""Validate the v3 per-pair unique connection counters against the packet captures (protocol v3 Sec. 5).

  python3 -m pipeline.counter_check RUN_DIR [RUN_DIR ...]

For each run, pair and 60-s window: the increase of cn_<pair> (summed over both NVAs) versus the number of distinct
5-tuples whose first SYN entered an NVA in the window (from the NVA captures). Also reports the old conn_new counter
for comparison. Agreement should be exact up to window-boundary effects (a SYN and the next counter sample straddling
a boundary)."""
import json
import os
import sys
from collections import defaultdict

import numpy as np

from pipeline import causal
from pipeline.ground_truth import packets

W = 60.0


SET_TIMEOUT = 180.0   # the NVA sets expire an element 3 min after it is added (no refresh)


def syn_firsts(run_dir):
    """Times at which the NVA counter should increment: a first-handshake SYN entering an NVA whose 5-tuple is not
    currently in the (emulated) per-pair set. Emulates the set exactly: an element is added at its first SYN and
    expires SET_TIMEOUT later, so a 5-tuple reused by the client after expiry is a new connection (deduplicating
    5-tuples over the whole run would undercount: clients reuse ephemeral ports within a 30-min run)."""
    syns = []
    for n in ("nva1", "nva2"):
        p = os.path.join(run_dir, f"gt_{n}.log")
        if not os.path.exists(p):
            continue
        for t, d, ttl, src, sp, dst, dp, flags in packets(p):
            if d != "In" or flags != "S":          # first-handshake SYN only (SYN-ACK is "S.")
                continue
            pair = causal.PAIR_NAME.get((causal.zone(src), causal.zone(dst)))
            if pair:
                syns.append((t, (n, src, sp, dst, dp), pair))   # sets are per appliance
    syns.sort()
    added = {}
    by = defaultdict(list)
    for t, k, pair in syns:
        if k in added and t - added[k] < SET_TIMEOUT:
            continue
        added[k] = t
        by[pair].append(t)
    return by


def main(runs):
    for run in runs:
        meta = json.load(open(os.path.join(run, "meta.json")))
        t0, t1 = meta["t_start"], meta["t_start"] + meta["duration"]
        ct, cv = causal.counter_series(run)
        syn = syn_firsts(run)
        print(f"\n{os.path.basename(run)}  counters present: {sorted(cv)}")
        for pair in ("app>db", "app>onprem"):
            cname = "cn_" + pair.replace(">", "_")
            if cname not in cv:
                print(f"  {pair}: {cname} MISSING")
                continue
            ts = np.array(sorted(syn.get(pair, [])))
            rows = []
            w = t0
            while w + W <= t1:
                c = causal.delta(ct, cv[cname], w, w + W, w + W + 5)
                c = np.nan if c is None else c
                s = int(((ts >= w) & (ts < w + W)).sum())
                old = causal.delta(ct, cv["conn_new"], w, w + W, w + W + 5) if "conn_new" in cv else None
                rows.append((c, s, old))
                w += W
            c = np.array([r[0] for r in rows], float); s = np.array([r[1] for r in rows], float)
            tot_c, tot_s = np.nansum(c), s.sum()
            ok = ~np.isnan(c)
            rel = np.abs(c[ok] - s[ok]) / np.maximum(s[ok], 1)
            print(f"  {pair}: unique counter {tot_c:.0f} vs captured first SYNs {tot_s:.0f} "
                  f"(ratio {tot_c / max(tot_s, 1):.4f}); per-window |diff|/SYNs median {np.median(rel):.3f}, "
                  f"max {np.max(rel):.3f}, windows {len(rows)}")
        if "conn_new" in cv:
            allsyn = sum(len(v) for v in syn.values())
            old = causal.delta(ct, cv["conn_new"], t0, t1, t1 + 5)
            print(f"  old appliance-wide conn_new: {old:.0f} vs all captured first SYNs {allsyn} "
                  f"(ratio {old / max(allsyn, 1):.3f})")


if __name__ == "__main__":
    main(sys.argv[1:])
