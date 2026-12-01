import glob, json, os, sys
import pandas as pd
sys.path.insert(0, '/home/claude/inspectguard')
from pipeline import ground_truth as gt
W = 60
wins = pd.concat([pd.read_csv('/home/claude/res_heldB/windows.csv'), pd.read_csv('/home/claude/res_heldS/windows.csv')])
rows = []
runs = sorted(glob.glob('/home/claude/heldB/*')) + sorted(glob.glob('/home/claude/heldS/S1_*')) + sorted(glob.glob('/home/claude/heldS/S4_*'))
for d in runs:
    r = os.path.basename(d); m = json.load(open(d + '/meta.json'))
    eps = [e for e in json.load(open(d + '/gt_episodes.json'))['episodes'] if e['property'] == 'waypoint']
    if m['scenario'] == 'S6p05' and not eps:
        eps = []
    conns = gt.analyse(d)
    if not eps:   # S6p05: no merged episode on some runs; use the injection interval on app>db
        ev = [x['t'] for x in m['events'] if x['event'] in ('apply', 'revert')]
        eps = [dict(pair='app>db', start=ev[0], end=ev[1])]
    for e in eps:
        cs = [c for c in conns if c['pair'] == e['pair'] and e['start'] <= c['t'] <= e['end']]
        true = sum(c['waypoint'] for c in cs) / max(1, len(cs))
        w = wins[(wins.run == r) & (wins.pair == e['pair']) & (wins.t >= e['start']) & (wins.t + W <= e['end'])]
        if len(w) == 0:
            continue
        rows.append(dict(run=r, scenario=m['scenario'], pair=e['pair'], true_share=true,
                         est_share=1 - w.coverage_adj.median(), n_windows=len(w), alert=int(w.V21way.max())))
df = pd.DataFrame(rows); df.to_csv('/home/claude/fig_calib.csv', index=False); print(df.round(3).to_string())
