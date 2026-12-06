"""F14/F15: continuity threshold sweep (absolute and normalized drop rate) on the frozen v3 window table. Report only:
the frozen thresholds are not re-tuned on these evaluation runs."""
import sys
import numpy as np, pandas as pd
res, out = sys.argv[1], sys.argv[2]
w = pd.read_csv(f'{res}/windows.csv'); e = pd.read_csv(f'{res}/episodes_ledger.csv'); e = e[e.included]
ce = e[e.prop == 'continuity']; W = 60.0
nd = ~(w.kappa_pair.isna() | (w.kappa_pair < 0.5)); okk = nd
D = w.invalid_drops_pair; H = w.halfopen_bypass_frac; S = w.share_shift
rate = D / w.counter_pair.clip(lower=1)
def score(K):
    a = (K | (w.fW == 1)) & nd
    al = w[a]
    det = sum(((al.run == x.run) & (al.pair == x.pair) & (al.t < x.end) & (al.t + W > x.onset)).any() for _, x in e.iterrows())
    cdet = sum(((al.run == x.run) & (al.pair == x.pair) & (al.t < x.end) & (al.t + W > x.onset) & K[al.index]).any() for _, x in ce.iterrows())
    fa = int((a & (w.y == 0)).sum()); faK = int((K & nd & (w.y == 0)).sum())
    return det, cdet, fa, faK
rows = []
for th in (10, 20, 50, 100, 200):
    for name, K in [(f'D>{th}', D > th), (f'D>{th} | (D>20 & (H>.2 | S>.3))  [v3 if 100]', (D > th) | (okk & (D > 20) & ((H > .2) | (S > .3))))]:
        d, c, f, fk = score(K); rows.append(dict(rule=name, detected=f'{d}/{len(e)}', continuity_detected=f'{c}/{len(ce)}', false_alarms=f, continuity_false_alarms=fk))
for r_ in (0.01, 0.05, 0.1, 0.2, 0.5):
    K = (rate > r_) & (D > 5)
    d, c, f, fk = score(K); rows.append(dict(rule=f'D/N_p>{r_} & D>5', detected=f'{d}/{len(e)}', continuity_detected=f'{c}/{len(ce)}', false_alarms=f, continuity_false_alarms=fk))
T = pd.DataFrame(rows); print(T.to_string())
ben = w[(w.y == 0) & nd]
q = ben.invalid_drops_pair.quantile([.5, .99, .999, 1]).round(1).to_dict()
txt = ('# F14/F15 continuity threshold sweep (52 v3 runs, report only; thresholds frozen from development data)\n\n' + T.to_markdown(index=False) +
       f'\n\nPair drops in benign non-degraded windows: quantiles {q}. Benign windows include policy denies, 4x load spikes, idle periods, a database outage and VPN outages.')
open(out, 'w').write(txt)
