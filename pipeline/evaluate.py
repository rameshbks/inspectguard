"""Evaluate InspectGuard and baselines on all runs. Writes results/ (CSV + report.md + figures).

  python3 -m pipeline.evaluate --runs 'runs/*' --window 10 --out results

Splits are by whole run (never by window):
  RQ1-RQ3: leave-one-seed-out (train on the other seeds' runs, test on this seed's runs)
  RQ4:     leave-one-scenario-out (the tested bypass class is never seen in training)
Windows that only partly overlap a violation, and the window right after it ends, are excluded
(label -1, "guard band") and reported separately.
"""
import argparse
import glob
import json
import os
import warnings

import numpy as np
import pandas as pd
from scipy.stats import wilcoxon
try:        # only the legacy ML baselines of the earlier drafts need these; the v3 pipeline uses guard_band() only
    from sklearn.ensemble import IsolationForest
    from sklearn.metrics import average_precision_score, f1_score, precision_score, recall_score
    from xgboost import XGBClassifier
except ImportError:
    IsolationForest = average_precision_score = f1_score = precision_score = recall_score = XGBClassifier = None

from pipeline.features import FEATURES, build, load_meta

warnings.filterwarnings("ignore")
VOLUME = ["n_new", "noreply_frac"]
NVA = {"10.10.1.11", "10.10.1.12"}


# ---------------------------------------------------------------- baselines -------------------------------
def b1_static(df, runs_dir, period=60.0):
    """Periodic static check (Batfish-style): every `period` s, check that the route tables point at a firewall.
    Tier B reads the sampled forwarding tables (fib.jsonl). Tier A has no FIB samples; there the check is a poll of
    the route tables every 300 s, whose result is fully determined by the injected route state: S1/S4/S5 point a
    route away from the firewalls (detectable), S2/S3 still point at a firewall (not detectable by this check)."""
    out = np.zeros(len(df), dtype=int)
    for run, g in df.groupby("run"):
        fpath = os.path.join(runs_dir, run, "fib.jsonl")
        if not os.path.exists(fpath):
            meta = json.load(open(os.path.join(runs_dir, run, "meta.json")))
            ev = [e["t"] for e in meta["events"] if e["event"] in ("apply", "revert")]
            if not meta["scenario"].startswith(("S1", "S4", "S5", "S6")) or len(ev) < 2:
                continue
            polls = np.arange(meta["t_start"], meta["t_start"] + meta["duration"], 300.0)
            for i, row in g.iterrows():
                last = polls[polls <= row.t + 60]
                if len(last) and ev[0] <= last[-1] < ev[1]:
                    out[df.index.get_loc(i)] = 1
            continue
        fib = [json.loads(l) for l in open(fpath)]
        t0 = fib[0]["t"]
        snaps = [f for f in fib if (f["t"] - t0) % period < 1.0]
        for i, row in g.iterrows():
            last = [s for s in snaps if s["t"] <= row.t + 10]
            if not last:
                continue
            h = last[-1]["hops"]
            dst = "10.40.2.15" if row.pair == "app>db" else "10.50.1.20"
            bad = h.get(f"spoke_rt>{dst}") not in NVA or h.get("gw>10.20.1.10") not in NVA
            out[df.index.get_loc(i)] = int(bad)
    return out


def b2_rule(df):
    """Automated version of the manual check: alert when firewall logs miss >5% of must-inspect flows."""
    return (df.coverage < 0.95).astype(int).values


def b4_multi_rule(df):
    """Hand-tuned multi-signal rule an expert would write: coverage gap OR half-open sessions OR firewall drop
    burst OR firewall share shift. Thresholds fixed in PASS_CRITERIA.md before the main runs."""
    return ((df.coverage < 0.95) | (df.fw_halfopen_frac > 0.2) | (df.invalid_drops > 100) |
            (df.share_shift > 0.3)).astype(int).values


def b4_hardened(df):
    """B4 after the stress test (reported separately from the pre-registered B4): coverage is corrected for
    firewall-log completeness, so lost log lines are not read as uninspected traffic."""
    return ((df.coverage_adj < 0.95) | (df.fw_halfopen_frac > 0.2) | (df.invalid_drops > 100) |
            (df.share_shift > 0.3)).astype(int).values


def iforest(train, test, cols, q=0.99, seed=0):
    m = IsolationForest(n_estimators=200, random_state=seed).fit(train[cols])
    s_tr, s_te = -m.score_samples(train[cols]), -m.score_samples(test[cols])
    thr = np.quantile(s_tr, q)
    return (s_te > thr).astype(int), s_te


def xgb(train, test, cols, seed=0):
    m = XGBClassifier(n_estimators=200, max_depth=3, learning_rate=0.1, subsample=0.9, random_state=seed,
                      eval_metric="logloss", n_jobs=2)
    m.fit(train[cols], train.label)
    p = m.predict_proba(test[cols])[:, 1]
    return (p >= 0.5).astype(int), p, m


# ---------------------------------------------------------------- evaluation -------------------------------
def guard_band(df, runs_dir, window, loader=None):
    """Windows that partly overlap a violation (< half) or follow its end within one window are excluded (-1).
    `loader` must be the same ground-truth loader that produced df.label (packet ground truth for protocol v2)."""
    loader = loader or load_meta
    lab = df.label.values.copy()
    for run, g in df.groupby("run"):
        meta = loader(os.path.join(runs_dir, run))
        for i, row in g.iterrows():
            for v in meta["violations"]:
                if v["pair"] != row.pair:
                    continue
                ov = max(0, min(row.t + window, v["end"]) - max(row.t, v["start"]))
                if (0 < ov < window / 2) or (v["end"] <= row.t < v["end"] + window):
                    if lab[df.index.get_loc(i)] == 0:
                        lab[df.index.get_loc(i)] = -1
    return lab


def ttd(df, alerts, runs_dir, window):
    """Seconds from violation onset to the first alert, per run. An alert is raised when its window closes,
    so the first alerted window that closes after the onset counts (it may have opened before the onset)."""
    res = {}
    for run, g in df.groupby("run"):
        meta = load_meta(os.path.join(runs_dir, run))
        if not meta.get("violations"):
            continue
        onset = min(v["start"] for v in meta["violations"])
        hit = g[(alerts[g.index] == 1) & (g.t + window > onset)]
        res[run] = (hit.t.min() + window - onset) if len(hit) else np.nan
    return res


def score(y, a, s=None):
    m = y >= 0
    y, a = y[m], a[m]
    r = dict(precision=precision_score(y, a, zero_division=0), recall=recall_score(y, a, zero_division=0),
             f1=f1_score(y, a, zero_division=0), n=int(m.sum()), positives=int(y.sum()))
    if s is not None and 0 < y.sum() < len(y):
        r["pr_auc"] = average_precision_score(y, s[m])
    return r


def run_models(train, test, df_all, runs_dir):
    preds = {}
    preds["B1_static_check"] = (b1_static(test, runs_dir), None)
    preds["B2_log_gap_rule"] = (b2_rule(test), None)
    preds["B4_multi_signal_rule"] = (b4_multi_rule(test), None)
    preds["B4h_hardened_rule"] = (b4_hardened(test), None)
    benign_tr = train[train.label == 0]
    preds["B3_volume_iforest"] = iforest(benign_tr, test, VOLUME)
    preds["M1_iforest_full"] = iforest(benign_tr, test, FEATURES)
    tr = train[train.label >= 0]
    a, p, _ = xgb(tr, test, FEATURES)
    preds["M2_InspectGuard_xgb"] = (a, p)
    # M3: deterministic intent reconciliation (must-inspect flows missing at the firewall) OR the learned model
    rule = ((test.coverage < 0.95) & (test.n_new >= 5)).astype(int).values
    preds["M3_InspectGuard_hybrid"] = (np.maximum(rule, a), np.maximum(rule, p))
    return preds


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", default="runs/*")
    ap.add_argument("--window", type=float, default=10.0)
    ap.add_argument("--out", default="results")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    dirs = [d for d in sorted(glob.glob(a.runs)) if os.path.exists(f"{d}/meta.json")]
    runs_dir = os.path.dirname(dirs[0])
    df = pd.concat([build(d, a.window) for d in dirs], ignore_index=True)
    df["label"] = guard_band(df, runs_dir, a.window)
    df.to_csv(f"{a.out}/features.csv", index=False)

    rows, per_run, ttd_rows = [], [], []
    # --- RQ1-RQ3: leave-one-seed-out ---
    for seed in sorted(df.seed.unique()):
        train, test = df[df.seed != seed].reset_index(drop=True), df[df.seed == seed].reset_index(drop=True)
        if train.empty or not (train.label == 1).any():
            continue
        for model, (alerts, s) in run_models(train, test, df, runs_dir).items():
            test_m = test.assign(alert=alerts, score=s if s is not None else alerts)
            for scen, g in test_m.groupby("scenario"):
                r = score(g.label.values, g.alert.values, g.score.values)
                rows.append(dict(split="seed", fold=seed, model=model, scenario=scen, **r))
            for run, g in test_m.groupby("run"):
                r = score(g.label.values, g.alert.values)
                per_run.append(dict(model=model, run=run, scenario=g.scenario.iloc[0], **r,
                                    fa_windows=int(((g.label == 0) & (g.alert == 1)).sum()), windows=len(g)))
            for run, v in ttd(test_m, test_m.alert.values, runs_dir, a.window).items():
                ttd_rows.append(dict(model=model, run=run, scenario=run.split("_")[0], ttd_s=v))
    # --- RQ4: leave-one-scenario-out ---
    for scen in [s for s in sorted(df.scenario.unique()) if s != "B0"]:
        train, test = df[df.scenario != scen].reset_index(drop=True), df[df.scenario == scen].reset_index(drop=True)
        for model, (alerts, s) in run_models(train, test, df, runs_dir).items():
            r = score(test.label.values, alerts, s)
            rows.append(dict(split="loso", fold=scen, model=model, scenario=scen, **r))

    m = pd.DataFrame(rows); pr = pd.DataFrame(per_run); td = pd.DataFrame(ttd_rows)
    m.to_csv(f"{a.out}/metrics_by_fold.csv", index=False); pr.to_csv(f"{a.out}/per_run.csv", index=False)
    td.to_csv(f"{a.out}/time_to_detect.csv", index=False)
    report(df, m, pr, td, a)


def report(df, m, pr, td, a):
    L = [f"# InspectGuard results ({len(df.run.unique())} runs, {len(df)} windows, window {a.window:.0f} s)\n"]
    L.append("Generated by `python3 -m pipeline.evaluate`; every number below comes from the CSV files beside this report.\n")
    seed = m[m.split == "seed"] if len(m) else m
    if len(seed):
        t = seed.groupby(["scenario", "model"])[["precision", "recall", "f1"]].agg(["mean", "std"]).round(3)
        L.append("## RQ1 Detection per scenario (leave-one-seed-out; mean and std over folds)\n\n" + t.to_markdown() + "\n")
        if "pr_auc" in seed and seed.pr_auc.notna().any():
            L.append("## PR-AUC (scored models)\n\n" + seed.dropna(subset=["pr_auc"]).groupby(["scenario", "model"]).pr_auc.mean().round(3).unstack().to_markdown() + "\n")
    if len(td):
        g = td.groupby(["scenario", "model"]).ttd_s
        tt = pd.DataFrame({"median": g.median(), "p95": g.quantile(0.95), "missed": g.apply(lambda x: int(x.isna().sum()))}).round(1)
        L.append("## RQ2 Time to detect, seconds (median, 95th percentile, runs missed)\n\n" + tt.to_markdown() + "\n")
    b0 = pr[pr.scenario == "B0"] if len(pr) else pr
    if len(b0):
        fa = b0.groupby("model")[["fa_windows", "windows"]].sum()
        fa["false_alarms_per_hour"] = (fa.fa_windows / (fa.windows * a.window / 3600)).round(2)
        L.append("## RQ3 False alarms per hour on benign-only runs (B0)\n\n" + fa.to_markdown() + "\n")
    lo = m[m.split == "loso"] if len(m) else m
    if len(lo):
        L.append("## RQ4 Unseen bypass class (leave-one-scenario-out F1)\n\n" + lo.pivot_table(index="scenario", columns="model", values="f1").round(3).to_markdown() + "\n")
    if len(pr):
        ig, rows = "M3_InspectGuard_hybrid", []
        att = pr[pr.scenario != "B0"]
        for b in [x for x in pr.model.unique() if not x.startswith("M")]:
            x = att[att.model == ig].set_index("run").f1
            y = att[att.model == b].set_index("run").f1.reindex(x.index)
            d = (x - y).dropna()
            p = wilcoxon(x.loc[d.index], y.loc[d.index]).pvalue if (d != 0).sum() >= 5 else np.nan
            rows.append(dict(baseline=b, runs=len(d), mean_f1_gain=round(d.mean(), 3), wilcoxon_p=p))
        L.append("## Significance: InspectGuard vs each baseline (per-run F1, Wilcoxon signed-rank)\n\n" + pd.DataFrame(rows).to_markdown(index=False) + "\n")
    L.append(f"Guard-band windows excluded: {(df.label == -1).sum()} of {len(df)}.\n")
    open(f"{a.out}/report.md", "w").write("\n".join(L))
    print("\n".join(L))


if __name__ == "__main__":
    main()
