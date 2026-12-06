"""F05: availability of firewall events at the collector. arrival_<nva>.txt holds, per conntrack event, the collector's
receive time and the kernel timestamp. An event with kernel time <= decision time T but arrival > T would have been
used before it was available. Counter samples are timestamped by the sampler on the appliance (time of availability
there); shipping from appliance to the analysis host was not measured in this testbed."""
import glob, sys
import numpy as np
import os as _os; DATA = _os.environ.get('IG_DATA', 'runs_oci')  # unpacked Zenodo archives
d = []; late90 = 0; tot = 0
for f in sorted(glob.glob(f'{DATA}/v3b[0123]/*_1796*[0-9]/arrival_nva*.txt')):
    a = np.loadtxt(f, ndmin=2)
    if a.size == 0: continue
    delay = a[:, 0] - a[:, 1]; d.append(delay); tot += len(delay)
    # worst case: event at the very end of a window, decision 90 s later
    late90 += int((delay > 90).sum())
d = np.concatenate(d)
q = np.percentile(d, [50, 99, 99.9, 99.99, 100])
txt = (f'# F05 firewall-event availability (all 52 v3 runs, {tot:,} conntrack events, both appliances)\n\n'
       f'collector arrival - kernel timestamp: median {q[0]*1000:.2f} ms, p99 {q[1]*1000:.1f} ms, p99.9 {q[2]*1000:.1f} ms, '
       f'p99.99 {q[3]*1000:.1f} ms, max {q[4]:.2f} s; negative values (clock read order) min {d.min()*1000:.2f} ms.\n\n'
       f'Events that reached the collector more than 90 s after their kernel time (could have been used before arrival): {late90}.\n'
       'Counter samples: taken on the appliance every ~1 s and stamped at sampling; a window uses the last sample <= window end, i.e. 90 s before the decision.\n'
       'Not measured: shipping delay from the appliances to an analysis host (the testbed copied files after each run).\n')
open(sys.argv[1], 'w').write(txt); print(txt)
