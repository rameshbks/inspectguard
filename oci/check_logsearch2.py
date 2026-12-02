"""Query the flow log for a fixed UTC window and print what comes back (read-only).
  python oci\\check_logsearch2.py oci\\env.rameshbks 2026-12-02T20:40:00Z 2026-12-02T20:50:00Z"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import run_tier_a as r  # noqa: E402

r.load_env(sys.argv[1])
t0, t1 = sys.argv[2], sys.argv[3]
comp, log = os.environ["COMPARTMENT_OCID"], os.environ["FLOWLOG_OCID"]
gid = None
for g in r.oci_json(["logging", "log-group", "list", "--compartment-id", comp]).get("data", []):
    if any(l["id"] == log for l in r.oci_json(["logging", "log", "list", "--log-group-id", g["id"]]).get("data", [])):
        gid = g["id"]
print("log group found:", bool(gid))
for q in (f'search "{comp}/{gid}/{log}"',
          f'search "{comp}/{gid}/{log}" | sort by datetime desc',
          f'search "{comp}/{gid}"',
          f'search "{comp}" | where type = \'vcn.flowlogs.DataEvent\''):
    try:
        resp = r.oci_json(["logging-search", "search-logs", "--search-query", q, "--time-start", t0, "--time-end", t1,
                           "--limit", "5"])
        res = resp.get("data", {}).get("results", [])
        print(f"\nQUERY {q[:110]}\n  results on first page: {len(res)}")
        if res:
            print("  first record:", json.dumps(res[0])[:1500])
    except Exception as e:
        print(f"\nQUERY {q[:110]}\n  FAILED: {str(e)[:300]}")
