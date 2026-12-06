# F14 clean-environment reproduction (2026-12-06)

Fresh `git clone` of the public repository state (commit 6501a52 + reproduce.sh fix), new Python 3.13 virtualenv with
`pip install -r requirements.txt` only, and the six sanitized Zenodo archives (SHA256SUMS.txt). Command:

    ./reproduce.sh <folder with the Zenodo zips>

| step | result |
|---|---|
| unit tests | 96 passed, 6 skipped (data-dependent tests skip without runs) |
| v3 ledger, batch 1 (18 runs with episodes) | 61 episodes, 53 detected: verdicts identical to results_v3; 183 alert windows identical (3 false alarms) |
| v3 ledger, batch 2 (22 runs) | 66 episodes, 58 detected: identical; 209 alert windows identical |
| v3 ledger, batch 3 + B0 | 15 episodes, 13 detected: identical; 46 alert windows identical; B0 no alert |
| total | 124/132 detected, 3 false alarms, as published |
| S8 (frozen and D1 scoring, all rules and variants) | detection, run-level and false-alarm tables identical to results_v3/s8_extent.md |

Episode onsets and latencies agree within 18.5 ms (the on-premises clock mapping is a numerical fit); every verdict,
detection and alert is identical. Sanitized and original data give identical detector output.
