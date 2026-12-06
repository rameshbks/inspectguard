import sys, os, json, glob
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from concurrent.futures import ProcessPoolExecutor
from pipeline import causal
from pipeline.stress2 import make_drop
from pipeline.evaluate import guard_band
import os as _os; DATA = _os.environ.get('IG_DATA', 'runs_oci')  # unpacked Zenodo archives
W = 60.0
def one(run):
    t0 = json.load(open(os.path.join(run, 'meta.json')))['t_start']
    out = {}
    for p in (0.05, 0.2):
        df, meta = causal.build(run, drop_fn=make_drop('fw_loss', p, 1, t0))
        df['y'] = guard_band(df, os.path.dirname(run), W, loader=causal.load_meta_v2)
        w, c, a, anyal, state, ub, Ct, k = causal.rule_v3(df)
        nd = (state != 'degraded')
        C = (df.matched / df.n_new.clip(lower=1)).values
        plain = (df.n_new.values > 0) & (causal.wilson_upper(C, df.n_new.values, causal.Z_ONE_SIDED) < 0.95)
        nocorr = (plain | (c == 1)) & nd
        ben = (df.y.values == 0) & nd
        out[p] = (int((a[ben] == 1).sum()), int(nocorr[ben].sum()), ben.sum() * W / 3600)
    return out
if __name__ == '__main__':
    runs = sorted(glob.glob(f'{DATA}/stressV3/*'))
    with ProcessPoolExecutor(2) as ex:
        R = list(ex.map(one, runs))
    for p in (0.05, 0.2):
        a = sum(r[p][0] for r in R); b = sum(r[p][1] for r in R); h = sum(r[p][2] for r in R)
        print(f'fw_loss {p}: v3 FA {a} ({a/h:.2f}/h), without completeness correction FA {b} ({b/h:.2f}/h), {h:.1f} pair-h')
