# Draft-5 review F10: drop-only disruption tests on the primary 52-run campaign (frozen ledger windows)

Variants applied to the frozen-rule windows (only where the drop counter is present). The D>20 threshold was set from
the development campaign (max benign pair drops 8). Primary data are reported separately from S8 (exploratory) and S8b
(confirmation); the stress replay is in f10_continuity_variants.md.

| configuration     | C_detected   |   C_property_correct | W_property_correct   |   false_alarms |   benign_pair_hours |   FA_in_B0_N_runs |
|:------------------|:-------------|---------------------:|:---------------------|---------------:|--------------------:|------------------:|
| v3 (K frozen)     | 80/85        |                   75 | 40/47                |              3 |                63.8 |                 0 |
| v3 + D>20         | 81/85        |                   81 | 40/47                |              3 |                63.8 |                 0 |
| v3 + rate>0.05    | 83/85        |                   83 | 40/47                |              4 |                63.8 |                 0 |
| D>20 instead of K | 81/85        |                   81 | 40/47                |              3 |                63.8 |                 0 |
