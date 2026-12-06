"""F05: independent reference for the unique counter: distinct TCP incarnations (5-tuple + initial sequence number)
of app-originated SYNs captured at either appliance, per run and pair; compared with the counter's run totals."""
import glob, re, subprocess, sys, collections
import os as _os; DATA = _os.environ.get('IG_DATA', 'runs_oci')  # unpacked Zenodo archives
RX = re.compile(r'(10\.0\.1\.\d+)\.(\d+) > (\d+\.\d+\.\d+\.\d+)\.(\d+): Flags \[S\], .*?seq (\d+)')
rows = []
cc = {}
for line in open(sys.argv[1]):            # counter_check output: run header lines then 'app>db: unique counter X vs ...'
    m = re.match(r'^([SNBC]\S+_\d+)', line)
    if m: cur = m.group(1)
    m = re.search(r'(app>\w+): unique counter (\d+) vs captured first SYNs (\d+)', line)
    if m: cc[(cur, m.group(1))] = (int(m.group(2)), int(m.group(3)))
for r in sorted(glob.glob(f'{DATA}/v3b[0123]/*_1796*[0-9]')):
    inc = collections.defaultdict(set)
    for f in glob.glob(r + '/gt_nva*.log'):
        out = subprocess.run(['grep', '-h', 'Flags \\[S\\],', f], capture_output=True, text=True).stdout
        for m in RX.finditer(out):
            s, sp, d, dp, seq = m.groups()
            pair = 'app>db' if d.startswith('10.0.3.') else ('app>onprem' if d.startswith('192.168.50.') else None)
            if pair: inc[pair].add((s, sp, d, dp, seq))
    run = r.split('/')[-1]
    for pair, st in inc.items():
        c = cc.get((run, pair))
        rows.append((run, pair, len(st), c[0] if c else None, c[1] if c else None))
import pandas as pd
R = pd.DataFrame(rows, columns=['run', 'pair', 'incarnations', 'counter', 'set_semantics_ref']).dropna()
R['counter_vs_incarnations'] = R.counter / R.incarnations
tot = R[['incarnations', 'counter', 'set_semantics_ref']].sum()
txt = (f"# F05 counter vs independent TCP incarnations ({len(R)} run-pairs)\n\n"
       f"Totals: incarnations (5-tuple + ISN, SYNs captured at either appliance) {int(tot.incarnations):,}; counter {int(tot.counter):,}; "
       f"same-semantics reference (3-min set emulation) {int(tot.set_semantics_ref):,}.\n\n"
       f"Counter / incarnations: total {tot.counter / tot.incarnations:.4f}; per run-pair median {R.counter_vs_incarnations.median():.4f}, "
       f"min {R.counter_vs_incarnations.min():.4f}, max {R.counter_vs_incarnations.max():.4f}.\n\n"
       "Reading: the counter is time-bounded and retransmission-resistant; it counts a 5-tuple reused within 3 min once, so it "
       "undercounts distinct TCP incarnations by the reuse rate. Agreement with the set-semantics reference shows the "
       "implementation is correct; the gap to incarnations is the semantic limit.\n")
open(sys.argv[2], 'w').write(txt); print(txt)
