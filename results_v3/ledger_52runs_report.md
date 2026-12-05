# Ledger (v3)

Runs: 52 ({'S1': 5, 'S2': 5, 'S3': 5, 'S4': 5, 'S5': 5, 'S7': 4, 'N1': 3, 'N3': 3, 'S6p05': 3, 'S6p10': 3, 'S6p25': 3, 'S6p50': 3, 'N2': 2, 'N4': 2, 'B0': 1})
Episodes: 142 total, 132 included, 10 excluded ({'outside observation interval': 10})

## Episode detection (generic and property-specific)

| scenario   | property   |   runs |   episodes | detected   | CI95         | property_specific   |   degraded_only |   latency_median |   latency_max |
|:-----------|:-----------|-------:|-----------:|:-----------|:-------------|:--------------------|----------------:|-----------------:|--------------:|
| N1         | continuity |      3 |         13 | 12/13      | [0.64, 1.00] | 12/13               |               0 |              111 |           145 |
| S1         | continuity |      5 |          5 | 5/5        | [0.48, 1.00] | 5/5                 |               0 |              108 |           146 |
| S1         | waypoint   |      5 |          5 | 5/5        | [0.48, 1.00] | 5/5                 |               0 |              108 |           146 |
| S2         | continuity |      5 |         10 | 10/10      | [0.69, 1.00] | 10/10               |               0 |              143 |           165 |
| S3         | continuity |      5 |         20 | 20/20      | [0.83, 1.00] | 20/20               |               0 |              129 |           154 |
| S4         | continuity |      5 |         10 | 10/10      | [0.69, 1.00] | 10/10               |               0 |              122 |           148 |
| S4         | waypoint   |      5 |         10 | 10/10      | [0.69, 1.00] | 10/10               |               0 |              122 |           148 |
| S5         | continuity |      5 |          7 | 7/7        | [0.59, 1.00] | 7/7                 |               0 |              125 |           147 |
| S5         | waypoint   |      5 |          5 | 5/5        | [0.48, 1.00] | 5/5                 |               0 |              125 |           142 |
| S6p05      | continuity |      2 |          2 | 0/2        | [0.00, 0.84] | 0/2                 |               0 |              nan |           nan |
| S6p05      | waypoint   |      3 |          3 | 0/3        | [0.00, 0.71] | 0/3                 |               0 |              nan |           nan |
| S6p10      | continuity |      3 |          3 | 1/3        | [0.01, 0.91] | 1/3                 |               0 |              127 |           127 |
| S6p10      | waypoint   |      3 |          3 | 3/3        | [0.29, 1.00] | 3/3                 |               0 |              186 |           247 |
| S6p25      | continuity |      3 |          3 | 3/3        | [0.29, 1.00] | 1/3                 |               0 |              119 |           136 |
| S6p25      | waypoint   |      3 |          3 | 3/3        | [0.29, 1.00] | 3/3                 |               0 |              119 |           136 |
| S6p50      | continuity |      3 |          3 | 3/3        | [0.29, 1.00] | 3/3                 |               0 |              122 |           135 |
| S6p50      | waypoint   |      3 |          3 | 3/3        | [0.29, 1.00] | 3/3                 |               0 |              122 |           135 |
| S7         | continuity |      4 |          9 | 9/9        | [0.66, 1.00] | 6/9                 |               0 |              129 |           154 |
| S7         | waypoint   |      4 |         15 | 15/15      | [0.78, 1.00] | 11/15               |               0 |              124 |           154 |
| all        | all        |     44 |        132 | 124/132    | [0.88, 0.97] | 115/132             |               0 |              125 |           247 |

## Attribution: which test fired, by true property

| prop       |   both |   continuity only |   none |   waypoint only |
|:-----------|-------:|------------------:|-------:|----------------:|
| continuity |     31 |                44 |      5 |               5 |
| waypoint   |     36 |                 4 |      3 |               4 |

## Run-level: runs in which every included episode was detected (exact CI over runs)

| scenario   |   runs |   runs_all_detected | CI95         |
|:-----------|-------:|--------------------:|:-------------|
| N1         |      3 |                   2 | [0.09, 0.99] |
| S1         |      5 |                   5 | [0.48, 1.00] |
| S2         |      5 |                   5 | [0.48, 1.00] |
| S3         |      5 |                   5 | [0.48, 1.00] |
| S4         |      5 |                   5 | [0.48, 1.00] |
| S5         |      5 |                   5 | [0.48, 1.00] |
| S6p05      |      3 |                   0 | [0.00, 0.71] |
| S6p10      |      3 |                   1 | [0.01, 0.91] |
| S6p25      |      3 |                   3 | [0.29, 1.00] |
| S6p50      |      3 |                   3 | [0.29, 1.00] |
| S7         |      4 |                   4 | [0.40, 1.00] |

## Exposure (pair-hours; two pairs share one elapsed hour)

|   total |   violation_or_guard |   benign_eligible |   benign_non_degraded |   benign_degraded |   no_traffic |   elapsed_hours |
|--------:|---------------------:|------------------:|----------------------:|------------------:|-------------:|----------------:|
|    73.3 |                  9.5 |              63.8 |                  63.8 |                 0 |          1.1 |            36.6 |

Actionable false alarms (non-degraded benign windows): 3 in 63.8 pair-hours = 0.047/h, 95% upper 0.137/h (Poisson; assumes independent windows).
Degraded notifications in benign windows: 0 in 0.0 pair-hours.

## Alert ledger

| alert matched         |   windows |
|:----------------------|----------:|
| episode               |       423 |
| boundary (guard band) |        12 |
| false alarm           |         3 |

Alert windows matching more than one episode: 46

Window confusion with guard band (alerts in degraded windows count as no alert): TP 359 FP 3 FN 36 TN 3823; precision 0.992, recall 0.909; degraded windows 0

Window confusion without guard band (alerts in degraded windows count as no alert): TP 423 FP 15 FN 50 TN 3908; precision 0.966, recall 0.894; degraded windows 0
