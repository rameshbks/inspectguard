"""Diagnose OCI Logging Search (read-only).
  python oci\\check_logsearch.py oci\\env.rameshbks
Prints the log groups and logs, then counts search results for the last 2 h at three scopes:
compartment, flow-log group, and the flow log itself."""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import run_tier_a as r  # noqa: E402

r.load_env(sys.argv[1] if len(sys.argv) > 1 else os.path.join("oci", "env.rameshbks"))
comp, want = os.environ["COMPARTMENT_OCID"], os.environ["FLOWLOG_OCID"]
print("FLOWLOG_OCID ends with", want[-12:])
gid = None
for g in r.oci_json(["logging", "log-group", "list", "--compartment-id", comp]).get("data", []):
    logs = r.oci_json(["logging", "log", "list", "--log-group-id", g["id"]]).get("data", [])
    for l in logs:
        mark = "  <-- FLOWLOG_OCID" if l["id"] == want else ""
        print(f"group {g['display-name']} | log {l['display-name']} | {l.get('lifecycle-state')} | "
              f"enabled={l.get('is-enabled')} | ..{l['id'][-12:]}{mark}")
        if l["id"] == want:
            gid = g["id"]

t1, t0 = time.time() - 60, time.time() - 7200
for name, q in (("compartment", f'search "{comp}"'),
                ("log group", f'search "{comp}/{gid}"' if gid else None),
                ("flow log", f'search "{comp}/{gid}/{want}"' if gid else None)):
    if not q:
        print(name, ": skipped (flow log not found in any group)")
        continue
    try:
        resp = r.oci_json(["logging-search", "search-logs", "--search-query", q, "--time-start", r.iso(t0),
                           "--time-end", r.iso(t1), "--limit", "1000"])
        d = resp.get("data", {})
        res = d.get("results", [])
        last = max((x.get("data", {}).get("datetime", 0) for x in res), default=None)
        print(f"{name:12s}: {len(res)} results (page), summary={d.get('summary')}, "
              f"next page={'yes' if resp.get('opc-next-page') else 'no'}, latest datetime={last}")
    except Exception as e:
        print(f"{name:12s}: search FAILED: {str(e)[:200]}")
