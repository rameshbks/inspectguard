"""F09/F10/F11/F12: stress replay through the CAUSAL pipeline (degradations applied to raw flow records and firewall
events before causal session assembly), many seeds, per-property metrics, rules v3 (frozen) and v3.1.

  INSPECTGUARD_INTENT=policy/intent_oci.json python3 -m pipeline.stress4 --runs RUN... --seeds 30 --out DIR

Per (run, condition, seed): for each included ground-truth episode, whether any actionable alert of the rule
overlaps it (generic) and whether the alert names its property (property-correct); benign windows (y == 0) give
false alarms (actionable alerts), degraded windows and exposure. Aggregation: per condition and seed, sums over runs;
then mean, SD, 5th/95th percentile over seeds.
"""
import argparse
import json
import os
import random
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from pipeline import causal
from pipeline.evaluate import guard_band
from pipeline.stress2 import make_drop

W = 60.0
VARIANTS = os.environ.get("IG_VARIANTS") == "1"
STOCH = [("fw_loss", 0.05), ("fw_loss", 0.2), ("fw_loss", 0.5), ("fw_burst", 0.2), ("flow_loss", 0.5),
         ("flow_loss", 0.95), ("pair_loss", 0.5), ("lifecycle", 0.5), ("combined", 0)]
DET = [("none", 0), ("fw_one_nva", 0)] + [("skew", s) for s in (-40, -20, -10, -5, 5, 10, 20, 40)]


def drop_for(kind, val, seed, t0):
    if kind == "none":
        return None
    if kind == "pair_loss":
        rng = random.Random(f"pair-{val}-{seed}")

        def fn(flows, fw):
            return flows, [x for x in fw if not (causal._pair_of(x["key"]) == "app>onprem" and rng.random() < val)]
        return fn
    return make_drop(kind, val, seed, t0)


def one(args):
    run, kind, val, seed = args
    meta0 = json.load(open(os.path.join(run, "meta.json")))
    df, meta = causal.build(run, drop_fn=drop_for(kind, val, seed, meta0["t_start"]))
    df["y"] = guard_band(df, os.path.dirname(run), W, loader=causal.load_meta_v2)
    rules = {}
    w, c, a, anyal, state, *_ = causal.rule_v3(df)
    rules["v3"] = (w, c, a, state)
    r = causal.rule_v31(df)
    rules["v31"] = (r["way"], r["cont"], r["alert"], r["state"])
    if VARIANTS:                                    # F10: continuity variants on top of v3.1 coverage evidence
        D = df.invalid_drops_pair.values; Nn = np.maximum(np.nan_to_num(df.counter_pair.values), 1)
        known = r["continuity_known"] == 1
        for name, K in (("cov+D>100", D > 100), ("cov+D>20", D > 20), ("cov+D>50", D > 50),
                        ("cov+rate>0.05", (D / Nn > 0.05) & (D > 5))):
            K = K & known
            al = (r["way"] == 1) | K
            st = np.where(al, "violation", np.where(r["state"] == "violation", "healthy", r["state"]))
            rules[name] = (r["way"], K.astype(int), al.astype(int), st)
    lo, hi = meta["t_start"], meta["t_start"] + meta["duration"]
    out = []
    for name, (fw_, fc_, al, st) in rules.items():
        d = df.assign(fW=fw_, fC=fc_, alert=al, state=st)
        row = dict(run=meta["run_id"], scenario=meta["scenario"], cond=kind, level=val, seed=seed, rule=name)
        for prop, col in (("waypoint", "fW"), ("continuity", "fC")):
            n = det = cor = 0
            for v in meta["violations"]:
                if v["kind"] != prop or v["end"] <= lo or v["start"] >= hi:
                    continue
                g = d[(d.pair == v["pair"]) & (d.t < v["end"]) & (d.t + W > v["start"]) & (d.alert == 1)]
                n += 1; det += len(g) > 0; cor += (g[col] == 1).any()
            row.update({f"{prop}_eps": n, f"{prop}_det": det, f"{prop}_cor": cor})
        ben = d.y == 0
        row.update(benign_h=ben.sum() * W / 3600, fa=int((ben & (d.alert == 1)).sum()),
                   degraded_h=(ben & (d.state == "degraded")).sum() * W / 3600,
                   viol_windows=int((d.y == 1).sum()), viol_degraded=int(((d.y == 1) & (d.state == "degraded")).sum()))
        out.append(row)
    return out


def summarize(R):
    g = R.groupby(["rule", "cond", "level", "seed"]).sum(numeric_only=True).reset_index()
    g["recall"] = (g.waypoint_det + g.continuity_det) / (g.waypoint_eps + g.continuity_eps)
    g["W_recall"] = g.waypoint_det / g.waypoint_eps
    g["W_correct"] = g.waypoint_cor / g.waypoint_eps
    g["C_recall"] = g.continuity_det / g.continuity_eps
    g["C_correct"] = g.continuity_cor / g.continuity_eps
    g["fa_per_h_nondeg"] = g.fa / (g.benign_h - g.degraded_h).clip(lower=1e-9)
    g["fa_per_h_total"] = g.fa / g.benign_h
    g["benign_degraded_share"] = g.degraded_h / g.benign_h
    g["viol_degraded_share"] = g.viol_degraded / g.viol_windows
    cols = ["recall", "W_recall", "W_correct", "C_recall", "C_correct", "fa_per_h_nondeg", "fa_per_h_total",
            "benign_degraded_share", "viol_degraded_share"]
    agg = g.groupby(["rule", "cond", "level"])[cols].agg(["mean", "std", lambda x: x.quantile(.05),
                                                         lambda x: x.quantile(.95)])
    agg.columns = [f"{a}_{b if isinstance(b, str) else ''}".replace("<lambda_0>", "p05").replace("<lambda_1>", "p95")
                   for a, b in agg.columns]
    agg["seeds"] = g.groupby(["rule", "cond", "level"]).seed.nunique()
    return g, agg.reset_index()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", nargs="+", required=True)
    ap.add_argument("--seeds", type=int, default=30)
    ap.add_argument("--out", required=True)
    ap.add_argument("--jobs", type=int, default=2)
    ap.add_argument("--conds", default="", help="override conditions, e.g. 'fw_loss:0.1,none:0' (stochastic ones get --seeds seeds)")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    if a.conds:
        cs = [(c.split(":")[0], float(c.split(":")[1])) for c in a.conds.split(",")]
        DET = [c for c in cs if c[0] in ("none", "fw_one_nva", "skew")]
        STOCH = [c for c in cs if c not in DET]
    per_run = len(DET) + len(STOCH) * a.seeds
    jobs = [j for r in a.runs for j in ([(r, k, v, 1) for k, v in DET] +
                                        [(r, k, v, s) for k, v in STOCH for s in range(1, a.seeds + 1)])]
    rows = []
    prev = f"{a.out}/stress4_rows.csv"
    if os.path.exists(prev):                       # resume: keep finished (run, condition, seed) jobs
        P = pd.read_csv(prev); rows = P.to_dict("records")
        done = {(r, c, float(l), int(s)) for r, c, l, s in P[["run", "cond", "level", "seed"]].drop_duplicates().values}
        jobs = [j for j in jobs if (os.path.basename(j[0]), j[1], float(j[2]), j[3]) not in done]
        print(f"resume: {len(done)} done, {len(jobs)} to go", flush=True)
    with ProcessPoolExecutor(a.jobs) as ex:
        for i, res in enumerate(ex.map(one, jobs, chunksize=max(1, min(per_run, len(jobs) // (4 * a.jobs) or 1)))):
            rows += res
            if i % 200 == 0:
                print(f"{i}/{len(jobs)}", flush=True)
                pd.DataFrame(rows).to_csv(f"{a.out}/stress4_rows.csv", index=False)
    R = pd.DataFrame(rows); R.to_csv(f"{a.out}/stress4_rows.csv", index=False)
    g, agg = summarize(R)
    g.to_csv(f"{a.out}/stress4_per_seed.csv", index=False); agg.to_csv(f"{a.out}/stress4_summary.csv", index=False)
    print(agg.round(3).to_string())
