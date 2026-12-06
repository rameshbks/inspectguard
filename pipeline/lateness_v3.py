import os
import sys, glob, numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pipeline.causal import flow_records
import os as _os; DATA = _os.environ.get('IG_DATA', 'runs_oci')  # unpacked Zenodo archives
d = []
for r in sorted(glob.glob(f'{DATA}/v3b[0123]/*_1796*[0-9]')):
    for x in flow_records(r):
        if x['ingested']:
            d.append(x['ingested'] - x['end'])
d = np.array(d)
# window end >= record end; a record of window w is used iff ingested <= w1 + 90; worst case record ends at w1
print('records', len(d), 'delay median %.1f p95 %.1f p99 %.1f max %.1f' % tuple(np.percentile(d, [50, 95, 99, 100])),
      'share > 90 s: %.4f' % (d > 90).mean(), 'share > 60 s %.4f' % (d > 60).mean())
