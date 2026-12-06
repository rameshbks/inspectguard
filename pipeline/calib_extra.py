"""F06/F07: unmatched-population sweep and worst-case coverage / power heatmaps for the Monte Carlo study."""
import itertools, sys
import numpy as np, pandas as pd
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from pipeline.calib_mc import simulate, statistics, THR
out = sys.argv[1]; trials = 1000; rng = np.random.default_rng(20261206)
rows = []
for e, loss, k, b in itertools.product([0, .05, .1, .2, .5], ['random', 'burst', 'sel_match', 'sel_other'], [.7, .9, 1.0], [0, .05, .1, .2]):
    n = 180
    T, E, N, LT, L = simulate(n, 1 - b, k, loss, e, trials, rng)
    st, Ct, deg = statistics(np.full(trials, n), LT, L, N, rng)
    for s in ('v3', 'v3cp'):
        U = st[s]
        rows.append(dict(unmatched=e, loss=loss, kappa=k, bypass=b, stat=s, bias=round(float(np.nanmean(Ct - (1 - b))), 4),
                         alert=round(float(((U < THR) & ~deg).mean()), 3), abstain=round(float(deg.mean()), 3)))
P = pd.DataFrame(rows); P.to_csv(f'{out}/f06_unmatched_sweep.csv', index=False)
v = P[P.stat == 'v3']
piv = v[(v.bypass == .2) & (v.kappa == .9)].pivot(index='unmatched', columns='loss', values='alert')
fa = v[(v.bypass == 0)].groupby(['unmatched', 'loss']).alert.max().unstack()
g = pd.read_csv(f'{out}/calib_grid.csv')
worst = {s: g.loc[g[f'{s}_cover'].idxmin(), ['n', 'bypass', 'kappa', 'loss', f'{s}_cover']].to_dict() for s in ('v3', 'v3cp', 'wilson', 'boot')}
txt = ['# F06 unmatched-population sweep (n = 180, 1,000 trials per cell, seed 20261206) and F07 worst-case coverage', '',
       '## Alert probability for 20% bypass at completeness 0.9, by unmatched share and loss pattern (statistic v3)', '', piv.to_markdown(), '',
       '## Largest false-alert probability without bypass, by unmatched share and loss pattern (max over completeness)', '', fa.to_markdown(), '',
       '## Worst single cell of the 864-cell grid (empirical P(U >= true coverage), 1,000 windows; MC s.e. <= 0.016)', '']
for s, w in worst.items():
    txt.append(f'- {s}: {w}')
txt += ['', 'Zero observed alerts in a cell of 1,000 windows bounds the alert probability by 0.3% (95% one-sided), not zero.']
open(f'{out}/F06_F07.md', 'w').write('\n'.join(txt)); print('\n'.join(txt))
fig, axs = plt.subplots(1, 2, figsize=(7, 2.6))
for ax, (sel, idx, title) in zip(axs, [((g.loss == 'random') & (g.kappa == 1.0), 'n', 'complete logs: power by sessions per window'),
                                        ((g.loss == 'random') & (g.n == 180), 'kappa', 'n = 180: power by log completeness')]):
    h = g[sel].pivot(index=idx, columns='bypass', values='v3_alert')
    im = ax.imshow(h.values, cmap='Greys', vmin=0, vmax=1, aspect='auto', origin='lower')
    ax.set_xticks(range(len(h.columns))); ax.set_xticklabels([f'{c:g}' for c in h.columns]); ax.set_yticks(range(len(h.index))); ax.set_yticklabels([f'{i:g}' for i in h.index])
    for i in range(h.shape[0]):
        for j in range(h.shape[1]):
            ax.text(j, i, f'{h.values[i, j]:.2f}', ha='center', va='center', fontsize=6.5, color='white' if h.values[i, j] > .5 else 'black')
    ax.set_xlabel('true bypassed share'); ax.set_ylabel(idx); ax.set_title(title, fontsize=8)
fig.tight_layout(); fig.savefig(f'{out}/power_heatmap.pdf')
