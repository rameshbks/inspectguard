import glob, json, os, sys
import numpy as np, pandas as pd
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pipeline import ground_truth as gt
import os as _os; DATA = _os.environ.get('IG_DATA', 'runs_oci')  # unpacked Zenodo archives
W = 60; out = 'paper_v4'; os.makedirs(out, exist_ok=True)
wins = pd.read_csv('res_v3_52/windows.csv')
rows = []
runs = sorted(glob.glob(f'{DATA}/v3b[123]/S6*[0-9]')) + sorted(glob.glob(f'{DATA}/v3b[123]/S1_*[0-9]')) + sorted(glob.glob(f'{DATA}/v3b[123]/S4_*[0-9]'))
for d in runs:
    r = os.path.basename(d); m = json.load(open(d + '/meta.json'))
    conns = gt.analyse(d)
    ev = [x['t'] for x in m['events'] if x['event'] in ('apply', 'revert')]
    a, b = ev[0], ev[1]
    for pair in (['app>db'] if m['scenario'].startswith('S6') else ['app>db', 'app>onprem']):
        cs = [c for c in conns if c['pair'] == pair and a + 30 <= c['t'] <= b - 30]
        if len(cs) < 30: continue
        true = sum(c['waypoint'] for c in cs) / len(cs)
        w = wins[(wins.run == r) & (wins.pair == pair) & (wins.t >= a + 30) & (wins.t + W <= b - 30) & (wins.n_new > 0)]
        if len(w) == 0: continue
        est = 1 - (w.matched.sum() / w.kappa_pair.clip(lower=1e-9).mul(w.n_new).sum())
        rows.append(dict(run=r, scenario=m['scenario'], pair=pair, true_share=true, est_share=max(0, est), n_windows=len(w)))
df = pd.DataFrame(rows); df.to_csv(f'{out}/fig_calib.csv', index=False)
df = df[df.true_share > 0.001]
print(df.round(3).to_string()); print('MAE', round((df.est_share - df.true_share).abs().mean(), 4), 'max', round((df.est_share - df.true_share).abs().max(), 4), 'n', len(df))
plt.rcParams.update({'font.size': 8, 'font.family': 'serif', 'axes.spines.top': False, 'axes.spines.right': False})
fig, ax = plt.subplots(figsize=(3.4, 2.2))
ax.plot([0, 1], [0, 1], ls='--', lw=0.8, color='#888888')
for sc, mk in (('S6', 'o'), ('S1', 's'), ('S4', '^')):
    s = df[df.scenario.str.startswith(sc)]
    ax.scatter(s.true_share, s.est_share, s=16, marker=mk, facecolors='none', edgecolors='black', linewidths=0.8, label={'S6': 'S6 (partial)', 'S1': 'S1', 'S4': 'S4'}[sc])
ax.set_xscale('log'); ax.set_yscale('log'); ax.set_xlim(0.03, 1.2); ax.set_ylim(0.03, 1.2)
ax.set_xlabel('bypassed share measured from packets'); ax.set_ylabel('estimated share $1-\\tilde C$')
ax.grid(lw=0.3, color='#dddddd'); ax.legend(frameon=False, loc='upper left', fontsize=7)
fig.tight_layout(); fig.savefig(f'{out}/fig_calibration.pdf')
e = pd.read_csv('results_v3/episodes_ledger.csv'); e = e[e.included & e.detected]
lat = np.sort(e.latency.values)
fig, ax = plt.subplots(figsize=(3.4, 1.9))
ax.step(lat, np.arange(1, len(lat) + 1) / len(lat), where='post', color='black', lw=1.2)
ax.axvline(150, ls='--', lw=0.8, color='#888888'); ax.text(152, 0.08, 'window + $\\lambda$ = 150 s', fontsize=7, color='#555555')
ax.set_xlabel('latency: first violating packet to decision (s)'); ax.set_ylabel('share of detected\nepisodes')
ax.set_xlim(0, 260); ax.set_ylim(0, 1.02); ax.grid(lw=0.3, color='#dddddd')
fig.tight_layout(); fig.savefig(f'{out}/fig_latency.pdf')
print('latency n', len(lat), 'share <=150', round((lat <= 150).mean(), 3), 'median', np.median(lat), 'max', lat.max())
