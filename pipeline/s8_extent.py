"""PROTOCOL_S8 deviation D1 (declared after the runs): episode extent for long-lived sessions.

The frozen ground truth (Sec. 3) dates each W-EST connection at its FIRST unseen data segment, so a bypass that
keeps 6 established sessions uninspected for 5 minutes becomes a ~2-s episode, and every later window of the hold
is labelled benign. Here a connection's violation lasts from its first to its last unseen data segment (same
per-segment test as the frozen code: delivered at an endpoint, no appliance received it within +-1 s), and
episodes are the frozen ones (>= 3 connections per pair, gaps <= 60 s) built over these extents. Continuity at the
revert is taken from kernel invalid-state drops (IG-INV) of established connections, >= 3 per pair.
Windows are relabelled with the frozen guard band; detection uses the frozen matching (an alert window on the same
pair overlapping the episode). Detector outputs are read from the ledgers of pipeline.s8_analysis.

usage: python3 -m pipeline.s8_extent <runs dir> <out.md>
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


def main(runs_dir, out):
    runs = sorted(glob.glob(runs_dir + "/*_s5*[0-9]"))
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
    for rule in ("v3", "v31", "v32"):
        w = pd.read_csv(f"res_s8_{rule}/windows.csv")
        lab, y = [], []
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
            rows.append(dict(rule=rule, run=v.run, pair=v.pair, prop=v.prop, phase=v.phase, dur_s=round(v.end - v.onset), conns=v.n,
                             detected=len(g) > 0, property_correct=bool((g[col] == 1).any()) if len(g) else False,
                             latency_s=round(first - v.onset) if first is not None else None))
        b = w[w.y2 == 0]
        fa.append(dict(rule=rule, benign_windows=len(b), pair_hours=round(len(b) / 60, 2),
                       false_alarms=int(b.alert.sum()), C8_false_alarms=int(b[b.run.str.startswith("C8")].alert.sum()),
                       E_alarms_benign=0 if "reason" not in b else int(b.reason.fillna("").str.contains("established_uninspected").sum())))
    R = pd.DataFrame(rows)
    R = R.merge(E[["run", "pair", "prop", "onset", "phase"]].assign(onset=E.onset.round(3)), how="left", left_on=["run","pair","prop","onset_key"], right_on=["run","pair","prop","onset"]) if False else R
    S = R.groupby(["rule", "prop", "phase"]).agg(episodes=("run", "size"), detected=("detected", "sum"),
                                        property_correct=("property_correct", "sum"),
                                        latency_median_s=("latency_s", "median"), latency_max_s=("latency_s", "max"))
    txt = ["# PROTOCOL_S8 deviation D1: episode extent for long-lived sessions (declared after the runs)\n",
           __doc__.split("usage")[0].strip(), "\n## Episodes (extent definition)\n", E.drop(columns=["onset", "end"]).round(1).to_markdown(index=False),
           "\n## Detection by rule\n", S.to_markdown(), "\n## False alarms (windows benign under D1)\n",
           pd.DataFrame(fa).to_markdown(index=False), "\n## Per episode\n", R.to_markdown(index=False)]
    open(out, "w").write("\n".join(txt) + "\n")
    print(E.round(1).to_string()); print(S.to_string()); print(pd.DataFrame(fa).to_string())


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
