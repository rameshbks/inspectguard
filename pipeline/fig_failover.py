import json, re, sys
from datetime import datetime
import numpy as np, pandas as pd
import matplotlib; matplotlib.use('pgf'); import matplotlib.pyplot as plt
import os as _os; DATA = _os.environ.get('IG_DATA', 'runs_oci')  # unpacked Zenodo archives
d = f'{DATA}/live/N1_s41_1796557331'; out = sys.argv[1]
m = json.load(open(d + '/meta.json')); te = [e['t'] for e in m['events'] if e['event'] == 'apply'][0]
ups = [datetime.fromisoformat(mm.group(1)).timestamp() for line in open(d + '/routes_oci.log')
       for mm in [re.match(r'\[(.*?)\] UpdateRouteTable', line)] if mm]
ups = [u for u in ups if te - 90 <= u <= te + 60]; t0 = ups[0]
RX = re.compile(r'^(\d+\.\d+) (nva\d) kernel: IG-INV')
D = pd.DataFrame([(float(RX.match(l).group(1)) - t0, RX.match(l).group(2)) for n in ('nva1', 'nva2')
                  for l in open(f'{d}/inv_{n}.log', errors='replace') if RX.match(l)], columns=['t', 'nva'])
S = {n: pd.DataFrame([json.loads(l) for l in open(f'{d}/state_{n}.jsonl') if l.strip()]) for n in ('nva1', 'nva2')}
for n in S: S[n]['x'] = S[n].t - t0
plt.rcParams.update({'font.size': 8, 'font.family': 'serif', 'pgf.texsystem': 'pdflatex', 'pgf.rcfonts': False,
                     'pgf.preamble': r'\usepackage[T1]{fontenc}\usepackage{mathptmx}', 'axes.spines.top': False, 'axes.spines.right': False})
fig, (a1, a2) = plt.subplots(2, 1, figsize=(3.45, 2.6), sharex=True, gridspec_kw=dict(height_ratios=[1, 1.25]))
bins = np.arange(-20, 62, 2)
for n, c, lab in (('nva1', '#1f1f1f', 'old active (nva1)'), ('nva2', '#8a8a8a', 'new active (nva2)')):
    h, _ = np.histogram(D[D.nva == n].t, bins); a1.step(bins[:-1], h / 2, where='post', color=c, lw=1.1, label=lab)
a1.set_ylabel('invalid-state\ndrops / s'); a1.legend(frameon=False, fontsize=7, loc='center right')
w = (S['nva1'].x > -20) & (S['nva1'].x < 60); w2 = (S['nva2'].x > -20) & (S['nva2'].x < 60)
a2.plot(S['nva1'].x[w], S['nva1'].ct_app_db[w], color='#1f1f1f', lw=1.1, label='nva1 kernel table')
a2.plot(S['nva1'].x[w], S['nva1'].cd_ext[w], color='#1f1f1f', lw=1.0, ls='--', label='nva1 external cache')
a2.plot(S['nva2'].x[w2], S['nva2'].ct_app_db[w2], color='#8a8a8a', lw=1.1, label='nva2 kernel table')
a2.set_ylabel('entries'); a2.set_xlabel('seconds from first route-table update')
def lab(x, y, t, c):
    a2.text(x, y, t, fontsize=7, color=c, ha='left', va='center')
lab(-19, 565, 'nva1 kernel table', '#1f1f1f'); lab(-10, 250, 'nva2 commit', '#8a8a8a')
lab(30, 760, 'nva2 kernel table', '#8a8a8a'); lab(36, 140, 'nva1 external cache', '#1f1f1f')
a2.set_ylim(-20, 820)
for a in (a1, a2):
    for u in ups: a.axvline(u - t0, color='#bbbbbb', lw=0.7, ls=':')
    a.grid(lw=0.3, color='#e5e5e5'); a.set_xlim(-20, 60)
a1.set_ylim(-1.5, 40)
for x, t in ((0.6, 'app'), (11.9, 'db'), (23.5, 'VPN')):
    a1.text(x, 37, t, fontsize=7, color='#555', va='top')
fig.tight_layout(h_pad=0.3); fig.savefig(out, bbox_inches='tight', pad_inches=0.02)
print('drops nva1', int((D.nva == 'nva1').sum()), 'nva2', int((D.nva == 'nva2').sum()), 'in', round(D.t.min(), 1), round(D.t.max(), 1))
