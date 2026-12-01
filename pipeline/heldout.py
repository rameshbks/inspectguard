"""Protocol-v2 primary tables for held-out runs, from evaluate_causal's windows.csv.

  python3 -m pipeline.heldout --res res_heldA --runs '/data/heldA/*'

- Episode detection with Clopper-Pearson 95% CI, two criteria:
    any:      an alert on the episode's pair in a window overlapping the episode (evaluate_causal's criterion)
    property: the alert names the episode's property (waypoint -> waypoint signal, continuity -> continuity signal)
- Strict protocol-v2.1 reading: alerts in degraded windows do not count as detections ("telemetry degraded").
- False alarms per hour in the benign part of each run: windows that overlap no packet-level episode on their pair and
  are not within one window after one (the guard band). Poisson 95% CI.
"""
import argparse
import glob
import json
import os

import numpy as np
import pandas as pd
from scipy.stats import beta, chi2

from pipeline import causal


def cp(k, n):
    lo = beta.ppf(0.025, k, n - k + 1) if k else 0.0
    hi = beta.ppf(0.975, k + 1, n - k) if k < n else 1.0
    return lo, hi


def poisson(k, h):
    return (chi2.ppf(0.025, 2 * k) / 2 / h if k else 0.0), chi2.ppf(0.975, 2 * k + 2) / 2 / h


def episodes(runs):
    out = []
    for d in runs:
        m = causal.load_meta_v2(d)
        lo, hi = m["t_start"], m["t_start"] + m["duration"]
        for v in m["violations"]:
            if v["end"] <= lo or v["start"] >= hi:
                continue
            out.append(dict(run=os.path.basename(d), scenario=m["scenario"], pair=v["pair"], prop=v["kind"],
                            onset=v["start"], end=v["end"], dur=v["end"] - v["start"]))
    return pd.DataFrame(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--res", required=True); ap.add_argument("--runs", required=True)
    ap.add_argument("--window", type=float, default=60.0)
    a = ap.parse_args()
    W = a.window
    df = pd.read_csv(f"{a.res}/windows.csv")
    df["degraded"] = df.degraded.astype(bool)
    runs = sorted(d for d in glob.glob(a.runs) if os.path.exists(f"{d}/meta.json"))
    ep = episodes(runs)

    rows = []
    for e in ep.itertuples():
        g = df[(df.run == e.run) & (df.pair == e.pair) & (df.t < e.end) & (df.t + W > e.onset)]
        sig = "V21way" if e.prop == "waypoint" else "V21cont"
        r = dict(run=e.run, scenario=e.scenario, pair=e.pair, prop=e.prop, dur=round(e.dur))
        for crit, col in (("any", "V21"), ("property", sig)):
            for mode, gg in (("all", g), ("strict", g[~g.degraded])):
                hit = gg[gg[col] == 1]
                r[f"{crit}_{mode}"] = len(hit) > 0
                r[f"lat_{crit}_{mode}"] = hit.decision_t.min() - e.onset if len(hit) else np.nan
        rows.append(r)
    E = pd.DataFrame(rows, columns=["run", "scenario", "pair", "prop", "dur", "any_all", "any_strict", "property_all",
                                    "property_strict", "lat_property_strict"]) if not rows else pd.DataFrame(rows)
    E.to_csv(f"{a.res}/episodes_detail.csv", index=False)

    rep = ["# Held-out results (protocol v2.1, packet ground truth)\n",
           f"Runs: {len(runs)}; episodes inside the observation interval: {len(E)} "
           f"({E.groupby(['scenario', 'prop']).size().to_dict() if len(E) else {}})\n"]
    T = []
    for (s, p), g in ([] if E.empty else list(E.groupby(["scenario", "prop"])) + [(("all", "all"), E)]):
        r = dict(scenario=s, property=p, episodes=len(g), median_dur_s=round(g.dur.median()))
        for c in ("any_all", "any_strict", "property_all", "property_strict"):
            k = int(g[c].sum()); lo, hi = cp(k, len(g))
            r[c] = f"{k}/{len(g)} [{lo:.2f}, {hi:.2f}]"
        l = g.lat_property_strict.dropna()
        r["latency_med_s"] = round(l.median()) if len(l) else np.nan
        r["latency_max_s"] = round(l.max()) if len(l) else np.nan
        T.append(r)
    if T:
        rep.append("## Episode detection (Clopper-Pearson 95% CI); latency = onset -> decision time, property/strict\n\n"
                   + pd.DataFrame(T).to_markdown(index=False) + "\n")

    # benign portion of attack runs
    ben = (df.y_noguard == 0) & (df.y == 0)
    R = []
    for s, g in df[ben].groupby("scenario"):
        h = len(g) * W / 3600
        for col in ("V21", "V21s", "V2", "B4"):
            if col not in g:
                continue
            k = int(g[col].sum()); lo, hi = poisson(k, h)
            R.append(dict(scenario=s, detector=col, pair_hours=round(h, 2), alerts=k, fa_per_h=f"{k / h:.2f} [{lo:.2f}, {hi:.2f}]"))
    h = ben.sum() * W / 3600
    for col in ("V21", "V21s", "V2", "B4"):
        k = int(df[ben][col].sum()); lo, hi = poisson(k, h)
        R.append(dict(scenario="all", detector=col, pair_hours=round(h, 2), alerts=k, fa_per_h=f"{k / h:.2f} [{lo:.2f}, {hi:.2f}]"))
    rep.append("## False alarms in the benign part of the runs (per pair-hour, Poisson 95% CI)\n\n"
               + pd.DataFrame(R).to_markdown(index=False) + "\n")
    fa = df[ben & (df.V21s == 1)]
    rep.append("### V2.1 alerts in benign windows\n\n" + (fa[["run", "pair", "t", "V21way", "V21cont", "coverage_adj", "n_new",
               "invalid_drops_pair", "halfopen_bypass_frac", "share_shift"]].to_markdown(index=False) if len(fa) else "none") + "\n")
    deg = df[df.degraded]
    rep.append(f"## Degraded windows\n\n{len(deg)} windows ({deg.scenario.value_counts().to_dict()}); "
               f"median log completeness {deg.fw_log_completeness.median():.3f}; "
               f"{int(deg.V21.sum())} carried a v2.1 alert (reported as 'telemetry degraded').\n")
    open(f"{a.res}/heldout.md", "w").write("\n".join(rep))
    print("\n".join(rep))


if __name__ == "__main__":
    main()
