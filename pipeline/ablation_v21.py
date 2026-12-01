"""Signal-level ablation of the final rule (v2.1) on held-out data, using evaluate_causal's windows.csv files.

  python3 -m pipeline.ablation_v21 --res res_S res_B res_C res_D --runs '/data/heldS/*' '/data/heldB/*' ... --out abl.md

Episode detection (any alert on the episode's pair in an overlapping window), per property, and false alarms per pair-hour
in benign windows (no packet-level episode on the pair, outside the guard band), alerts in degraded windows excluded.
"""
import argparse
import glob
import os

import numpy as np
import pandas as pd
from scipy.stats import beta, chi2

from pipeline import causal
from pipeline.heldout import episodes


def variants(df):
    D = df["invalid_drops_pair"]
    H, S = df.halfopen_bypass_frac, df.share_shift
    way = (~df.no_evidence) & (causal.wilson_upper(df.coverage_adj, df.n_new) < 0.95)
    way_point = (~df.no_evidence) & (df.coverage_adj < 0.95)
    full_cont = (D > 100) | ((H > 0.2) & (D > 20)) | ((S > 0.3) & (D > 20))
    none = pd.Series(False, index=df.index)
    return {
        "full v2.1": (way, full_cont),
        "coverage only": (way, none),
        "without coverage": (none, full_cont),
        "without reply-bypass": (way, (D > 100) | ((S > 0.3) & (D > 20))),
        "without share shift": (way, (D > 100) | ((H > 0.2) & (D > 20))),
        "without drop counters": (way, (H > 0.2) | (S > 0.3)),
        "drops only": (way, D > 100),
        "point coverage (no bound)": (way_point, full_cont),
    }


def cp(k, n):
    return (beta.ppf(0.025, k, n - k + 1) if k else 0.0), (beta.ppf(0.975, k + 1, n - k) if k < n else 1.0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--res", nargs="+", required=True)
    ap.add_argument("--runs", nargs="+", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--window", type=float, default=60.0)
    a = ap.parse_args()
    W = a.window
    df = pd.concat([pd.read_csv(f"{r}/windows.csv") for r in a.res], ignore_index=True)
    df = df.drop_duplicates(subset=["run", "pair", "t"]).reset_index(drop=True)   # a run evaluated in two sets counts once
    df["degraded"] = df.degraded.astype(bool)
    df["no_evidence"] = df.no_evidence.astype(bool)
    seen, runs = set(), []
    for d in sorted(d for g in a.runs for d in glob.glob(g) if os.path.exists(f"{d}/meta.json")):
        if os.path.basename(d) not in seen:
            seen.add(os.path.basename(d)); runs.append(d)
    ep = episodes(runs)
    ben = (df.y_noguard == 0) & (df.y == 0) & ~df.degraded
    hours = ben.sum() * W / 3600
    rows = []
    for name, (way, cont) in variants(df).items():
        alert = (way | cont) & ~df.degraded
        df["_a"] = alert.astype(int)
        det = {"waypoint": [0, 0], "continuity": [0, 0]}
        lat = []
        for e in ep.itertuples():
            g = df[(df.run == e.run) & (df.pair == e.pair) & (df.t < e.end) & (df.t + W > e.onset) & (df._a == 1)]
            det[e.prop][1] += 1
            if len(g):
                det[e.prop][0] += 1
                lat.append(g.decision_t.min() - e.onset)
        k = int(df[ben]._a.sum())
        hi = chi2.ppf(0.975, 2 * k + 2) / 2 / hours
        tot = [det["waypoint"][0] + det["continuity"][0], det["waypoint"][1] + det["continuity"][1]]
        lo_, hi_ = cp(*tot)
        rows.append({"configuration": name,
                     "waypoint episodes": f"{det['waypoint'][0]}/{det['waypoint'][1]}",
                     "continuity episodes": f"{det['continuity'][0]}/{det['continuity'][1]}",
                     "all episodes": f"{tot[0]}/{tot[1]} [{lo_:.2f}, {hi_:.2f}]",
                     "median latency s": round(float(np.median(lat))) if lat else np.nan,
                     "false alarms": k, "FA/pair-h [95% upper]": f"{k / hours:.2f} [{hi:.2f}]"})
    T = pd.DataFrame(rows)
    txt = (f"# v2.1 signal ablation (held-out)\n\nRuns: {len(runs)}; episodes: {len(ep)}; benign pair-hours: {hours:.1f}\n\n"
           + T.to_markdown(index=False) + "\n")
    open(a.out, "w").write(txt)
    T.to_csv(a.out.replace(".md", ".csv"), index=False)
    print(txt)


if __name__ == "__main__":
    main()
