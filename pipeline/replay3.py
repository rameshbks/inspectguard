"""Replay studies for the v3 estimator on recorded runs (Draft 2 review P0-01, P0-02, P1-02, P1-03).
All are REPLAY results on recorded OCI telemetry with an emulated per-pair unique counter; they are labelled as such.

  INSPECTGUARD_INTENT=policy/intent_oci.json python3 -m pipeline.replay3 sensitivity --runs '/data/N[24]_*' --out res
  INSPECTGUARD_INTENT=policy/intent_oci.json python3 -m pipeline.replay3 stress --runs '/data/heldST/*' --out res

sensitivity: in healthy runs, a share f of one pair's connections is made to bypass both appliances (their firewall
  events disappear and the emulated counter never sees them; flow logs keep them), optionally at reduced session volume
  (all records thinned jointly) and with random firewall-log loss. Every window of the pair is then a violation of size
  f; we report the share of windows with a waypoint alert, and alerts at f = 0 (false alarms). The v2.1 rule is
  replayed alongside, including with the retransmission-inflated counter observed in S2 (x1.5), to show masking.
stress: the protocol-v2 degradation conditions plus pair-selective log loss, scored with the ledger rules.
"""
import argparse
import glob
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


def pair_of(key):
    return causal.PAIR_NAME.get((causal.zone(key[0]), causal.zone(key[1])))


# ------------------------------------------------------------------ sensitivity
def sens_one(args):
    run, pair, f, vol, loss, seed = args
    rng = random.Random(f"{run}-{pair}-{f}-{vol}-{loss}-{seed}")
    keep_vol, bypass = {}, {}

    def k5(key):
        return tuple(key[:4])

    def pre(flows, fw):
        out_f = []
        for x in flows:
            k = k5(x["key"])
            if k not in keep_vol:
                keep_vol[k] = rng.random() < vol
                bypass[k] = pair_of(x["key"]) == pair and rng.random() < f
            if keep_vol[k]:
                out_f.append(x)
        out_w = []
        for x in fw:
            k = k5(x["key"])
            if k in keep_vol and (not keep_vol[k] or bypass[k]):
                continue                      # thinned away, or bypassed: the firewall never saw it
            if k not in keep_vol and rng.random() >= vol:
                continue
            out_w.append(x)
        return out_f, out_w

    def post(flows, fw):
        return flows, [x for x in fw if rng.random() >= loss]

    df, meta = causal.build(run, emulate_unique=True, pre_fn=pre, drop_fn=post if loss else None)
    df = df[df.pair == pair].copy()
    w3, c3, a3, any3, state, ub, Ct, k = causal.rule_v3(df)
    # (b) the reviewer's masking case: same estimator, but the counter over-counts by x1.5 (retransmitted SYNs, as in S2)
    infl = df.copy(); infl["counter_pair"] = infl.counter_pair * 1.5
    wi, _, _, _, st_i, *_ = causal.rule_v3(infl)
    # (c) the v2.1 form of the bound (Wilson on corrected coverage, no kappa-noise term), same per-pair unique counter
    n = df.n_new.astype(float)
    wb = ((n > 0) & (causal.wilson_upper(np.minimum(np.nan_to_num(Ct, nan=1.0), 1.0), n) < 0.95)).values
    ok = df.n_new > 0
    nd = (state != "degraded")
    return dict(run=os.path.basename(run), pair=pair, f=f, vol=vol, loss=loss, seed=seed, windows=int(ok.sum()),
                n_med=float(df[ok].n_new.median()), v3_alert=int(((w3 == 1) & nd & ok).sum()),
                v3_degraded=int(((state == "degraded") & ok).sum()),
                inflated_alert=int(((wi == 1) & (st_i != "degraded") & ok.values).sum()),
                nobound_alert=int((wb & nd & ok.values).sum()))


def sensitivity(runs, out):
    fs = [0, 0.01, 0.02, 0.05, 0.06, 0.10, 0.25, 0.5, 1.0]
    vols = [1.0, 0.35, 0.12]
    losses = [0.0, 0.05, 0.2, 0.5]
    jobs = [(r, p, f, v, l, s) for r in runs for p in ("app>db", "app>onprem") for f in fs for v in vols
            for l in losses for s in (1,)]
    with ProcessPoolExecutor(max_workers=os.cpu_count()) as ex:
        R = pd.DataFrame(list(ex.map(sens_one, jobs, chunksize=2)))
    R.to_csv(f"{out}/sensitivity_runs.csv", index=False)
    g = R.groupby(["pair", "vol", "loss", "f"]).agg(windows=("windows", "sum"), n_med=("n_med", "median"),
                                                     v3=("v3_alert", "sum"), v3_deg=("v3_degraded", "sum"),
                                                     infl=("inflated_alert", "sum"), nobound=("nobound_alert", "sum"))
    for c in ("v3", "infl", "nobound", "v3_deg"):
        g[c + "_rate"] = (g[c] / g.windows).round(3)
    g = g.reset_index()
    g.to_csv(f"{out}/sensitivity.csv", index=False)
    txt = ("# Replay sensitivity (emulated unique counter; share of violating windows with a waypoint alert; "
           "f = 0 rows are false-alarm rates)\n\n" + g[["pair", "vol", "n_med", "loss", "f", "windows", "v3_rate",
                                                       "v3_deg_rate", "infl_rate", "nobound_rate"]].to_markdown(index=False))
    open(f"{out}/sensitivity.md", "w").write(txt)
    print(txt)


# ------------------------------------------------------------------ stress
CONDS = [("none", 0, 0)]
for seed in (1, 2, 3):
    CONDS += [("fw_loss", p, seed) for p in (0.05, 0.2, 0.5)]
    CONDS += [("fw_burst", 0.2, seed), ("lifecycle", 0.2, seed), ("lifecycle", 0.5, seed)]
    CONDS += [("flow_loss", p, seed) for p in (0.5, 0.95)]
    CONDS += [("combined", 0, seed), ("pair_loss", 0.5, seed)]
CONDS += [("fw_one_nva", 0, 1)] + [("skew", s, 1) for s in (-40, -20, -10, -5, 5, 10, 20, 40)]


def stress_one(args):
    run, kind, val, seed = args
    t0 = json.load(open(os.path.join(run, "meta.json")))["t_start"]
    if kind == "pair_loss":                     # selective: half of the on-prem pair's firewall log lines are lost
        rng = random.Random(f"pair-{seed}")

        def fn(flows, fw):
            return flows, [x for x in fw if not (pair_of(x["key"]) == "app>onprem" and rng.random() < val)]
    else:
        fn = None if kind == "none" else make_drop(kind, val, seed, t0)
    v3run = json.load(open(os.path.join(run, "meta.json"))).get("protocol") == "v3"
    df, meta = causal.build(run, emulate_unique=not v3run, drop_fn=fn)   # v3 runs carry real unique counters
    df["y"] = guard_band(df, os.path.dirname(run), W, loader=causal.load_meta_v2)
    w, c, a, anyal, state, ub, Ct, k = causal.rule_v3(df)
    df["alert"], df["state"] = a, state
    eps = []
    lo, hi = meta["t_start"], meta["t_start"] + meta["duration"]
    for v in meta["violations"]:
        if v["end"] <= lo or v["start"] >= hi:
            continue
        g = df[(df.pair == v["pair"]) & (df.t < v["end"]) & (df.t + W > v["start"]) & (df.alert == 1)]
        eps.append(len(g) > 0)
    ben = (df.y == 0)
    nd = ben & (df.state != "degraded")
    return dict(run=os.path.basename(run), cond=kind, val=val, seed=seed, episodes=len(eps), detected=sum(eps),
                benign_h=ben.sum() * W / 3600, nondeg_h=nd.sum() * W / 3600, fa=int(df[nd].alert.sum()),
                degraded_h=(ben & (df.state == "degraded")).sum() * W / 3600)


def stress(runs, out):
    jobs = [(r, k, v, s) for (k, v, s) in CONDS for r in runs]
    with ProcessPoolExecutor(max_workers=os.cpu_count()) as ex:
        R = pd.DataFrame(list(ex.map(stress_one, jobs, chunksize=2)))
    R.to_csv(f"{out}/stress3_runs.csv", index=False)
    rows = []
    for (k, v), g in R.groupby(["cond", "val"]):
        per = g.groupby("seed").agg(e=("episodes", "sum"), d=("detected", "sum"), fa=("fa", "sum"),
                                    h=("nondeg_h", "sum"), b=("benign_h", "sum"), dg=("degraded_h", "sum"))
        rec = per.d / per.e; fah = per.fa / per.h; ab = per.dg / per.b
        rows.append({"condition": k, "level": v, "seeds": len(per),
                     "episode recall": f"{rec.mean():.3f}" + (f" ±{rec.std():.3f}" if len(per) > 1 else ""),
                     "FA/pair-h (non-degraded)": f"{fah.mean():.2f}" + (f" ±{fah.std():.2f}" if len(per) > 1 else ""),
                     "benign degraded share": f"{ab.mean():.2f}", "episodes": int(per.e.iloc[0]),
                     "benign pair-h": round(per.b.iloc[0], 1)})
    T = pd.DataFrame(rows)
    T.to_csv(f"{out}/stress3.csv", index=False)
    txt = "# Replay stress, rule v3 (emulated unique counter)\n\n" + T.to_markdown(index=False)
    open(f"{out}/stress3.md", "w").write(txt)
    print(txt)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["sensitivity", "stress"])
    ap.add_argument("--runs", nargs="+", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    runs = sorted({d for g in a.runs for d in glob.glob(g) if os.path.exists(f"{d}/meta.json")})
    os.makedirs(a.out, exist_ok=True)
    (sensitivity if a.mode == "sensitivity" else stress)(runs, a.out)


if __name__ == "__main__":
    main()
