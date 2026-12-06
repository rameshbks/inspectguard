"""F08/F19: run-level detection with exact and cluster-bootstrap intervals; deadline recall over ALL episodes."""
import sys
import numpy as np, pandas as pd
from scipy.stats import beta
res = sys.argv[1]; out = sys.argv[2]
e = pd.read_csv(f'{res}/episodes_ledger.csv'); e = e[e.included].copy()
e['scen'] = e.run.str.split('_').str[0]
def cp(k, n):
    lo = 0.0 if k == 0 else beta.ppf(0.025, k, n - k + 1); hi = 1.0 if k == n else beta.ppf(0.975, k + 1, n - k)
    return f'{float(lo):.3f}-{float(hi):.3f}'
L = ['# F08 run-level detection and cluster bootstrap; F19 deadline recall', '']
runs = e.groupby(['run', 'scen']).agg(eps=('detected', 'size'), det=('detected', 'sum')).reset_index()
runs['full'] = runs.eps == runs.det
rows = []
for name, sel in [('S1-S5', runs.scen.isin(['S1', 'S2', 'S3', 'S4', 'S5'])), ('all runs with >= 1 episode', runs.scen != 'B0')]:
    r = runs[sel]; k, n = int(r.full.sum()), len(r)
    rows.append(dict(set=name, runs=n, fully_detected=k, exact95=cp(k, n)))
L += ['## Runs with every episode detected (exact Clopper-Pearson, runs independent)', '', pd.DataFrame(rows).to_markdown(index=False), '']
rng = np.random.default_rng(20261206); B = 10000
byrun = {r: g for r, g in e.groupby('run')}
strata = e.groupby('scen').run.unique().to_dict()
stats = []
for _ in range(B):
    pick = [rr for s, rs in strata.items() for rr in rng.choice(rs, len(rs), replace=True)]
    g = pd.concat([byrun[p] for p in pick])
    stats.append((g.detected.mean(), g.detected_property.mean() if 'detected_property' in g else np.nan))
stats = np.array(stats)
det = e.detected.mean()
L += [f'## Episode recall with run-cluster bootstrap (stratified by scenario, B = {B}, seed 20261206)', '',
      f'- generic recall {det:.3f}: episode-level exact 95% CI {cp(int(e.detected.sum()), len(e))}; run-cluster bootstrap 95% CI ({np.quantile(stats[:,0], .025):.3f}, {np.quantile(stats[:,0], .975):.3f})']
if 'detected_property' in e:
    L += [f'- property-specific recall {e.detected_property.mean():.3f}: bootstrap 95% CI ({np.nanquantile(stats[:,1], .025):.3f}, {np.nanquantile(stats[:,1], .975):.3f})']
L += ['']
lat = e.latency.where(e.detected)
rows = []
for d in (60, 90, 120, 150, 180, 240, 300):
    rows.append(dict(deadline_s=d, detected_by_deadline=int((lat <= d).sum()), of_all=len(e), share_all=round((lat <= d).mean(), 3),
                     share_S1_S5=round((lat[e.scen.isin(['S1','S2','S3','S4','S5'])] <= d).mean(), 3)))
q = lat.dropna()
L += ['## Deadline recall over ALL included episodes (missed episodes never count)', '', pd.DataFrame(rows).to_markdown(index=False), '',
      f'Latency of detected episodes (n = {len(q)}): median {q.median():.0f} s, p90 {q.quantile(.9):.0f} s, p95 {q.quantile(.95):.0f} s, max {q.max():.0f} s. '
      f'Latency = decision time (window end + 90 s) minus first violating packet; decisions are computed in causal replay of recorded telemetry, not emitted by a live service.']
open(out, 'w').write('\n'.join(L)); print('\n'.join(L))
