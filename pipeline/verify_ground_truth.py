"""Layer-2 check: does each run's label agree with the forwarding tables actually observed (fib.jsonl, 1 s samples)?

For every run we compare the labeled violation time with the time the observed next hops differed from the
healthy state (spoke -> nva1 for both on-prem prefixes, gw -> nva1 for the return path). A run passes when
>= 95% of labeled violation seconds show a changed path and >= 99% of unlabeled seconds show the healthy path
(seconds within 5 s of a switch are ignored, because routing converges over a few seconds).

  python3 -m pipeline.verify_ground_truth --runs 'runs/*' --out results
"""
import argparse
import glob
import json
import os

import pandas as pd

HEALTHY = {"spoke_rt>10.40.2.15": "10.10.1.11", "spoke_rt>10.50.1.20": "10.10.1.11", "gw>10.20.1.10": "10.10.1.11"}


def check(run_dir):
    meta = json.load(open(f"{run_dir}/meta.json"))
    fib = [json.loads(l) for l in open(f"{run_dir}/fib.jsonl")]
    sw = [e["t"] for e in meta["events"]]
    spans = [(e["t"], e2["t"]) for e, e2 in zip(meta["events"], meta["events"][1:]) if e["event"] == "apply"]
    in_v = out_ok = n_in = n_out = 0
    for s in fib:
        if any(abs(s["t"] - t) < 5 for t in sw):
            continue
        changed = any(s["hops"].get(k) != v for k, v in HEALTHY.items())
        if any(a <= s["t"] <= b for a, b in spans):
            n_in += 1; in_v += changed
        else:
            n_out += 1; out_ok += not changed
    r = dict(run=meta["run_id"], scenario=meta["scenario"], violation_seconds=n_in, healthy_seconds=n_out,
             path_changed_during_violation=round(in_v / n_in, 3) if n_in else None,
             path_healthy_outside=round(out_ok / n_out, 3) if n_out else None)
    r["pass"] = (n_in == 0 or r["path_changed_during_violation"] >= 0.95) and r["path_healthy_outside"] >= 0.99
    return r


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", default="runs/*"); ap.add_argument("--out", default="results")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    df = pd.DataFrame([check(d) for d in sorted(glob.glob(a.runs)) if os.path.exists(f"{d}/meta.json")])
    df.to_csv(f"{a.out}/ground_truth.csv", index=False)
    print(df.to_string(index=False))
    print(f"\n{int(df['pass'].sum())}/{len(df)} runs pass the ground-truth check")
