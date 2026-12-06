import os
"""Ablation of rule v3 on the fresh v3 campaign, from the ledger's per-window table (no re-collection)."""
import sys, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pipeline.causal import wilson_upper, Z_ONE_SIDED
import os as _os; DATA = _os.environ.get('IG_DATA', 'runs_oci')  # unpacked Zenodo archives
res = sys.argv[1]
w = pd.read_csv(f'{res}/windows.csv'); e = pd.read_csv(f'{res}/episodes_ledger.csv'); e = e[e.included]
D = w.invalid_drops_pair; k = w.kappa_pair; okk = (k >= 0.5).fillna(False)
nd = ~((k.isna()) | (k < 0.5).fillna(True))
n = w.n_new.clip(lower=1); C = w.matched / n
plain = (w.n_new > 0) & (pd.Series(wilson_upper(C.values, w.n_new.values, Z_ONE_SIDED)) < 0.95)
point = (w.n_new > 0) & (C < 0.95)
V = {
 'IG v3 (full)':                         (w.fW == 1) | (w.fC == 1),
 'waypoint test only':                    w.fW == 1,
 'continuity test only':                  w.fC == 1,
 'continuity: pair drops D>100 only':     (w.fW == 1) | (D > 100),
 'continuity: appliance-wide drops':      (w.fW == 1) | (w.invalid_drops > 100) | (okk & (w.halfopen_bypass_frac > 0.2) & (w.invalid_drops > 20)) | (okk & (w.share_shift > 0.3) & (w.invalid_drops > 20)),
 'waypoint: Wilson, no completeness term': plain | (w.fC == 1),
 'waypoint: point estimate C<0.95':       point | (w.fC == 1),
}
rows = []
for name, a in V.items():
    a = a.fillna(False) & nd
    al = w[a]
    det = 0; dprop = 0
    for _, x in e.iterrows():
        m = al[(al.run == x.run) & (al.pair == x.pair) & (al.t < x.end) & (al.t + 60 > x.onset)]
        det += len(m) > 0
    fa = int((a & (w.y == 0)).sum()); h = ((w.y == 0) & nd).sum() / 60
    rows.append(dict(variant=name, detected=f'{det}/{len(e)}', recall=round(det / len(e), 3),
                     false_alarms=fa, fa_per_pair_h=round(fa / h, 3)))
T = pd.DataFrame(rows); print(T.to_markdown(index=False))
open(f'{res}/ablation_v3.md', 'w').write('# Ablation, rule v3, v3 campaign (52 runs)\n\n' + T.to_markdown(index=False))
