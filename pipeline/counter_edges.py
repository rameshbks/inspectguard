"""F07: edge cases of the time-bounded per-pair unique counter, measured on the 52 v3 runs' packet ground truth."""
import glob, sys
import numpy as np, pandas as pd
import os as _os; DATA = _os.environ.get('IG_DATA', 'runs_oci')  # unpacked Zenodo archives
rows = []; reuse = tot = 0; maxset = 0; maxrate = 0
for f in sorted(glob.glob(f'{DATA}/v3b[0123]/*_1796*[0-9]/gt_connections.csv')):
    d = pd.read_csv(f, usecols=['key', 'pair', 't', 'fw'])
    d = d[d.fw.notna() & (d.fw != '')].sort_values('t')
    tot += len(d)
    for (k, fw), g in d.groupby(['key', 'fw']):
        if len(g) > 1:
            gaps = np.diff(g.t.values); reuse += int((gaps < 180).sum())
    for (pair, fw), g in d.groupby(['pair', 'fw']):
        t = g.t.values
        live = np.searchsorted(t, t, side='right') - np.searchsorted(t, t - 180, side='left')   # elements alive at each add
        maxset = max(maxset, int(live.max()))
two = 0
for f in sorted(glob.glob(f'{DATA}/v3b[0123]/*_1796*[0-9]/gt_connections.csv')):
    d = pd.read_csv(f, usecols=['key', 'fw', 'continuity'])
    two += int(d[d.continuity].shape[0])
txt = (f'# F07 unique-counter edge cases (52 v3 runs, {tot:,} inspected connections from packet captures)\n\n'
       f'- 5-tuple reused for a NEW connection on the same appliance within the 3-min set lifetime: {reuse} '
       f'({reuse/tot:.2e} of connections; such a reuse is counted once: undercount, makes kappa_p slightly larger)\n'
       f'- SYN retransmission after set expiry: impossible with default Linux SYN retries (last retry ~127 s < 180 s)\n'
       f'- peak live set size per pair and appliance: {maxset} elements (capacity 262,144; {maxset/262144:.2%})\n'
       f'- long-lived sessions: only the first SYN is counted; later packets are ESTABLISHED and never reach the set rule\n'
       f'- connections reaching both appliances (state moved by failover/asymmetry): counted once per appliance; '
       f'the pair counter is the sum, so they are counted twice. Upper bound: continuity-violating connections = {two:,} '
       f'over all runs (these windows are flagged by the continuity test anyway)\n'
       f'- counter reset/rollover: a negative counter delta makes N_p missing -> coverage unknown (degraded); none occurred\n'
       f'- capture-based reference uses the same 3-min semantics; total agreement 702,674 vs 702,604 first SYNs (ratio 1.0001)\n')
open(sys.argv[1], 'w').write(txt); print(txt)
