"""F21: appliance overhead per traffic phase, instrumentation on vs off (live session OVH_*)."""
import glob, json, os, sys
import numpy as np, pandas as pd
d = sys.argv[1]; out = sys.argv[2]
meta = json.load(open(f'{d}/meta.json'))
rows = []
for n in ('nva1', 'nva2'):
    S = [json.loads(l) for l in open(f'{d}/state_{n}.jsonl') if l.strip()]
    S = pd.DataFrame(S)
    cpu = np.array(S.cpu.tolist(), float)            # user nice system idle iowait irq softirq (jiffies, all CPUs)
    tot = cpu.sum(1); idle = cpu[:, 3] + cpu[:, 4]
    for ph in meta['phases']:
        a, b = ph['t_start'] + 20, ph['t_end'] - 10   # skip ramp-up
        m = (S.t >= a) & (S.t <= b); i = np.where(m)[0]
        if len(i) < 5: continue
        i0, i1 = i[0], i[-1]
        dt = tot[i1] - tot[i0]
        busy = 1 - (idle[i1] - idle[i0]) / dt
        sirq = (cpu[i1, 6] - cpu[i0, 6]) / dt
        col = (S.collector_ticks.iloc[i1] - S.collector_ticks.iloc[i0]) / 100.0 / (S.t.iloc[i1] - S.t.iloc[i0])   # cores
        rows.append(dict(nva=n, mode=ph['mode'], k=ph['k'], cpu_busy_pct=round(100 * busy, 2), softirq_pct=round(100 * sirq, 2),
                         collector_core_pct=round(100 * col, 2), mem_avail_mb=round(S.mem_avail_kb[m].median() / 1024),
                         conntrack_max=int(S.ct[m].max()), set_db_max=int(S.set_db[m].max()), set_onprem_max=int(S.set_onprem[m].max())))
R = pd.DataFrame(rows)
# offered load: client requests per second per phase
rate = {}
for ph in meta['phases']:
    fs = glob.glob(f"{d}/client_{ph['mode']}{ph['k']}_*.jsonl")
    nreq = sum(1 for f in fs for _ in open(f))
    rate[(ph['mode'], ph['k'])] = round(nreq / (ph['t_end'] - ph['t_start']), 1)
R['client_ops_per_s'] = [rate[(m, k)] for m, k in zip(R['mode'], R.k)]
print(R.to_string(index=False))
open(out, 'w').write('# F21 appliance overhead (live session ' + os.path.basename(d) + ', 2 vCPU / 1 GB E2.1.Micro appliances)\n\n'
    'Phases of 300 s at k parallel copies of the standard workload; "on" = per-pair unique-counter set rules + collectors (conntrack -E, sidecar, counter sampler); '
    '"off" = set rules removed and collectors stopped. A per-second state sampler ran in every phase (same cost on and off). cpu_busy_pct is over both vCPUs.\n\n' + R.to_markdown(index=False))
