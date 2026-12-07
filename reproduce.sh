#!/usr/bin/env bash
# One-command reproduction of the paper's detector results from the Zenodo archives.
#   ./reproduce.sh <folder with the inspectguard_*.zip files from https://doi.org/10.5281/zenodo.24903122>
# Unpacks each batch into runs_oci/, re-scores it with rule v3 (and v3.1 / v3.2 for S8), and compares the episode
# and window ledgers with the published ones in results_v3/. Needs ~8 GB disk for all batches (one at a time: ~2.5 GB).
set -euo pipefail
exec > >(tee reproduce.log) 2>&1                  # full log for the reproducer to send back
ZIPS=${1:?usage: ./reproduce.sh <zenodo folder>}
env -u INSPECTGUARD_INTENT python3 -m pytest -q tests      # unit tests use the lab intent; data tests skip here
export INSPECTGUARD_INTENT=policy/intent_oci.json
mkdir -p runs_oci repro
for b in v3b1 v3b2 "v3b3 v3b0"; do                 # B0 (no episodes) is scored together with batch 3
  for x in $b; do unzip -q -o "$ZIPS/inspectguard_$x.zip" -d runs_oci; done
  b=${b// /_}
  python3 -m pipeline.ledger --rule v3 --runs "runs_oci/v3b[0-3]/*_1796*[0-9]" --out "repro/v3_$b"
  python3 -m pipeline.repro_compare "repro/v3_$b" results_v3/episodes_ledger.csv
  [ "${KEEP:-0}" = 1 ] || rm -rf runs_oci/v3b[0-3]
done
for c in "s8 5" "s8b 6"; do                       # exploratory S8 (seeds 5x) and confirmation S8b (seeds 6x)
  set -- $c; name=$1; s=$2
  unzip -q -o "$ZIPS/inspectguard_$name.zip" -d runs_oci
  python3 -m pipeline.s8_analysis "runs_oci/$name" "repro/$name.md" "/*_s$s*[0-9]" "repro/${name}_" > /dev/null
  python3 -m pipeline.s8_extent "runs_oci/$name/*_s$s*[0-9]" "repro/${name}_" "repro/${name}_extent.md" > /dev/null
  if diff -q <(sed -n '/## Detection by rule/,/## False alarms/p' "repro/${name}_extent.md") \
             <(sed -n '/## Detection by rule/,/## False alarms/p' "results_v3/${name}_extent.md") > /dev/null; then
    echo "$name: detection and run-level tables identical: True"
  else
    echo "$name: detection and run-level tables identical: False"; exit 1
  fi
  [ "${KEEP:-0}" = 1 ] || rm -rf "runs_oci/$name"
done
echo "REPRODUCTION COMPLETE: every comparison above must say True"
