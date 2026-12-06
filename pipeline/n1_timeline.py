"""F16: N1 failover timeline from existing evidence: route-table updates (OCI audit of our API calls), kernel
invalid-state drop log lines per appliance (IG-INV) with TCP flags, relative to each switch."""
import glob, json, re, sys
from datetime import datetime
import numpy as np, pandas as pd
import os as _os; DATA = _os.environ.get('IG_DATA', 'runs_oci')  # unpacked Zenodo archives
RX = re.compile(r'^(\d+\.\d+) (nva\d) kernel: IG-INV .*?SRC=(\S+) DST=(\S+).*?SPT=(\d+) DPT=(\d+).*?RES=0x00 ([A-Z ]+?) URGP')
L = ['# F16 N1 (synchronized failover) timeline: route updates vs invalid-state drops', '']
tab = []
for r in sorted(glob.glob(f'{DATA}/v3b[123]/N1_*[0-9]')):
    m = json.load(open(r + '/meta.json')); t0 = m['t_start']
    ups = []
    for line in open(r + '/routes_oci.log'):
        mm = re.match(r'\[(.*?)\] UpdateRouteTable resource=\.\.(\w+)', line)
        if mm: ups.append((datetime.fromisoformat(mm.group(1)).timestamp(), mm.group(2)))
    ev = [e['t'] for e in m['events'] if e['event'] in ('apply', 'revert')]
    drops = []
    for n in ('nva1', 'nva2'):
        for line in open(f'{r}/inv_{n}.log', errors='replace'):
            mm = RX.match(line)
            if mm: drops.append((float(mm.group(1)), n, mm.group(7).strip()))
    D = pd.DataFrame(drops, columns=['t', 'nva', 'tcpflags'])
    for name, te in zip(('failover', 'failback'), ev):
        u = [t for t, _ in ups if te - 90 <= t <= te + 120]
        d = D[(D.t >= te - 90) & (D.t <= te + 240)]
        if len(u) == 0: continue
        tab.append(dict(run=r.split('/')[-1][:13], switch=name, route_updates=len(u),
                        update_span_s=round(u[-1] - u[0], 1), drops=len(d),
                        drops_on=dict(d.nva.value_counts()), synack_share=round((d.tcpflags == 'ACK SYN').mean(), 3) if len(d) else None,
                        first_drop_after_first_update_s=round(d.t.min() - u[0], 1) if len(d) else None,
                        last_drop_after_last_update_s=round(d.t.max() - u[-1], 1) if len(d) else None,
                        drop_span_s=round(d.t.max() - d.t.min(), 1) if len(d) else None))
T = pd.DataFrame(tab); print(T.to_string())
L += [T.to_markdown(index=False), '',
      'Reading: each switch updates three route tables (app, db, VPN ingress) one at a time through the OCI API, ~12 s apart. '
      'While they disagree, a connection\'s SYN and its SYN-ACK traverse different appliances. Drops are counted from the kernel '
      'invalid-state log of each appliance (flags as logged).',
      'Not available in this data: conntrackd replication timing and per-appliance state-table snapshots (collected in the targeted live session).']
open(sys.argv[1], 'w').write('\n'.join(L))
