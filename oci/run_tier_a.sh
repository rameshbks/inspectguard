#!/usr/bin/env bash
# One complete Tier A run from your laptop:  source oci/env && bash oci/run_tier_a.sh S1 1
# Batch overnight:  for s in 1 2 3; do for sc in S1 S2 S3 S4 S5 B0; do bash oci/run_tier_a.sh $sc $s; done; done
# Needs in oci/env: NVA1_SSH, NVA2_SSH, APP_SSH (ubuntu@<public-ip>) and the OCIDs. STATUS: not yet run live.
set -euo pipefail
SC=$1; SEED=$2; DUR=${3:-1800}
RID_FILE=$(mktemp)
DST='{"db": "10.0.3.10", "db2": "192.168.50.10"}'
python3 oci/inject.py --scenario "$SC" --seed "$SEED" --duration "$DUR" --out runs_oci | tee "$RID_FILE" &
INJ=$!
sleep 15
RID=$(grep -o 'run [^:]*' "$RID_FILE" | head -1 | cut -d' ' -f2)
echo "run id: $RID"
ssh "$NVA1_SSH" "nohup sudo bash ~/nva_collect.sh $RID >/dev/null 2>&1 &"
ssh "$NVA2_SSH" "nohup sudo bash ~/nva_collect.sh $RID >/dev/null 2>&1 &"
ssh "$APP_SSH" "mkdir -p ~/runs/$RID/flags && IG_DST='$DST' nohup python3 ~/traffic.py --seed $SEED --out ~/runs/$RID/client.jsonl --flags ~/runs/$RID/flags --duration $DUR >/dev/null 2>&1 &"
wait $INJ
ssh "$NVA1_SSH" "sudo pkill -f nva_collect.sh; sudo pkill -f 'conntrack -E'" || true
ssh "$NVA2_SSH" "sudo pkill -f nva_collect.sh; sudo pkill -f 'conntrack -E'" || true
scp "$APP_SSH:runs/$RID/client.jsonl" "runs_oci/$RID/" || true
sleep 240   # flow logs and audit events arrive a few minutes late
bash oci/fetch_run.sh "$RID"
