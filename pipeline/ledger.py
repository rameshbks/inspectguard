"""Episode ledger and reconciled metrics (Draft 2 review P0-06, P0-07, P1-01), for rule v2.1 or v3.

  INSPECTGUARD_INTENT=policy/intent_oci.json python3 -m pipeline.ledger --rule v3 --runs '/data/v3/*' --out res_v3
  (add --emulate-unique for replay of pre-v3 runs, which lack the per-pair unique counter)

Writes
  windows.csv          every (run, pair, window) verdict with signals and state
  episodes_ledger.csv  every ground-truth episode: inclusion reason, matched alert window, property attribution,
                       degraded flag, latency (onset -> decision time of the first matching alert)
  alerts_ledger.csv    every alert window and what it matched (episode, guard-band boundary, or nothing)
  report.md            reconciled totals; asserts that every included episode is counted exactly once

Matching: an episode is detected by the first alert window on the SAME pair that overlaps the episode interval
(window start < episode end and window end > episode onset). One alert window may match several overlapping episodes
(e.g. a waypoint episode and the short continuity burst at the same route change); this reuse is reported.
Generic detection = any alert; property-specific detection = an alert whose fired test matches the property.
"""
import argparse
import glob
import os
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd
from scipy.stats import beta, chi2

from pipeline import causal
from pipeline.evaluate import guard_band

W = 60.0


def cp(k, n):
    if n == 0:
        return (np.nan, np.nan)
    return (beta.ppf(0.025, k, n - k + 1) if k else 0.0), (beta.ppf(0.975, k + 1, n - k) if k < n else 1.0)


def one(args):
    run, rule, emulate = args
    df, meta = causal.build(run, emulate_unique=emulate)
    df["y"] = guard_band(df, os.path.dirname(run), W, loader=causal.load_meta_v2)
    df["y_noguard"] = df.label
    if rule == "v3":
        w, c, a, anyal, state, ub, Ct, k = causal.rule_v3(df)
        df["fW"], df["fC"], df["alert"], df["alert_any"], df["state"] = w, c, a, anyal, state
        df["ub"], df["cov_corr"], df["kappa_pair"] = ub, Ct, k
    elif rule in ("v31", "v32"):
        r = causal.rule_v31(df) if rule == "v31" else causal.rule_v32(df)
        df["fW"], df["fC"], df["alert"], df["alert_any"], df["state"] = r["way"], r["cont"], r["alert"], r["alert"], r["state"]
        df["ub"], df["cov_corr"], df["kappa_pair"], df["reason"] = r["U"], r["Ct"], r["k"], r["reason"]
        df["coverage_known"], df["continuity_known"] = r["coverage_known"], r["continuity_known"]
    else:
        w, c, a = causal.rule_v21(df)
        deg = df.degraded.astype(bool).values
        df["fW"], df["fC"], df["alert_any"] = w, c, a
        df["alert"] = (a.astype(bool) & ~deg).astype(int)
        df["state"] = np.where(a.astype(bool) & ~deg, "violation", np.where(deg, "degraded",
                               np.where(df.n_new == 0, "no_traffic", "healthy")))
    eps = []
    lo, hi = meta["t_start"], meta["t_start"] + meta["duration"]
    for v in meta["violations"]:
        inc = not (v["end"] <= lo or v["start"] >= hi)
        eps.append(dict(run=meta["run_id"], scenario=meta["scenario"], pair=v["pair"], prop=v["kind"],
                        onset=v["start"], end=v["end"], dur=v["end"] - v["start"],
                        included=inc, reason="" if inc else "outside observation interval"))
    return df, eps


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", nargs="+", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--rule", choices=["v21", "v3", "v31", "v32"], default="v3")
    ap.add_argument("--emulate-unique", action="store_true")
    a = ap.parse_args()
    seen, runs = set(), []
    for d in sorted(d for g in a.runs for d in glob.glob(g) if os.path.exists(f"{d}/meta.json")):
        if os.path.basename(d) not in seen:
            seen.add(os.path.basename(d)); runs.append(d)
    with ProcessPoolExecutor(max_workers=os.cpu_count()) as ex:
        res = list(ex.map(one, [(r, a.rule, a.emulate_unique) for r in runs], chunksize=1))
    df = pd.concat([r[0] for r in res], ignore_index=True)
    E = pd.DataFrame([e for r in res for e in r[1]])
    os.makedirs(a.out, exist_ok=True)
    # no-guard-band labels: a window is positive if it overlaps any included episode on its pair at all
    for e in E[E.included].itertuples():
        m = (df.run == e.run) & (df.pair == e.pair) & (df.t < e.end) & (df.t + W > e.onset)
        df.loc[m, "y_noguard"] = 1

    # ---- episode ledger
    rows = []
    for i, e in E.iterrows():
        r = e.to_dict()
        if not e.included:
            rows.append(r); continue
        g = df[(df.run == e.run) & (df.pair == e.pair) & (df.t < e.end) & (df.t + W > e.onset)].sort_values("t")
        ga = g[g.alert == 1]
        prop_col = "fW" if e.prop == "waypoint" else "fC"
        gp = ga[ga[prop_col] == 1]
        r.update(windows_overlapping=len(g), detected=len(ga) > 0, detected_property=len(gp) > 0,
                 fired_W=bool(ga.fW.any()), fired_C=bool(ga.fC.any()),
                 first_alert_t=ga.t.iloc[0] if len(ga) else np.nan,
                 latency=(ga.decision_t.iloc[0] - e.onset) if len(ga) else np.nan,
                 alert_only_in_degraded=bool(len(ga) == 0 and (g.alert_any == 1).any()),
                 any_degraded_window=bool((g.state == "degraded").any()))
        rows.append(r)
    L = pd.DataFrame(rows)
    L.to_csv(f"{a.out}/episodes_ledger.csv", index=False)
    inc = L[L.included]

    # ---- alert ledger
    al = []
    for i, w in df[df.alert == 1].iterrows():
        m = inc[(inc.run == w.run) & (inc.pair == w.pair) & (w.t < inc.end) & (w.t + W > inc.onset)]
        kind = "episode" if len(m) else ("boundary (guard band)" if w.y == -1 else "false alarm")
        al.append(dict(run=w.run, scenario=w.scenario, pair=w.pair, t=w.t, fW=w.fW, fC=w.fC, matched=kind,
                       n_episodes=len(m)))
    A = pd.DataFrame(al, columns=["run", "scenario", "pair", "t", "fW", "fC", "matched", "n_episodes"])
    A.to_csv(f"{a.out}/alerts_ledger.csv", index=False)
    df.to_csv(f"{a.out}/windows.csv", index=False)

    rep = [f"# Ledger ({a.rule}{', emulated unique counter' if a.emulate_unique else ''})\n",
           f"Runs: {len(runs)} ({pd.Series([os.path.basename(r).split('_')[0] for r in runs]).value_counts().to_dict()})",
           f"Episodes: {len(L)} total, {len(inc)} included, {len(L) - len(inc)} excluded "
           f"({L[~L.included].reason.value_counts().to_dict()})\n"]
    # reconciliation assertion: every included episode counted exactly once
    assert len(inc) == len(inc.drop_duplicates(["run", "pair", "prop", "onset"])), "duplicate episodes"
    T = []
    for (s, p), g in list(inc.groupby(["scenario", "prop"])) + [(("all", "all"), inc)]:
        k, n = int(g.detected.sum()), len(g); kp = int(g.detected_property.sum())
        lo, hi = cp(k, n); l = g.latency.dropna()
        T.append(dict(scenario=s, property=p, runs=g.run.nunique(), episodes=n, detected=f"{k}/{n}",
                      CI95=f"[{lo:.2f}, {hi:.2f}]", property_specific=f"{kp}/{n}",
                      degraded_only=int(g.alert_only_in_degraded.sum()),
                      latency_median=round(l.median()) if len(l) else np.nan,
                      latency_max=round(l.max()) if len(l) else np.nan))
    T = pd.DataFrame(T)
    assert T[T.scenario != "all"].episodes.sum() == len(inc), "scenario totals do not reconcile"
    rep.append("## Episode detection (generic and property-specific)\n\n" + T.to_markdown(index=False) + "\n")

    # attribution confusion matrix
    def fired(r):
        return {(True, True): "both", (True, False): "waypoint only", (False, True): "continuity only"}.get(
            (r.fired_W, r.fired_C), "none")
    inc2 = inc.copy(); inc2["fired"] = inc2.apply(fired, axis=1)
    rep.append("## Attribution: which test fired, by true property\n\n"
               + pd.crosstab(inc2.prop, inc2.fired).to_markdown() + "\n")

    # run-level success
    R = []
    for s, g in inc.groupby("scenario"):
        per = g.groupby("run").detected.all()
        k, n = int(per.sum()), len(per); lo, hi = cp(k, n)
        R.append(dict(scenario=s, runs=n, runs_all_detected=k, CI95=f"[{lo:.2f}, {hi:.2f}]"))
    rep.append("## Run-level: runs in which every included episode was detected (exact CI over runs)\n\n"
               + pd.DataFrame(R).to_markdown(index=False) + "\n")

    # exposure and false alarms
    tot = len(df) * W / 3600
    ben = (df.y_noguard == 0) & (df.y == 0)
    nd = ben & (df.state != "degraded")
    deg = ben & (df.state == "degraded")
    k = int(df[nd].alert.sum()); h = nd.sum() * W / 3600
    up = chi2.ppf(0.975, 2 * k + 2) / 2 / h if h else np.nan
    rep.append("## Exposure (pair-hours; two pairs share one elapsed hour)\n\n"
               + pd.DataFrame([dict(total=round(tot, 1), violation_or_guard=round((~ben).sum() * W / 3600, 1),
                                    benign_eligible=round(ben.sum() * W / 3600, 1), benign_non_degraded=round(h, 1),
                                    benign_degraded=round(deg.sum() * W / 3600, 1),
                                    no_traffic=round((df.state == "no_traffic").sum() * W / 3600, 1),
                                    elapsed_hours=round(df.drop_duplicates(["run", "t"]).shape[0] * W / 3600, 1))]
                              ).to_markdown(index=False) + "\n")
    rep.append(f"Actionable false alarms (non-degraded benign windows): {k} in {h:.1f} pair-hours "
               f"= {k / h if h else np.nan:.3f}/h, 95% upper {up:.3f}/h (Poisson; assumes independent windows).\n"
               f"Degraded notifications in benign windows: {int(df[deg].alert_any.sum())} "
               f"in {deg.sum() * W / 3600:.1f} pair-hours.\n")
    rep.append("## Alert ledger\n\n" + A.matched.value_counts().rename_axis("alert matched").to_frame("windows")
               .to_markdown() + f"\n\nAlert windows matching more than one episode: {int((A.n_episodes > 1).sum())}\n")
    # window-level confusion with and without guard band
    for lab, yy in (("with guard band", "y"), ("without guard band", "y_noguard")):
        g = df[df[yy] >= 0]
        tp = int(((g[yy] == 1) & (g.alert == 1)).sum()); fp = int(((g[yy] == 0) & (g.alert == 1)).sum())
        fn = int(((g[yy] == 1) & (g.alert == 0)).sum()); tn = int(((g[yy] == 0) & (g.alert == 0)).sum())
        ab = int((g.state == "degraded").sum())
        rep.append(f"Window confusion {lab} (alerts in degraded windows count as no alert): TP {tp} FP {fp} FN {fn} "
                   f"TN {tn}; precision {tp / max(tp + fp, 1):.3f}, recall {tp / max(tp + fn, 1):.3f}; "
                   f"degraded windows {ab}\n")
    txt = "\n".join(rep)
    open(f"{a.out}/report.md", "w").write(txt)
    print(txt)


if __name__ == "__main__":
    main()
