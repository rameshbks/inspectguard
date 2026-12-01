"""Stress test v2 on the causal detector (protocol v2, Sec. 5). Telemetry degradations are applied in memory to
recorded runs; counters are left untouched (they come from the appliance kernel, not the log pipeline).

Conditions (each alone, 3 random seeds where random):
  fw_loss p        random loss of whole firewall sessions from the log              (hardening condition)
  fw_burst         firewall log lost in 120-s bursts every 600 s (20% loss)       (held out)
  fw_one_nva       the whole log of nva1 lost                                    (held out)
  lifecycle p      reply evidence (UPDATE/DESTROY) lost for a share p of sessions (held out)
  flow_loss p      random loss of flow-log sessions (= sampling)                  (hardening condition)
  skew s           firewall clock offset s seconds, positive and negative        (s=+1..10 hardening, rest held out)
  combined         fw_loss 0.2 + flow_loss 0.5 + skew -10                         (held out)

  INSPECTGUARD_INTENT=policy/intent_oci_novpn.json python3 -m pipeline.stress2 --runs '/data/tierA/*_17*' --out res
"""
import argparse
import glob
import os
import random
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from pipeline import causal
from pipeline.evaluate import guard_band

CONDS = [("none", 0, 0)]
for seed in (1, 2, 3):
    CONDS += [("fw_loss", p, seed) for p in (0.05, 0.2, 0.5)]
    CONDS += [("fw_burst", 0.2, seed), ("lifecycle", 0.2, seed), ("lifecycle", 0.5, seed)]
    CONDS += [("flow_loss", p, seed) for p in (0.5, 0.95)]
    CONDS += [("combined", 0, seed)]
CONDS += [("fw_one_nva", 0, 1)] + [("skew", s, 1) for s in (-40, -20, -10, -5, 5, 10, 20, 40)]
HELD_OUT = {"fw_burst", "fw_one_nva", "lifecycle", "combined"}


def make_drop(kind, val, seed, t0):
    rng = random.Random(f"{kind}-{val}-{seed}")

    def lose(xs, p):
        return [x for x in xs if rng.random() >= p]

    def shift(fw, s):
        out = []
        for x in fw:
            y = dict(x); y["t_new"] += s
            if y["t_reply"] is not None:
                y["t_reply"] += s
            out.append(y)
        return out

    def fn(flows, fw):
        if kind == "fw_loss":
            fw = lose(fw, val)
        elif kind == "fw_burst":
            ph = rng.uniform(0, 600)
            fw = [x for x in fw if ((x["t_new"] - t0 - ph) % 600) >= 120]
        elif kind == "fw_one_nva":
            fw = [x for x in fw if x["fw"] != "nva1"]
        elif kind == "lifecycle":
            fw = [dict(x, t_reply=None) if rng.random() < val else x for x in fw]
        elif kind == "flow_loss":
            flows = lose(flows, val)
        elif kind == "skew":
            fw = shift(fw, val)
        elif kind == "combined":
            fw = shift(lose(fw, 0.2), -10)
            flows = lose(flows, 0.5)
        return flows, fw
    return fn


def one(args):
    run, kind, val, seed = args
    import json
    t0 = json.load(open(os.path.join(run, "meta.json")))["t_start"]
    df, _ = causal.build(run, drop_fn=None if kind == "none" else make_drop(kind, val, seed, t0))
    df["y"] = guard_band(df, os.path.dirname(run), 60.0, loader=causal.load_meta_v2)   # packet ground truth, as df.label
    df["V2"] = causal.rule_v2(df)[2]
    df["V21"] = causal.rule_v21(df)[2]
    df["B4"] = causal.rule(df, adj=False)
    df["cond"], df["val"], df["rep"] = kind, val, seed
    return df[["run", "scenario", "pair", "y", "V2", "V21", "B4", "degraded", "cond", "val", "rep"]]


def f1(g, col):
    g = g[g.y >= 0]
    tp = ((g.y == 1) & (g[col] == 1)).sum(); fp = ((g.y == 0) & (g[col] == 1)).sum(); fn = ((g.y == 1) & (g[col] == 0)).sum()
    return 2 * tp / (2 * tp + fp + fn) if tp else 0.0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", required=True); ap.add_argument("--out", required=True)
    a = ap.parse_args()
    runs = sorted(d for d in glob.glob(a.runs) if os.path.exists(f"{d}/meta.json"))
    jobs = [(r, k, v, s) for (k, v, s) in CONDS for r in runs]
    with ProcessPoolExecutor(max_workers=os.cpu_count()) as ex:
        df = pd.concat(ex.map(one, jobs, chunksize=2), ignore_index=True)
    os.makedirs(a.out, exist_ok=True)
    df.to_csv(f"{a.out}/stress2_windows.csv.gz", index=False)
    rows = []
    for (k, v), g in df.groupby(["cond", "val"]):
        r = {"condition": k, "level": v, "held_out": k in HELD_OUT or (k == "skew" and (v < 0 or v > 10))}
        for det in ("V21", "V2", "B4"):
            per = []
            for rep, h in g.groupby("rep"):
                sc = {s: f1(x, det) for s, x in h[~h.scenario.str.startswith(("B0", "N"))].groupby("scenario")}
                # benign windows of every run (no packet-level violation on the pair, outside the guard band);
                # alerts in degraded windows are reported as degraded, not as false alarms
                b0 = h[(h.y == 0) & (~h.degraded)]
                fa = b0[det].sum() / (len(b0) / 60) if len(b0) else np.nan
                per.append((min(sc.values()) if sc else np.nan, fa))
            mins, fas = zip(*per)
            r[f"{det} min F1"] = f"{np.mean(mins):.2f}" + (f" ±{np.std(mins):.2f}" if len(mins) > 1 else "")
            r[f"{det} FA/h"] = f"{np.mean(fas):.2f}" + (f" ±{np.std(fas):.2f}" if len(fas) > 1 else "")
        r["degraded %"] = round(100 * g.degraded.mean(), 1)
        rows.append(r)
    res = pd.DataFrame(rows)
    res.to_csv(f"{a.out}/stress2.csv", index=False)
    print(res.to_string(index=False))


if __name__ == "__main__":
    main()
