"""Robustness of the detectors to imperfect telemetry, replayed on recorded Oracle runs (no new cloud runs).

  python3 -m pipeline.stress --runs f'{DATA}/tierA/*_17*[0-9]' --window 60 --out results_stress

Perturbations (each applied alone, fixed random seed):
  fw_loss p   : a fraction p of firewall sessions is missing from the firewall log (collector or log loss)
  flow_loss p : a fraction p of flow-log flows is missing (lost records or 1-in-N sampling)
  skew s      : firewall clock runs s seconds ahead of the flow-log clock
Scored per window with the same guard band as the main evaluation; F1 per scenario and false alarms per hour on B0.
"""
import argparse
import glob
import os
import random
import re
import shutil
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd
import os as _os; DATA = _os.environ.get('IG_DATA', 'runs_oci')  # unpacked Zenodo archives

from pipeline.evaluate import b2_rule, b4_hardened, b4_multi_rule, guard_band
from pipeline.features import build

ID = re.compile(r"\bid=(\d+)")
TS = re.compile(r"^\[(\d+\.\d+)\]")
CONDS = [("none", 0)] + [("fw_loss", p) for p in (0.01, 0.05, 0.2, 0.5)] + \
        [("flow_loss", p) for p in (0.2, 0.5, 0.8, 0.95)] + [("skew", s) for s in (1, 3, 10, 30)]


def perturb(src, dst, kind, val, seed=7):
    os.makedirs(dst, exist_ok=True)
    for f in os.listdir(src):
        if f in ("flowlogs.json",):
            continue
        p, q = os.path.join(src, f), os.path.join(dst, f)
        target = (kind == "fw_loss" and f.startswith("fw_")) or (kind == "skew" and f.startswith("fw_")) or \
                 (kind == "flow_loss" and f == "flow_spoke.log")
        if not target:
            if not os.path.exists(q):
                os.symlink(p, q)
            continue
        rng = random.Random(f"{seed}-{f}-{kind}-{val}")
        drop = {}
        with open(p, errors="replace") as fi, open(q, "w") as fo:
            for line in fi:
                if kind in ("fw_loss", "flow_loss"):
                    m = ID.search(line)
                    if m:
                        k = m.group(1)
                        if k not in drop:
                            drop[k] = rng.random() < val
                        if drop[k]:
                            continue
                elif kind == "skew":
                    m = TS.match(line)
                    if m:
                        line = f"[{float(m.group(1)) + val:.6f}]" + line[m.end():]
                fo.write(line)


def one(args):
    run, kind, val, window, tmp = args
    d = os.path.join(tmp, f"{kind}_{val}", os.path.basename(run))
    if kind == "none":
        d = run
    else:
        perturb(run, d, kind, val)
    df = build(d, window)
    df["kind_p"], df["val"] = kind, val
    df["label"] = guard_band(df, os.path.dirname(d), window)
    df["B4"] = b4_multi_rule(df)
    df["B2"] = b2_rule(df)
    df["B4h"] = b4_hardened(df)
    if kind != "none":
        shutil.rmtree(d, ignore_errors=True)
    return df


def f1(y, a):
    tp = int(((y == 1) & (a == 1)).sum()); fp = int(((y == 0) & (a == 1)).sum()); fn = int(((y == 1) & (a == 0)).sum())
    return 2 * tp / (2 * tp + fp + fn) if tp else 0.0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", required=True); ap.add_argument("--window", type=float, default=60)
    ap.add_argument("--out", required=True); ap.add_argument("--tmp", default="/tmp/ig_stress")
    a = ap.parse_args()
    runs = sorted(d for d in glob.glob(a.runs) if os.path.exists(f"{d}/meta.json"))
    jobs = [(r, k, v, a.window, a.tmp) for k, v in CONDS for r in runs]
    with ProcessPoolExecutor(max_workers=os.cpu_count()) as ex:
        df = pd.concat(ex.map(one, jobs, chunksize=1), ignore_index=True)
    os.makedirs(a.out, exist_ok=True)
    df.to_csv(f"{a.out}/stress_features.csv", index=False)
    rows = []
    for (k, v), g in df.groupby(["kind_p", "val"]):
        g = g[g.label >= 0]
        for det in ("B4", "B4h", "B2"):
            r = {"perturbation": k, "level": v, "detector": det}
            for sc, h in g[g.scenario != "B0"].groupby("scenario"):
                r[sc] = round(f1(h.label.values, h[det].values), 3)
            b0 = g[g.scenario == "B0"]
            r["fa_per_hour"] = round(b0[det].sum() / (len(b0) * a.window / 3600), 2) if len(b0) else np.nan
            rows.append(r)
    res = pd.DataFrame(rows).sort_values(["detector", "perturbation", "level"])
    res.to_csv(f"{a.out}/stress.csv", index=False)
    print(res.to_string(index=False))


if __name__ == "__main__":
    main()
