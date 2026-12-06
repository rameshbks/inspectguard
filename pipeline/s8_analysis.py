"""PROTOCOL_S8 analysis: isolation check, session survival, detection by v3 / v3.1 / v3.2, C8 false alarms."""
import glob, json, os, subprocess, sys
import numpy as np, pandas as pd
import os as _os; DATA = _os.environ.get('IG_DATA', 'runs_oci')  # unpacked Zenodo archives
PAT = sys.argv[3] if len(sys.argv) > 3 else '/*_s5*[0-9]'          # S8b: '/*_s6*[0-9]'
PREFIX = sys.argv[4] if len(sys.argv) > 4 else 'res_s8_'
runs = sorted(glob.glob(sys.argv[1] + PAT)); out = sys.argv[2]
env = dict(os.environ, INSPECTGUARD_INTENT='policy/intent_oci.json')
rows = []
for r in runs:
    subprocess.run(['python3', '-m', 'pipeline.ground_truth', r], env=env, capture_output=True)
    m = json.load(open(r + '/meta.json')); ev = {e['event']: e['t'] for e in m['events'] if e['event'] in ('apply', 'revert')}
    c = pd.read_csv(r + '/gt_connections.csv')
    cl = [json.loads(l) for l in open(r + '/client.jsonl') if l.strip()]
    a, b = ev.get('apply', np.nan), ev.get('revert', np.nan)
    inwin = (c.t >= a) & (c.t <= b)
    breaks = sum(1 for x in cl if x['op'] == 'persist_break' and a <= x['t'] <= b)
    newops = sum(1 for x in cl if x['op'] not in ('persist_open', 'persist_break') and a + 5 <= x['t'] <= b)
    acct = {n: os.path.getsize(f'{r}/acct_{n}.log') if os.path.exists(f'{r}/acct_{n}.log') else 0 for n in ('nva1', 'nva2')}
    rows.append(dict(run=os.path.basename(r), scen=m['scenario'], hold_s=round(b - a), w_new_in=int((c.w_new | c.w_reply)[inwin].sum()),
                     w_est_in=int(c.w_est[inwin].sum()), persist_breaks_in=breaks, new_ops_in=newops,
                     isolates=(m['scenario'] == 'S8') and int((c.w_new | c.w_reply)[inwin].sum()) == 0 and breaks == 0,
                     cont_conns=int(c.continuity.sum()), acct_bytes=sum(acct.values())))
R = pd.DataFrame(rows); print(R.to_string(index=False))
res = {}
for rule in ('v3', 'v31', 'v32'):
    d = f'{PREFIX}{rule}'
    subprocess.run(['python3', '-m', 'pipeline.ledger', '--rule', rule, '--runs', sys.argv[1] + PAT, '--out', d], env=env, capture_output=True)
    e = pd.read_csv(f'{d}/episodes_ledger.csv'); e = e[e.included]; w = pd.read_csv(f'{d}/windows.csv')
    e['scen'] = e.run.str.split('_').str[0]
    s8 = e[e.scen == 'S8']
    res[rule] = dict(S8_eps=len(s8), S8_W=int((s8.prop == 'waypoint').sum()), S8_W_det=int(s8[s8.prop == 'waypoint'].detected.sum()),
                     S8_C=int((s8.prop == 'continuity').sum()), S8_C_det=int(s8[s8.prop == 'continuity'].detected.sum()),
                     FA=int(((w.y == 0) & (w.alert == 1)).sum()), benign_h=round((w.y == 0).sum() / 60, 1),
                     C8_FA=int(((w.y == 0) & (w.alert == 1) & w.run.str.startswith('C8')).sum()),
                     lat_med=round(s8[s8.detected].latency.median(), 0) if s8.detected.any() else None)
    if rule == 'v32':
        res[rule]['E_alarms_benign'] = int(((w.y == 0) & w.reason.fillna('').str.contains('established_uninspected')).sum())
        res[rule]['E_alarms_S8_violation'] = int(((w.y == 1) & w.reason.fillna('').str.contains('established_uninspected')).sum())
T = pd.DataFrame(res).T; print(T.to_string())
open(out, 'w').write('# PROTOCOL_S8 results\n\n## Per run (isolation check, Sec. 3)\n\n' + R.to_markdown(index=False) + '\n\n## Detection and false alarms by rule\n\n' + T.to_markdown())
