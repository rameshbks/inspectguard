# Ledger (v3, emulated unique counter)

Runs: 71 ({'S1': 10, 'S2': 10, 'S3': 10, 'S4': 10, 'S5': 10, 'N1': 3, 'N2': 3, 'N4': 3, 'S6p05': 3, 'S6p25': 3, 'S6p50': 3, 'S6p10': 2, 'B0': 1})
Episodes: 197 total, 177 included, 20 excluded ({'outside observation interval': 20})

## Episode detection (generic and property-specific)

| scenario   | property   |   runs |   episodes | detected   | CI95         | property_specific   |   degraded_only |   latency_median |   latency_max |
|:-----------|:-----------|-------:|-----------:|:-----------|:-------------|:--------------------|----------------:|-----------------:|--------------:|
| N1         | continuity |      3 |         12 | 12/12      | [0.74, 1.00] | 12/12               |               0 |              120 |           130 |
| S1         | continuity |     10 |         10 | 10/10      | [0.69, 1.00] | 9/10                |               0 |              123 |           152 |
| S1         | waypoint   |     10 |         10 | 10/10      | [0.69, 1.00] | 10/10               |               0 |              123 |           152 |
| S2         | continuity |     10 |         20 | 20/20      | [0.83, 1.00] | 20/20               |               0 |              132 |           159 |
| S3         | continuity |     10 |         40 | 40/40      | [0.91, 1.00] | 40/40               |               0 |              137 |           156 |
| S4         | continuity |     10 |         23 | 23/23      | [0.85, 1.00] | 23/23               |               0 |              131 |           150 |
| S4         | waypoint   |     10 |         20 | 20/20      | [0.83, 1.00] | 20/20               |               0 |              132 |           150 |
| S5         | continuity |     10 |         11 | 11/11      | [0.72, 1.00] | 11/11               |               0 |              109 |           145 |
| S5         | waypoint   |     10 |         10 | 10/10      | [0.69, 1.00] | 10/10               |               0 |              111 |           145 |
| S6p05      | continuity |      2 |          2 | 0/2        | [0.00, 0.84] | 0/2                 |               0 |              nan |           nan |
| S6p05      | waypoint   |      3 |          3 | 0/3        | [0.00, 0.71] | 0/3                 |               0 |              nan |           nan |
| S6p10      | continuity |      2 |          2 | 1/2        | [0.01, 0.99] | 0/2                 |               0 |              140 |           140 |
| S6p10      | waypoint   |      2 |          2 | 2/2        | [0.16, 1.00] | 2/2                 |               0 |              165 |           190 |
| S6p25      | continuity |      3 |          3 | 2/3        | [0.09, 0.99] | 0/3                 |               0 |              120 |           121 |
| S6p25      | waypoint   |      3 |          3 | 3/3        | [0.29, 1.00] | 3/3                 |               0 |              121 |           166 |
| S6p50      | continuity |      3 |          3 | 3/3        | [0.29, 1.00] | 3/3                 |               0 |              115 |           135 |
| S6p50      | waypoint   |      3 |          3 | 3/3        | [0.29, 1.00] | 3/3                 |               0 |              115 |           135 |
| all        | all        |     64 |        177 | 170/177    | [0.92, 0.98] | 166/177             |               0 |              123 |           190 |

## Attribution: which test fired, by true property

| prop       |   both |   continuity only |   none |   waypoint only |
|:-----------|-------:|------------------:|-------:|----------------:|
| continuity |     45 |                73 |      4 |               4 |
| waypoint   |     46 |                 0 |      3 |               2 |

## Run-level: runs in which every included episode was detected (exact CI over runs)

| scenario   |   runs |   runs_all_detected | CI95         |
|:-----------|-------:|--------------------:|:-------------|
| N1         |      3 |                   3 | [0.29, 1.00] |
| S1         |     10 |                  10 | [0.69, 1.00] |
| S2         |     10 |                  10 | [0.69, 1.00] |
| S3         |     10 |                  10 | [0.69, 1.00] |
| S4         |     10 |                  10 | [0.69, 1.00] |
| S5         |     10 |                  10 | [0.69, 1.00] |
| S6p05      |      3 |                   0 | [0.00, 0.71] |
| S6p10      |      2 |                   1 | [0.01, 0.99] |
| S6p25      |      3 |                   2 | [0.09, 0.99] |
| S6p50      |      3 |                   3 | [0.29, 1.00] |

## Exposure (pair-hours; two pairs share one elapsed hour)

|   total |   violation_or_guard |   benign_eligible |   benign_non_degraded |   benign_degraded |   no_traffic |   elapsed_hours |
|--------:|---------------------:|------------------:|----------------------:|------------------:|-------------:|----------------:|
|   115.6 |                 13.4 |             102.3 |                 102.3 |                 0 |          0.2 |            57.8 |

Actionable false alarms (non-degraded benign windows): 0 in 102.3 pair-hours = 0.000/h, 95% upper 0.036/h (Poisson; assumes independent windows).
Degraded notifications in benign windows: 0 in 0.0 pair-hours.

## Alert ledger

| alert matched         |   windows |
|:----------------------|----------:|
| episode               |       616 |
| boundary (guard band) |        12 |

Alert windows matching more than one episode: 57

Window confusion with guard band (alerts in degraded windows count as no alert): TP 513 FP 0 FN 24 TN 6136; precision 1.000, recall 0.955; degraded windows 0

Window confusion without guard band (alerts in degraded windows count as no alert): TP 616 FP 12 FN 43 TN 6267; precision 0.981, recall 0.935; degraded windows 0
