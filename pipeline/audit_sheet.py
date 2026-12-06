"""Co-author audit sheet: 10 randomly drawn included episodes (seed 20261206) with the evidence needed to check each
by hand: example connections, where their SYN / SYN-ACK were captured, the kernel drop log line, and the alert."""
import glob, json, sys
import numpy as np, pandas as pd
import os as _os; DATA = _os.environ.get('IG_DATA', 'runs_oci')  # unpacked Zenodo archives
res, out = sys.argv[1], sys.argv[2]
e = pd.read_csv(f'{res}/episodes_ledger.csv'); e = e[e.included].sample(10, random_state=20261206)
w = pd.read_csv(f'{res}/windows.csv')
L = ['# Audit sheet: 10 random episodes (seed 20261206)', '',
     'For each episode: open the run folder, find the listed 5-tuples in gt_*.log (tcpdump text) and inv_nva*.log, and check the stated facts. Tick or note disagreement.', '']
for i, (_, x) in enumerate(e.iterrows(), 1):
    d = glob.glob(f'{DATA}/v3b*/{x.run}')[0]
    c = pd.read_csv(f'{d}/gt_connections.csv')
    col = 'waypoint' if x.prop == 'waypoint' else 'continuity'
    tt = c.t_way.fillna(c.t) if col == 'waypoint' else c.t
    cc = c[(c.pair == x.pair) & c[col] & (tt >= x.onset - 1) & (tt <= x.end + 1)].head(3)
    al = w[(w.run == x.run) & (w.pair == x.pair) & (w.t < x.end) & (w.t + 60 > x.onset) & (w.alert == 1)]
    L += [f'## {i}. {x.run}  {x.pair}  {x.prop}', '',
          f'- episode: onset {x.onset:.3f}, end {x.end:.3f} ({x.dur:.1f} s); detected: {bool(x.detected)}; latency {x.latency if x.detected else "-"} s',
          f'- alert windows (start time, W, C): {[(round(t), int(a), int(b)) for t, a, b in zip(al.t, al.fW, al.fC)] or "none"}']
    for _, k in cc.iterrows():
        src, sp, dst, dp = k.key.split('|')[:4]
        if col == 'waypoint':
            what = ('SYN reached the endpoint and no NVA captured it' if k.w_new else '') + ('; SYN-ACK reached app and no NVA captured it' if k.w_reply else '') + ('; data segments unseen at NVAs' if k.w_est else '')
        else:
            owner = k.fw if isinstance(k.fw, str) and k.fw else None
            first = f'appliance {owner} received the SYN' if owner else 'no appliance received the SYN (it went around both)'
            what = f'{k.cont_kind}: {first}; another appliance received a later packet (SYN-ACK or data) and dropped it; kernel IG-INV line for this 5-tuple (SPT/DPT {sp}/{dp} or reversed) expected within 2 s'
        L.append(f'  - `{src}:{sp} -> {dst}:{dp}` at {k.t:.3f}: {what.strip("; ")}  [ ]')
    L.append('')
open(out, 'w').write('\n'.join(L)); print('\n'.join(L[:30]))
