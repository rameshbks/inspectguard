# Ablation, rule v3, v3 campaign (52 runs)

| variant                                | detected   |   recall |   false_alarms |   fa_per_pair_h |
|:---------------------------------------|:-----------|---------:|---------------:|----------------:|
| IG v3 (full)                           | 124/132    |    0.939 |              3 |           0.047 |
| waypoint test only                     | 76/132     |    0.576 |              3 |           0.047 |
| continuity test only                   | 115/132    |    0.871 |              0 |           0     |
| continuity: pair drops D>100 only      | 124/132    |    0.939 |              3 |           0.047 |
| continuity: appliance-wide drops       | 124/132    |    0.939 |             37 |           0.58  |
| waypoint: Wilson, no completeness term | 124/132    |    0.939 |              3 |           0.047 |
| waypoint: point estimate C<0.95        | 128/132    |    0.97  |             38 |           0.596 |