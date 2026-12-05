"""Idealized route-compliance baselines (reviewer request): a checker that reads the route tables every P seconds (or on
every route-change event) and knows exactly which state is non-compliant. Scored on packet-level episodes.
A route check can only see scenarios whose cause is a route that bypasses the firewall (S1, S4, S5, S6); S2, S3 and
the continuity episodes at route changes are invisible to it by construction.

  python3 -m pipeline.route_baseline --runs '/data/heldS/*' '/data/heldB/*' --out route_baseline.md
"""
import argparse, glob, json, os, zlib
import numpy as np, pandas as pd
from pipeline.heldout import episodes


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", nargs="+", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--audit-delay", type=float, default=0.0, help="event-driven: delivery delay of the change event (s)")
    a = ap.parse_args()
    seen, runs = set(), []
    for d in sorted(d for g in a.runs for d in glob.glob(g) if os.path.exists(f"{d}/meta.json")):
        if os.path.basename(d) not in seen:
            seen.add(os.path.basename(d)); runs.append(d)
    ep = episodes(runs)
    rows = []
    for P in (30, 60, 120, 300, "event"):
        det = {"waypoint": [0, 0], "continuity": [0, 0]}; lat = []
        for e in ep.itertuples():
            m = json.load(open(f"{[r for r in runs if os.path.basename(r) == e.run][0]}/meta.json"))
            det[e.prop][1] += 1
            ev = [x["t"] for x in m["events"] if x["event"] in ("apply", "revert")]
            routed = m["scenario"].startswith(("S1", "S4", "S5", "S6", "S7"))   # S7 uses the S4 routes
            if not routed or len(ev) < 2 or e.prop != "waypoint":
                continue
            if P == "event":
                t_det = ev[0] + a.audit_delay
            else:
                polls = m["t_start"] + np.arange(0, m["duration"], P) + (zlib.crc32(e.run.encode()) % P)   # deterministic arbitrary phase
                hit = polls[(polls >= ev[0]) & (polls < ev[1])]
                if not len(hit):
                    continue
                t_det = hit[0]
            if t_det <= e.end + 60:
                det[e.prop][0] += 1; lat.append(t_det - e.onset)
        rows.append({"checker": f"route poll {P} s" if P != "event" else "route change event (ideal)",
                     "waypoint episodes": f"{det['waypoint'][0]}/{det['waypoint'][1]}",
                     "continuity episodes": f"{det['continuity'][0]}/{det['continuity'][1]}",
                     "median latency s": round(float(np.median(lat))) if lat else np.nan,
                     "max latency s": round(float(np.max(lat))) if lat else np.nan})
    T = pd.DataFrame(rows); txt = "# Idealized route-compliance baselines\n\n" + T.to_markdown(index=False) + "\n"
    open(a.out, "w").write(txt); print(txt)


if __name__ == "__main__":
    main()
