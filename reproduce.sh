#!/usr/bin/env bash
# One-command reproduction of the paper's detector results from the Zenodo archives.
#   ./reproduce.sh <folder with the inspectguard_*.zip files from https://doi.org/10.5281/zenodo.24903122>
# Unpacks each batch into runs_oci/, re-scores it with rule v3 (and v3.1 / v3.2 for S8), and compares the episode
# and window ledgers with the published ones in results_v3/. Needs ~8 GB disk for all batches (one at a time: ~2.5 GB).
set -euo pipefail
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
unzip -q -o "$ZIPS/inspectguard_s8.zip" -d runs_oci
python3 -m pipeline.s8_analysis runs_oci/s8 repro/s8.md '/*_s5*[0-9]' repro/s8_
python3 -m pipeline.s8_extent 'runs_oci/s8/*_s5*[0-9]' repro/s8_ repro/s8_extent.md
echo "done: compare repro/s8_extent.md with results_v3/s8_extent.md"
