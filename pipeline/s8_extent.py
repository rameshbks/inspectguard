"""PROTOCOL_S8 deviation D1 (declared after the runs): episode extent for long-lived sessions.

The frozen ground truth (Sec. 3) dates each W-EST connection at its FIRST unseen data segment, so a bypass that
keeps 6 established sessions uninspected for 5 minutes becomes a ~2-s episode, and every later window of the hold
is labelled benign. Here a connection's violation lasts from its first to its last unseen data segment (same
per-segment test as the frozen code: delivered at an endpoint, no appliance received it within +-1 s), and
episodes are the frozen ones (>= 3 connections per pair, gaps <= 60 s) built over these extents. Continuity at the
revert is taken from kernel invalid-state drops (IG-INV) of established connections, >= 3 per pair.
Windows are relabelled with the frozen guard band; detection uses the frozen matching (an alert window on the same
pair overlapping the episode). Detector outputs are read from the ledgers of pipeline.s8_analysis.

usage: python3 -m pipeline.s8_extent '<runs glob>' <ledger prefix, e.g. res_s8_> <out.md>
  (ledgers <prefix>v3, <prefix>v31, <prefix>v32 from pipeline.s8_analysis)
"""
import glob, json, os, sys
from collections import defaultdict
import pandas as pd
from pipeline import ground_truth as gt

W = 60


def extents(run):
    cmap, _ = gt.clock_maps(run)
    seen = defaultdict(lambda: defaultdict(list))
    for name in ("nva1", "nva2", "app", "db", "onprem"):
        fix = cmap.get(name)
        for t, d, ttl, s, sp, dst, dp, fl in gt.packets(os.path.join(run, f"gt_{name}.log")):
            if "P" not in fl or d != "In":
                continue
            t = fix(t) if fix else t
            key = (s, sp, dst, dp) if s.startswith(gt.APP_NET) else (dst, dp, s, sp)
            if gt.pair_of(key[0], key[2]):
                seen[key][name].append(t)
    out = []
    for key, ev in seen.items():
        ep = "db" if key[2].startswith(gt.DB_NET) else "onprem"
        fw = sorted(ev.get("nva1", []) + ev.get("nva2", []))
        unseen = sorted(t for w in (ep, "app") for t in ev.get(w, []) if not gt._near(fw, t, gt.PSH_TOL))
        if len(unseen) >= 2:
            out.append(dict(pair=gt.pair_of(key[0], key[2]), prop="waypoint", a=unseen[0], b=unseen[-1]))
    inv = gt.inv_evidence(run) or {}
    per = defaultdict(list)
    for n, d in inv.items():
        for key, ts in d.items():
            if gt.pair_of(key[0], key[2]):
                per[key] += ts
    for key, ts in per.items():          # one violation per drop cluster (gap > MERGE_GAP splits)
        ts = sorted(ts); a = b = ts[0]
        for t in ts[1:] + [float("inf")]:
            if t - b > gt.MERGE_GAP:
                out.append(dict(pair=gt.pair_of(key[0], key[2]), prop="continuity", a=a, b=b)); a = t
            b = t
    return out


def episodes(ext):
    eps = []
    for (pair, prop) in sorted({(e["pair"], e["prop"]) for e in ext}):
        xs = sorted((e["a"], e["b"]) for e in ext if e["pair"] == pair and e["prop"] == prop)
        cur, end = [], None
        for a, b in xs + [(float("inf"), float("inf"))]:
            if cur and a - end > gt.MERGE_GAP:
                if len(cur) >= gt.MIN_CONN:
                    eps.append(dict(pair=pair, prop=prop, onset=cur[0][0], end=end, n=len(cur)))
                cur, end = [], None
            cur.append((a, b)); end = b if end is None else max(end, b)
    return eps


def ci(k, n):
    """Exact two-sided 95% Clopper-Pearson interval."""
    from scipy.stats import beta
    lo = 0.0 if k == 0 else beta.ppf(0.025, k, n - k + 1)
    hi = 1.0 if k == n else beta.ppf(0.975, k + 1, n - k)
    return f"{lo:.3f}-{hi:.3f}"


def variants(w):
    """Pre-registered secondary disruption variants (PROTOCOL_S8b Sec. 5) on top of v3.1 windows."""
    D = w.invalid_drops_pair.fillna(0).values; N = w.counter_pair.fillna(0).clip(lower=1).values
    known = (w.continuity_known == 1).values if "continuity_known" in w else True
    out = {}
    for name, K in (("v31+D>20", D > 20), ("v31+rate>0.05", (D / N > 0.05) & (D > 5))):
        K = K & known
        out[name] = w.assign(fC=(w.fC.astype(bool) | K).astype(int), alert=((w.alert == 1) | K).astype(int))
    return out


def main(runs_glob, res_prefix, out):
    runs = sorted(glob.glob(runs_glob))
    E = []
    for r in runs:
        for e in episodes(extents(r)):
            m = json.load(open(r + "/meta.json")); ev = {k["event"]: k["t"] for k in m["events"]}
            phase = "apply" if abs(e["onset"] - ev.get("apply", 1e18)) < 30 else (
                "revert" if abs(e["onset"] - ev.get("revert", 1e18)) < 30 else "other")
            E.append(dict(run=os.path.basename(r), phase=phase if e["prop"] == "continuity" else "hold",
                          onset_rel_apply=round(e["onset"] - ev.get("apply", 0), 1), dur_s=round(e["end"] - e["onset"], 1), **e))
    E = pd.DataFrame(E)
    rows, fa = [], []
    W31 = pd.read_csv(f"{res_prefix}v31/windows.csv")
    tables = {rule: pd.read_csv(f"{res_prefix}{rule}/windows.csv") for rule in ("v3", "v31", "v32")}
    tables.update(variants(W31))
    for rule, w in tables.items():
        y = []
        for _, x in w.iterrows():
            g = E[(E.run == x.run) & (E.pair == x.pair)] if len(E) else E
            ov = [max(0, min(x.t + W, v.end) - max(x.t, v.onset)) for v in g.itertuples()]
            pos = any(o > 0 for o in ov)
            guard = any((0 < o < W / 2) for o in ov) or any(v.end <= x.t < v.end + W for v in g.itertuples())
            y.append(1 if pos and not guard else (-1 if (pos or guard) else 0))
        w["y2"] = y
        for v in E.itertuples():
            g = w[(w.run == v.run) & (w.pair == v.pair) & (w.t < v.end) & (w.t + W > v.onset) & (w.alert == 1)]
            col = "fW" if v.prop == "waypoint" else "fC"
            first = g.decision_t.min() if len(g) else None
            rows.append(dict(rule=rule, run=v.run, pair=v.pair, prop=v.prop, phase=v.phase, dur_s=round(v.end - v.onset),
                             conns=v.n, detected=len(g) > 0,
                             property_correct=bool((g[col] == 1).any()) if len(g) else False,
                             latency_s=round(first - v.onset) if first is not None else None))
        b = w[w.y2 == 0]
        n_fa = int(b.alert.sum()); ph = len(b) / 60
        from scipy.stats import chi2
        fa.append(dict(rule=rule, benign_windows=len(b), pair_hours=round(ph, 2), false_alarms=n_fa,
                       fa_per_h=round(n_fa / ph, 3) if ph else None,
                       fa_upper95_per_h=round(chi2.ppf(0.95, 2 * n_fa + 2) / 2 / ph, 3) if ph else None,
                       C8_false_alarms=int(b[b.run.str.startswith("C8")].alert.sum()),
                       E_alarms_benign=0 if "reason" not in b else int(b.reason.fillna("").str.contains("established_uninspected").sum())))
    R = pd.DataFrame(rows)
    S = R.groupby(["rule", "prop", "phase"]).agg(episodes=("run", "size"), detected=("detected", "sum"),
                                                property_correct=("property_correct", "sum"),
                                                latency_median_s=("latency_s", "median"), latency_max_s=("latency_s", "max"),
                                                runs=("run", "nunique")).reset_index()
    S["episode_CI95_property_correct"] = [ci(int(k), int(n)) for k, n in zip(S.property_correct, S.episodes)]
    RL = R.groupby(["rule", "prop", "phase", "run"]).property_correct.all().reset_index().groupby(
        ["rule", "prop", "phase"]).agg(runs=("run", "size"), runs_all_correct=("property_correct", "sum")).reset_index()
    RL["run_CI95"] = [ci(int(k), int(n)) for k, n in zip(RL.runs_all_correct, RL.runs)]
    txt = ["# S8 scoring with episode extent (D1; primary scoring of PROTOCOL_S8b)\n",
           __doc__.split("usage")[0].strip(),
           "\nRules v31+D>20 and v31+rate>0.05 are the secondary disruption variants (pre-registered in PROTOCOL_S8b; "
           "exploratory for the first S8 campaign).\n",
           "\n## Episodes (extent definition)\n", E.drop(columns=["onset", "end"]).round(1).to_markdown(index=False),
           "\n## Detection by rule (episode level, exact 95% CI on property-correct)\n", S.to_markdown(index=False),
           "\n## Run level (every episode of the phase property-correct in the run; exact 95% CI)\n", RL.to_markdown(index=False),
           "\n## False alarms (windows benign under D1; Poisson one-sided 95% upper bound)\n",
           pd.DataFrame(fa).to_markdown(index=False), "\n## Per episode\n", R.to_markdown(index=False)]
    open(out, "w").write("\n".join(txt) + "\n")
    print(S.to_string()); print(RL.to_string()); print(pd.DataFrame(fa).to_string())


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3])
