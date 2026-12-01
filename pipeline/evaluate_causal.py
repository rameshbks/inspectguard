"""Evaluation of the causal detector: window metrics with bootstrap CIs, episode detection and measured latency,
false-alarm rates with Poisson bounds, signal ablation, ML without shortcut features, no-guard-band sensitivity.

  INSPECTGUARD_INTENT=policy/intent_oci_novpn.json python3 -m pipeline.evaluate_causal --runs '/data/tierA/*_17*' --out res
"""
import argparse
import glob
import json
import os
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd
from scipy.stats import chi2, wilcoxon

from pipeline import causal
from pipeline.evaluate import b1_static, guard_band, iforest, xgb

ML_FEATS = ["n_new", "coverage", "coverage_adj", "fw_halfopen_frac", "nva2_share", "share_shift", "invalid_drops"]
ML_FEATS_NODROPS = [f for f in ML_FEATS if f != "invalid_drops"]
ABLATIONS = {
    "coverage only": dict(use_half=False, use_share=False, use_drops=False),
    "without half-open": dict(use_half=False),
    "without share shift": dict(use_share=False),
    "without drops": dict(use_drops=False),
    "without coverage": dict(use_cov=False),
    "full (hardened)": dict(),
}


def _build(args):
    d, window = args
    df, meta = causal.build(d, window)
    return df


def prf(y, a):
    m = y >= 0
    y, a = y[m], a[m]
    tp = int(((y == 1) & (a == 1)).sum()); fp = int(((y == 0) & (a == 1)).sum()); fn = int(((y == 1) & (a == 0)).sum())
    p = tp / (tp + fp) if tp + fp else 1.0
    r = tp / (tp + fn) if tp + fn else 1.0
    f = 2 * p * r / (p + r) if p + r else 0.0
    return p, r, f, tp, fp, fn


def boot_f1(df, col, scen, B=1000, seed=0):
    g = df[(df.scenario == scen) & (df.y >= 0)]
    c = g.assign(tp=(g.y == 1) & (g[col] == 1), fp=(g.y == 0) & (g[col] == 1), fn=(g.y == 1) & (g[col] == 0)) \
         .groupby("run")[["tp", "fp", "fn"]].sum().values
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(c), size=(B, len(c)))
    s = c[idx].sum(axis=1)
    f = np.where(s[:, 0] > 0, 2 * s[:, 0] / np.maximum(2 * s[:, 0] + s[:, 1] + s[:, 2], 1), 0.0)
    return np.percentile(f, [2.5, 97.5])


def poisson_ci(k, hours):
    lo = chi2.ppf(0.025, 2 * k) / 2 / hours if k else 0.0
    hi = chi2.ppf(0.975, 2 * k + 2) / 2 / hours
    return lo, hi


def episodes(df, runs_dir):
    """One row per violation episode: run, scenario, pair, onset, end."""
    out = []
    for run in df.run.unique():
        meta = causal.load_meta_v2(os.path.join(runs_dir, run))
        lo, hi = meta["t_start"], meta.get("t_end", meta["t_start"] + meta["duration"])
        for v in meta["violations"]:
            if v["end"] <= lo or v["start"] >= hi:      # outside the observation interval: no window can see it
                continue
            out.append(dict(run=run, scenario=meta["scenario"], pair=v["pair"], onset=v["start"], end=v["end"]))
    return pd.DataFrame(out)


def episode_metrics(df, ep, col, window):
    """Detected if an alert fires on the episode's pair in a window overlapping the episode; latency measured from
    onset to that window's decision time (window end + allowed lateness)."""
    rows = []
    for e in ep.itertuples():
        g = df[(df.run == e.run) & (df.pair == e.pair) & (df.t < e.end) & (df.t + window > e.onset) & (df[col] == 1)]
        lat = (g.decision_t.min() - e.onset) if len(g) else np.nan
        rows.append(dict(run=e.run, scenario=e.scenario, detected=len(g) > 0, latency=lat))
    return pd.DataFrame(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--window", type=float, default=60.0)
    a = ap.parse_args()
    dirs = sorted(d for d in glob.glob(a.runs) if os.path.exists(f"{d}/meta.json"))
    runs_dir = os.path.dirname(dirs[0])
    with ProcessPoolExecutor(max_workers=os.cpu_count()) as ex:
        df = pd.concat(ex.map(_build, [(d, a.window) for d in dirs]), ignore_index=True)
    df["y"] = guard_band(df, runs_dir, a.window, loader=causal.load_meta_v2)   # same ground truth as df.label
    df["y_noguard"] = df.label.values.copy()
    # any-overlap labelling for the no-guard sensitivity
    ep = episodes(df, runs_dir)
    for e in ep.itertuples():
        m = (df.run == e.run) & (df.pair == e.pair) & (df.t < e.end) & (df.t + a.window > e.onset)
        df.loc[m, "y_noguard"] = 1

    # ---- detectors that need no training
    df["B1"] = b1_static(df, runs_dir)
    df["B2"] = (df.coverage < 0.95).astype(int)
    df["B4"] = causal.rule(df, adj=False)
    df["B4h"] = causal.rule(df, adj=True)
    for name, kw in ABLATIONS.items():
        df["abl:" + name] = causal.rule(df, **kw)
    df["way"], df["cont"] = causal.properties(df)
    df["V2way"], df["V2cont"], df["V2"] = causal.rule_v2(df)
    df["V21way"], df["V21cont"], df["V21"] = causal.rule_v21(df)
    # protocol v2.1: alerts in degraded windows are reported as "telemetry degraded", not as detections or false alarms
    df["V21s"] = df.V21 * (~df.degraded.astype(bool)).astype(int)

    # ---- trained models (leave-one-seed-out and leave-one-scenario-out)
    for split, key in (("seed", "seed"), ("loso", "scenario")):
        for c in ("B3", "M2", "M2_nodrops"):
            df[f"{c}_{split}"] = 0
        for v in df[key].unique():
            if split == "loso" and (v == "B0" or str(v).startswith("N")):
                continue
            te = df[key] == v
            tr = ~te & (df.y >= 0)
            trn = df[tr]
            if trn.y.nunique() < 2:
                continue
            ben = trn[trn.y == 0]
            df.loc[te, f"B3_{split}"] = iforest(ben, df[te], ["n_new"])[0]
            df.loc[te, f"M2_{split}"] = xgb(trn, df[te], ML_FEATS)[0]
            df.loc[te, f"M2_nodrops_{split}"] = xgb(trn, df[te], ML_FEATS_NODROPS)[0]

    os.makedirs(a.out, exist_ok=True)
    df.to_csv(f"{a.out}/windows.csv", index=False)
    scen = sorted(s for s in df.scenario.unique() if s != "B0" and not s.startswith("N"))
    dets = ["B1", "B2", "B3_seed", "M2_seed", "M2_nodrops_seed", "B4", "B4h", "V2", "V21", "V21s"]
    benign = sorted(s for s in df.scenario.unique() if s == "B0" or s.startswith("N"))
    rep = ["# Causal evaluation\n", f"Runs: {df.run.nunique()} ({df.groupby('scenario').run.nunique().to_dict()}); "
           f"lateness {causal.LATENESS:.0f} s; match window {causal.MATCH_TOL:.0f} s; windows {len(df)}, "
           f"guard-band excluded {(df.y < 0).sum()}\n"]

    # window-level F1 with bootstrap CI
    rows = []
    for d in dets + ["abl:" + k for k in ABLATIONS]:
        r = {"detector": d}
        for s in scen:
            g = df[df.scenario == s]
            p, rc, f, *_ = prf(g.y.values, g[d].values)
            lo, hi = boot_f1(df, d, s, B=2000)
            r[s] = f"{f:.2f} [{lo:.2f}, {hi:.2f}]"
            r[s + "_ng"] = round(prf(g.y_noguard.values, g[d].values)[2], 2)
        for bs in benign:
            b0 = df[df.scenario == bs]
            k = int(b0[d].sum()); h = len(b0) * a.window / 3600
            r[f"FA/h {bs}"] = f"{k / h:.2f} [{poisson_ci(k, h)[0]:.2f}, {poisson_ci(k, h)[1]:.2f}]" if h else ""
        rows.append(r)
    W = pd.DataFrame(rows)
    rep.append("## Window F1 [bootstrap 95% CI over runs]; *_ng = without guard band (any-overlap labels)\n\n" + W.to_markdown(index=False) + "\n")

    # LOSO for trained models
    rows = []
    for d in ("B3_loso", "M2_loso", "M2_nodrops_loso", "B4h"):
        rows.append({"detector": d, **{s: round(prf(df[df.scenario == s].y.values, df[df.scenario == s][d].values)[2], 2) for s in scen}})
    rep.append("## Unseen scenario (leave-one-scenario-out) F1\n\n" + pd.DataFrame(rows).to_markdown(index=False) + "\n")

    # episodes and measured latency
    rows = []
    for d in dets:
        em = episode_metrics(df, ep, d, a.window)
        if em.empty:            # benign-only run set: no episodes to score
            continue
        for s, g in em.groupby("scenario"):
            rows.append(dict(detector=d, scenario=s, episodes=len(g), detected=int(g.detected.sum()),
                             median_latency_s=round(g.latency.median(), 0) if g.detected.any() else np.nan,
                             max_latency_s=round(g.latency.max(), 0) if g.detected.any() else np.nan))
    E = pd.DataFrame(rows)
    E.to_csv(f"{a.out}/episodes.csv", index=False)
    rep.append("## Episodes: detected / total and measured latency (onset -> decision time, includes flow-log delivery)\n\n" + E.to_markdown(index=False) + "\n")

    # properties
    rows = []
    for s in scen:
        g = df[(df.scenario == s) & (df.y == 1)]
        rows.append(dict(scenario=s, positive_windows=len(g), waypoint_fired=int(g.way.sum()), continuity_fired=int(g.cont.sum())))
    rep.append("## Which property fired in violation windows\n\n" + pd.DataFrame(rows).to_markdown(index=False) + "\n")

    # telemetry state
    rep.append(f"## Telemetry state\n\nDegraded windows: {int(df.degraded.sum())} ({df[df.degraded].scenario.value_counts().to_dict()}); "
               f"no-evidence windows: {int(df.no_evidence.sum())}\n")

    # significance
    rows = []
    pr = []
    for (run, s), g in df[df.scenario.isin(scen)].groupby(["run", "scenario"]):
        pr.append({"run": run, **{d: prf(g.y.values, g[d].values)[2] for d in dets}})
    P = pd.DataFrame(pr)
    for b in ("B1", "B2", "B3_seed", "M2_seed", "M2_nodrops_seed", "B4"):
        dd = P.V21 - P[b]
        pv = wilcoxon(P.V21, P[b]).pvalue if (dd != 0).sum() >= 5 else np.nan
        rows.append(dict(baseline=b, runs=len(P), mean_gain=round(dd.mean(), 3), wilcoxon_p=pv))
    rep.append("## Rule v2.1 vs baselines (per-run F1, Wilcoxon)\n\n" + pd.DataFrame(rows).to_markdown(index=False) + "\n")
    open(f"{a.out}/report.md", "w").write("\n".join(rep))
    print("\n".join(rep))


if __name__ == "__main__":
    main()
