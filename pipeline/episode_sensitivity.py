"""F18: sensitivity of detection and false alarms to the episode definition. Frozen v3 alerts (windows.csv) are kept;
only the ground-truth episode construction varies (minimum connections, merge gap) and the guard band."""
import glob, json, os, sys
import numpy as np, pandas as pd
import os as _os; DATA = _os.environ.get('IG_DATA', 'runs_oci')  # unpacked Zenodo archives
res = sys.argv[1]; out = sys.argv[2]
w = pd.read_csv(f'{res}/windows.csv'); W = 60.0
conns = {}
for f in glob.glob(f'{DATA}/v3b[123]/*_1796*[0-9]/gt_connections.csv'):
    d = pd.read_csv(f); conns[f.split('/')[-2]] = d
meta = {r: json.load(open(glob.glob(f'{DATA}/v3b*/{r}/meta.json')[0])) for r in conns}
def eps(d, prop, min_conn, gap):
    out = []
    if prop == 'waypoint':
        x = d[d.waypoint]; t = x.t_way.fillna(x.t)
    else:
        x = d[d.continuity & (d.cause == 'confirmed')]; t = np.where(x.t_psh.notna() & (x.t_psh > x.t), x.t_psh, x.t)
    x = x.assign(tt=t)
    for pair, g in x.groupby('pair'):
        ts = np.sort(g.tt.values); cur = []
        for v in ts:
            if cur and v - cur[-1] > gap:
                if len(cur) >= min_conn: out.append((pair, cur[0], cur[-1]))
                cur = []
            cur.append(v)
        if len(cur) >= min_conn: out.append((pair, cur[0], cur[-1]))
    return out
rows = []
for min_conn in (1, 2, 3, 5):
    for gap in (30, 60, 120):
        for guard in (True, False):
            n = det = 0; viol = {}
            for r, d in conns.items():
                lo = meta[r]['t_start']; hi = lo + meta[r]['duration']
                E = [e for p in ('waypoint', 'continuity') for e in eps(d, p, min_conn, gap) if not (e[2] <= lo or e[1] >= hi)]
                wr = w[w.run == r]
                for pair, s, e_ in E:
                    n += 1
                    det += ((wr.pair == pair) & (wr.t < e_ + 1) & (wr.t + W > s) & (wr.alert == 1)).any()
                viol[r] = E
            # benign windows: overlap no episode; guard band = also not within one window after an episode
            fa = ben = 0
            for r, wr in w[w.run.isin(conns)].groupby('run'):
                for _, x in wr.iterrows():
                    hit = any(p == x.pair and x.t < e_ + (W if guard else 0) + 1 and x.t + W > s for p, s, e_ in viol[r])
                    if not hit:
                        ben += 1; fa += (x.alert == 1)
            rows.append(dict(min_conn=min_conn, merge_gap_s=gap, guard_band=guard, episodes=n, detected=int(det),
                             recall=round(det / n, 3), false_alarms=int(fa), benign_pair_h=round(ben * W / 3600, 1)))
            print(rows[-1], flush=True)
T = pd.DataFrame(rows)
open(out, 'w').write('# F18 episode-definition sensitivity (frozen v3 alerts; 51 scenario runs; B0 has no episodes under any definition and is excluded)\n\n'
                     'Frozen definition: min 3 connections, 60-s merge gap, guard band on.\n\n' + T.to_markdown(index=False))
