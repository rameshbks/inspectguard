#!/usr/bin/env bash
# After a Tier A run: pull firewall logs from both NVAs, the app-subnet flow log, and route-change audit events,
# then convert them into the Tier B file layout.     bash oci/fetch_run.sh <run_id>   (after `source oci/env`)
# STATUS: written against OCI CLI docs; not yet run against a live tenancy.
set -euo pipefail
RID=$1; OUT=runs_oci/$RID
T0=$(python3 -c "import json;m=json.load(open('$OUT/meta.json'));import datetime as d;print(d.datetime.utcfromtimestamp(m['t_start']-120).isoformat()+'Z')")
T1=$(python3 -c "import json;m=json.load(open('$OUT/meta.json'));import datetime as d;print(d.datetime.utcfromtimestamp(m['t_end']+180).isoformat()+'Z')")

# 1. firewall session logs + counters (collector must be stopped first)
scp "$NVA1_SSH:runs/$RID/fw_*.log" "$OUT/fw_nva1.log"; scp "$NVA2_SSH:runs/$RID/fw_*.log" "$OUT/fw_nva2.log"
scp "$NVA1_SSH:runs/$RID/counters_*.jsonl" "$OUT/c1.jsonl"; scp "$NVA2_SSH:runs/$RID/counters_*.jsonl" "$OUT/c2.jsonl"
python3 - "$OUT" <<'EOF'
import json, sys, bisect
o = sys.argv[1]
a = [json.loads(l) for l in open(f"{o}/c1.jsonl")]; b = [json.loads(l) for l in open(f"{o}/c2.jsonl")]
bt = [x["t"] for x in b]
with open(f"{o}/counters.jsonl", "w") as f:
    for x in a:
        y = b[max(0, bisect.bisect_left(bt, x["t"]) - 1)] if b else {}
        f.write(json.dumps({"t": x["t"], "nva1": next(v for k, v in x.items() if k != "t"),
                            "nva2": next((v for k, v in y.items() if k != "t"), {})}) + "\n")
EOF

# 2. VCN flow log for the app subnet (60 s records) -> conntrack-style flow events
oci logging-search search-logs --search-query "search \"$COMPARTMENT_OCID/$(oci logging log get --log-id $FLOWLOG_OCID --query 'data.\"log-group-id\"' --raw-output 2>/dev/null || echo x)/$FLOWLOG_OCID\"" \
  --time-start "$T0" --time-end "$T1" --limit 1000 --all > "$OUT/flowlogs.json" || \
oci logging-search search-logs --search-query "search \"$COMPARTMENT_OCID\" | where type='com.oraclecloud.vcn.flowlogs.DataEvent'" \
  --time-start "$T0" --time-end "$T1" --all > "$OUT/flowlogs.json"
python3 -m pipeline.oci_flowlogs "$OUT/flowlogs.json" --spoke-cidr "$APP_CIDR" > "$OUT/flow_spoke.log"

# 3. control-plane change events (OCI Audit: route table updates) in `ip -ts monitor` style
oci audit event list --compartment-id "$COMPARTMENT_OCID" --start-time "$T0" --end-time "$T1" --all > "$OUT/audit.json"
python3 - "$OUT" <<'EOF'
import json, sys
o = sys.argv[1]
ev = json.load(open(f"{o}/audit.json")).get("data", [])
with open(f"{o}/routes_oci.log", "w") as f:
    for e in ev:
        name = e.get("data", {}).get("event-name") or e.get("event-type", "")
        if "RouteTable" in name:
            f.write(f"[{e['event-time'].replace('Z', '').replace('+00:00', '')}] {name}\n")
EOF
echo "fetched $OUT; evaluate with: INSPECTGUARD_INTENT=policy/intent_oci.json python3 -m pipeline.evaluate --runs 'runs_oci/*' --window 60 --out results_oci"
