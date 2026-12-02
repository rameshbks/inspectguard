"""Measure the current flow-log delivery delay (read-only).
  python oci\\check_lag.py oci\\env.rameshbks
Searches the last 3 hours of the flow log and reports, per 15-minute slice of record time, how many records are already
searchable and their delivery delay (ingestion time - record end). Normal operation: median about 50 s, p95 about 85 s."""
import os
import sys
import time
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import run_tier_a as r  # noqa: E402

r.load_env(sys.argv[1] if len(sys.argv) > 1 else os.path.join("oci", "env.rameshbks"))
comp, log = os.environ["COMPARTMENT_OCID"], os.environ["FLOWLOG_OCID"]
gid = None
for g in r.oci_json(["logging", "log-group", "list", "--compartment-id", comp]).get("data", []):
    if any(l["id"] == log for l in r.oci_json(["logging", "log", "list", "--log-group-id", g["id"]]).get("data", [])):
        gid = g["id"]
now = time.time()
q = f'search "{comp}/{gid}/{log}"'
print(f"now {time.strftime('%H:%M:%S')} local")
for k in range(12, 0, -1):
    a, b = now - k * 900, now - (k - 1) * 900
    resp = r.oci_json(["logging-search", "search-logs", "--search-query", q, "--time-start", r.iso(a),
                       "--time-end", r.iso(b), "--limit", "1000"])
    res = resp.get("data", {}).get("results", [])
    lags = []
    for x in res:
        lc = x.get("data", {}).get("logContent", {})
        end, ing = lc.get("data", {}).get("endTime"), lc.get("oracle", {}).get("ingestedtime")
        if end and ing:
            end = end / 1000 if end > 1e11 else end
            lags.append(datetime.fromisoformat(ing.replace("Z", "+00:00")).timestamp() - end)
    lags.sort()
    med = f"{lags[len(lags) // 2] / 60:6.1f} min" if lags else "     -"
    p95 = f"{lags[int(len(lags) * .95)] / 60:6.1f} min" if lags else "     -"
    more = "+" if resp.get("opc-next-page") else " "
    print(f"records from {time.strftime('%H:%M', time.localtime(a))}-{time.strftime('%H:%M', time.localtime(b))}: "
          f"{len(res):4d}{more}  delay median {med}  p95 {p95}")
print("Ready for runs when the recent slices have records and the median delay is about 1 minute.")
