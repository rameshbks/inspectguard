# S8 scoring with episode extent (D1; primary scoring of PROTOCOL_S8b)

PROTOCOL_S8 deviation D1 (declared after the runs): episode extent for long-lived sessions.

The frozen ground truth (Sec. 3) dates each W-EST connection at its FIRST unseen data segment, so a bypass that
keeps 6 established sessions uninspected for 5 minutes becomes a ~2-s episode, and every later window of the hold
is labelled benign. Here a connection's violation lasts from its first to its last unseen data segment (same
per-segment test as the frozen code: delivered at an endpoint, no appliance received it within +-1 s), and
episodes are the frozen ones (>= 3 connections per pair, gaps <= 60 s) built over these extents. Continuity at the
revert is taken from kernel invalid-state drops (IG-INV) of established connections, >= 3 per pair.
Windows are relabelled with the frozen guard band; detection uses the frozen matching (an alert window on the same
pair overlapping the episode). Detector outputs are read from the ledgers of pipeline.s8_analysis.

Rules v31+D>20 and v31+rate>0.05 are the secondary disruption variants (pre-registered in PROTOCOL_S8b; exploratory for the first S8 campaign).


## Episodes (extent definition)

| run               | phase   |   onset_rel_apply |   dur_s | pair       | prop       |   n |
|:------------------|:--------|------------------:|--------:|:-----------|:-----------|----:|
| S8_s61_1796611935 | revert  |             553.9 |   108.3 | app>db     | continuity |   6 |
| S8_s61_1796611935 | other   |             764.7 |     4.1 | app>db     | continuity |   6 |
| S8_s61_1796611935 | other   |             887.6 |     4.1 | app>db     | continuity |   6 |
| S8_s61_1796611935 | other   |            1010.4 |     4.1 | app>db     | continuity |   6 |
| S8_s61_1796611935 | other   |            1133.4 |     4.1 | app>db     | continuity |   6 |
| S8_s61_1796611935 | other   |            1256.2 |     4.1 | app>db     | continuity |   5 |
| S8_s61_1796611935 | hold    |               2.7 |   551   | app>db     | waypoint   |   6 |
| S8_s61_1796611935 | apply   |               2.8 |     3.9 | app>onprem | continuity |   4 |
| S8_s61_1796611935 | revert  |             554.4 |   115.3 | app>onprem | continuity |   4 |
| S8_s61_1796611935 | other   |             784.4 |     0   | app>onprem | continuity |   4 |
| S8_s61_1796611935 | other   |             907.3 |     0   | app>onprem | continuity |   4 |
| S8_s61_1796611935 | other   |            1030.2 |     0   | app>onprem | continuity |   4 |
| S8_s61_1796611935 | other   |            1153.1 |     0   | app>onprem | continuity |   4 |
| S8_s61_1796611935 | other   |            1275.9 |     0   | app>onprem | continuity |   4 |
| S8_s61_1796611935 | hold    |               6.2 |   548.4 | app>onprem | waypoint   |   4 |
| S8_s62_1796616960 | apply   |               2.3 |     1.1 | app>db     | continuity |   6 |
| S8_s62_1796616960 | revert  |             392.9 |   108.2 | app>db     | continuity |   6 |
| S8_s62_1796616960 | other   |             607.5 |     0   | app>db     | continuity |   5 |
| S8_s62_1796616960 | other   |             730.4 |     0   | app>db     | continuity |   5 |
| S8_s62_1796616960 | other   |             853.3 |     0   | app>db     | continuity |   5 |
| S8_s62_1796616960 | hold    |               3.6 |   389.7 | app>db     | waypoint   |   6 |
| S8_s62_1796616960 | apply   |               2.2 |     3.2 | app>onprem | continuity |   4 |
| S8_s62_1796616960 | revert  |             393.1 |   119.5 | app>onprem | continuity |   4 |
| S8_s62_1796616960 | other   |             623.1 |     4.1 | app>onprem | continuity |   4 |
| S8_s62_1796616960 | other   |             746   |     4.1 | app>onprem | continuity |   4 |
| S8_s62_1796616960 | other   |             868.9 |     4.1 | app>onprem | continuity |   4 |
| S8_s62_1796616960 | hold    |               5.7 |   388.6 | app>onprem | waypoint   |   4 |
| S8_s63_1796622001 | apply   |               2   |     1.2 | app>db     | continuity |   6 |
| S8_s63_1796622001 | revert  |             282.2 |   106.9 | app>db     | continuity |   6 |
| S8_s63_1796622001 | other   |             495.6 |     0   | app>db     | continuity |   5 |
| S8_s63_1796622001 | other   |             618.5 |     0   | app>db     | continuity |   5 |
| S8_s63_1796622001 | other   |             741.4 |     0   | app>db     | continuity |   5 |
| S8_s63_1796622001 | other   |             864.3 |     0   | app>db     | continuity |   5 |
| S8_s63_1796622001 | other   |             987.2 |     0   | app>db     | continuity |   5 |
| S8_s63_1796622001 | other   |            1110   |     0   | app>db     | continuity |   5 |
| S8_s63_1796622001 | hold    |               3.4 |   279   | app>db     | waypoint   |   6 |
| S8_s63_1796622001 | apply   |               2.1 |     3.9 | app>onprem | continuity |   4 |
| S8_s63_1796622001 | revert  |             282.2 |   118.4 | app>onprem | continuity |   4 |
| S8_s63_1796622001 | other   |             515.4 |     0   | app>onprem | continuity |   4 |
| S8_s63_1796622001 | other   |             638.2 |     0   | app>onprem | continuity |   4 |
| S8_s63_1796622001 | other   |             761.1 |     0   | app>onprem | continuity |   4 |
| S8_s63_1796622001 | other   |             884   |     0   | app>onprem | continuity |   4 |
| S8_s63_1796622001 | other   |            1006.9 |     0   | app>onprem | continuity |   4 |
| S8_s63_1796622001 | other   |            1129.8 |     0   | app>onprem | continuity |   3 |
| S8_s63_1796622001 | hold    |               5   |   277.9 | app>onprem | waypoint   |   4 |
| S8_s64_1796624528 | revert  |             446.9 |   105.8 | app>db     | continuity |   6 |
| S8_s64_1796624528 | other   |             659.1 |     0   | app>db     | continuity |   5 |
| S8_s64_1796624528 | other   |             782   |     0   | app>db     | continuity |   5 |
| S8_s64_1796624528 | other   |             904.9 |     0   | app>db     | continuity |   5 |
| S8_s64_1796624528 | other   |            1027.8 |     0   | app>db     | continuity |   5 |
| S8_s64_1796624528 | other   |            1150.7 |     0   | app>db     | continuity |   5 |
| S8_s64_1796624528 | other   |            1273.5 |     0   | app>db     | continuity |   5 |
| S8_s64_1796624528 | hold    |               2.5 |   444.4 | app>db     | waypoint   |   6 |
| S8_s64_1796624528 | apply   |               2.7 |     2.4 | app>onprem | continuity |   3 |
| S8_s64_1796624528 | revert  |             447.2 |   117   | app>onprem | continuity |   4 |
| S8_s64_1796624528 | other   |             678.9 |     0   | app>onprem | continuity |   4 |
| S8_s64_1796624528 | other   |             801.8 |     0   | app>onprem | continuity |   4 |
| S8_s64_1796624528 | other   |             924.6 |     0   | app>onprem | continuity |   4 |
| S8_s64_1796624528 | other   |            1047.5 |     0   | app>onprem | continuity |   4 |
| S8_s64_1796624528 | other   |            1170.4 |     0   | app>onprem | continuity |   4 |
| S8_s64_1796624528 | hold    |               3.4 |   444.4 | app>onprem | waypoint   |   4 |
| S8_s65_1796627026 | revert  |             541.9 |   106.7 | app>db     | continuity |   6 |
| S8_s65_1796627026 | other   |             755.1 |     0   | app>db     | continuity |   5 |
| S8_s65_1796627026 | other   |             878   |     0   | app>db     | continuity |   5 |
| S8_s65_1796627026 | other   |            1000.9 |     0   | app>db     | continuity |   5 |
| S8_s65_1796627026 | other   |            1123.7 |     0   | app>db     | continuity |   5 |
| S8_s65_1796627026 | hold    |               2.5 |   538.8 | app>db     | waypoint   |   6 |
| S8_s65_1796627026 | apply   |               2.6 |     4   | app>onprem | continuity |   4 |
| S8_s65_1796627026 | revert  |             542.4 |   142.4 | app>onprem | continuity |   4 |
| S8_s65_1796627026 | other   |             795.3 |     4.1 | app>onprem | continuity |   4 |
| S8_s65_1796627026 | other   |             918.2 |     4.1 | app>onprem | continuity |   4 |
| S8_s65_1796627026 | other   |            1041.1 |     4.1 | app>onprem | continuity |   4 |
| S8_s65_1796627026 | hold    |               6.3 |   536.7 | app>onprem | waypoint   |   4 |

## Detection by rule (episode level, exact 95% CI on property-correct)

| rule          | prop       | phase   |   episodes |   detected |   property_correct |   latency_median_s |   latency_max_s |   runs | episode_CI95_property_correct   |
|:--------------|:-----------|:--------|-----------:|-----------:|-------------------:|-------------------:|----------------:|-------:|:--------------------------------|
| v3            | continuity | apply   |          7 |          0 |                  0 |              nan   |             nan |      5 | 0.000-0.410                     |
| v3            | continuity | other   |         46 |          0 |                  0 |              nan   |             nan |      5 | 0.000-0.077                     |
| v3            | continuity | revert  |         10 |          2 |                  2 |              137   |             143 |      5 | 0.025-0.556                     |
| v3            | waypoint   | hold    |         10 |          2 |                  0 |              634.5 |             682 |      5 | 0.000-0.308                     |
| v31           | continuity | apply   |          7 |          0 |                  0 |              nan   |             nan |      5 | 0.000-0.410                     |
| v31           | continuity | other   |         46 |          0 |                  0 |              nan   |             nan |      5 | 0.000-0.077                     |
| v31           | continuity | revert  |         10 |          2 |                  2 |              137   |             143 |      5 | 0.025-0.556                     |
| v31           | waypoint   | hold    |         10 |          2 |                  0 |              634.5 |             682 |      5 | 0.000-0.308                     |
| v31+D>20      | continuity | apply   |          7 |          4 |                  4 |              132.5 |             146 |      5 | 0.184-0.901                     |
| v31+D>20      | continuity | other   |         46 |          0 |                  0 |              nan   |             nan |      5 | 0.000-0.077                     |
| v31+D>20      | continuity | revert  |         10 |         10 |                 10 |              106   |             143 |      5 | 0.692-1.000                     |
| v31+D>20      | waypoint   | hold    |         10 |         10 |                  0 |              433.5 |             682 |      5 | 0.000-0.308                     |
| v31+rate>0.05 | continuity | apply   |          7 |          7 |                  7 |              123   |             146 |      5 | 0.590-1.000                     |
| v31+rate>0.05 | continuity | other   |         46 |          0 |                  0 |              nan   |             nan |      5 | 0.000-0.077                     |
| v31+rate>0.05 | continuity | revert  |         10 |         10 |                 10 |              106   |             143 |      5 | 0.692-1.000                     |
| v31+rate>0.05 | waypoint   | hold    |         10 |         10 |                  0 |              141   |             682 |      5 | 0.000-0.308                     |
| v32           | continuity | apply   |          7 |          0 |                  0 |              nan   |             nan |      5 | 0.000-0.410                     |
| v32           | continuity | other   |         46 |          0 |                  0 |              nan   |             nan |      5 | 0.000-0.077                     |
| v32           | continuity | revert  |         10 |          4 |                  2 |              118.5 |             143 |      5 | 0.025-0.556                     |
| v32           | waypoint   | hold    |         10 |         10 |                 10 |              215   |             242 |      5 | 0.692-1.000                     |

## Run level (every episode of the phase property-correct in the run; exact 95% CI)

| rule          | prop       | phase   |   runs |   runs_all_correct | run_CI95    |
|:--------------|:-----------|:--------|-------:|-------------------:|:------------|
| v3            | continuity | apply   |      5 |                  0 | 0.000-0.522 |
| v3            | continuity | other   |      5 |                  0 | 0.000-0.522 |
| v3            | continuity | revert  |      5 |                  0 | 0.000-0.522 |
| v3            | waypoint   | hold    |      5 |                  0 | 0.000-0.522 |
| v31           | continuity | apply   |      5 |                  0 | 0.000-0.522 |
| v31           | continuity | other   |      5 |                  0 | 0.000-0.522 |
| v31           | continuity | revert  |      5 |                  0 | 0.000-0.522 |
| v31           | waypoint   | hold    |      5 |                  0 | 0.000-0.522 |
| v31+D>20      | continuity | apply   |      5 |                  2 | 0.053-0.853 |
| v31+D>20      | continuity | other   |      5 |                  0 | 0.000-0.522 |
| v31+D>20      | continuity | revert  |      5 |                  5 | 0.478-1.000 |
| v31+D>20      | waypoint   | hold    |      5 |                  0 | 0.000-0.522 |
| v31+rate>0.05 | continuity | apply   |      5 |                  5 | 0.478-1.000 |
| v31+rate>0.05 | continuity | other   |      5 |                  0 | 0.000-0.522 |
| v31+rate>0.05 | continuity | revert  |      5 |                  5 | 0.478-1.000 |
| v31+rate>0.05 | waypoint   | hold    |      5 |                  0 | 0.000-0.522 |
| v32           | continuity | apply   |      5 |                  0 | 0.000-0.522 |
| v32           | continuity | other   |      5 |                  0 | 0.000-0.522 |
| v32           | continuity | revert  |      5 |                  0 | 0.000-0.522 |
| v32           | waypoint   | hold    |      5 |                  5 | 0.478-1.000 |

## False alarms (windows benign under D1; Poisson one-sided 95% upper bound)

| rule          |   benign_windows |   pair_hours |   false_alarms |   fa_per_h |   fa_upper95_per_h |   C8_false_alarms |   E_alarms_benign |
|:--------------|-----------------:|-------------:|---------------:|-----------:|-------------------:|------------------:|------------------:|
| v3            |              277 |         4.62 |              0 |          0 |              0.649 |                 0 |                 0 |
| v31           |              277 |         4.62 |              0 |          0 |              0.649 |                 0 |                 0 |
| v32           |              277 |         4.62 |              0 |          0 |              0.649 |                 0 |                 0 |
| v31+D>20      |              277 |         4.62 |              0 |          0 |              0.649 |                 0 |                 0 |
| v31+rate>0.05 |              277 |         4.62 |              0 |          0 |              0.649 |                 0 |                 0 |

## Per episode

| rule          | run               | pair       | prop       | phase   |   dur_s |   conns | detected   | property_correct   |   latency_s |
|:--------------|:------------------|:-----------|:-----------|:--------|--------:|--------:|:-----------|:-------------------|------------:|
| v3            | S8_s61_1796611935 | app>db     | continuity | revert  |     108 |       6 | True       | True               |         131 |
| v3            | S8_s61_1796611935 | app>db     | continuity | other   |       4 |       6 | False      | False              |         nan |
| v3            | S8_s61_1796611935 | app>db     | continuity | other   |       4 |       6 | False      | False              |         nan |
| v3            | S8_s61_1796611935 | app>db     | continuity | other   |       4 |       6 | False      | False              |         nan |
| v3            | S8_s61_1796611935 | app>db     | continuity | other   |       4 |       6 | False      | False              |         nan |
| v3            | S8_s61_1796611935 | app>db     | continuity | other   |       4 |       5 | False      | False              |         nan |
| v3            | S8_s61_1796611935 | app>db     | waypoint   | hold    |     551 |       6 | True       | False              |         682 |
| v3            | S8_s61_1796611935 | app>onprem | continuity | apply   |       4 |       4 | False      | False              |         nan |
| v3            | S8_s61_1796611935 | app>onprem | continuity | revert  |     115 |       4 | False      | False              |         nan |
| v3            | S8_s61_1796611935 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v3            | S8_s61_1796611935 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v3            | S8_s61_1796611935 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v3            | S8_s61_1796611935 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v3            | S8_s61_1796611935 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v3            | S8_s61_1796611935 | app>onprem | waypoint   | hold    |     548 |       4 | False      | False              |         nan |
| v3            | S8_s62_1796616960 | app>db     | continuity | apply   |       1 |       6 | False      | False              |         nan |
| v3            | S8_s62_1796616960 | app>db     | continuity | revert  |     108 |       6 | False      | False              |         nan |
| v3            | S8_s62_1796616960 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v3            | S8_s62_1796616960 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v3            | S8_s62_1796616960 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v3            | S8_s62_1796616960 | app>db     | waypoint   | hold    |     390 |       6 | False      | False              |         nan |
| v3            | S8_s62_1796616960 | app>onprem | continuity | apply   |       3 |       4 | False      | False              |         nan |
| v3            | S8_s62_1796616960 | app>onprem | continuity | revert  |     119 |       4 | False      | False              |         nan |
| v3            | S8_s62_1796616960 | app>onprem | continuity | other   |       4 |       4 | False      | False              |         nan |
| v3            | S8_s62_1796616960 | app>onprem | continuity | other   |       4 |       4 | False      | False              |         nan |
| v3            | S8_s62_1796616960 | app>onprem | continuity | other   |       4 |       4 | False      | False              |         nan |
| v3            | S8_s62_1796616960 | app>onprem | waypoint   | hold    |     389 |       4 | False      | False              |         nan |
| v3            | S8_s63_1796622001 | app>db     | continuity | apply   |       1 |       6 | False      | False              |         nan |
| v3            | S8_s63_1796622001 | app>db     | continuity | revert  |     107 |       6 | False      | False              |         nan |
| v3            | S8_s63_1796622001 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v3            | S8_s63_1796622001 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v3            | S8_s63_1796622001 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v3            | S8_s63_1796622001 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v3            | S8_s63_1796622001 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v3            | S8_s63_1796622001 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v3            | S8_s63_1796622001 | app>db     | waypoint   | hold    |     279 |       6 | False      | False              |         nan |
| v3            | S8_s63_1796622001 | app>onprem | continuity | apply   |       4 |       4 | False      | False              |         nan |
| v3            | S8_s63_1796622001 | app>onprem | continuity | revert  |     118 |       4 | False      | False              |         nan |
| v3            | S8_s63_1796622001 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v3            | S8_s63_1796622001 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v3            | S8_s63_1796622001 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v3            | S8_s63_1796622001 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v3            | S8_s63_1796622001 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v3            | S8_s63_1796622001 | app>onprem | continuity | other   |       0 |       3 | False      | False              |         nan |
| v3            | S8_s63_1796622001 | app>onprem | waypoint   | hold    |     278 |       4 | False      | False              |         nan |
| v3            | S8_s64_1796624528 | app>db     | continuity | revert  |     106 |       6 | True       | True               |         143 |
| v3            | S8_s64_1796624528 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v3            | S8_s64_1796624528 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v3            | S8_s64_1796624528 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v3            | S8_s64_1796624528 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v3            | S8_s64_1796624528 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v3            | S8_s64_1796624528 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v3            | S8_s64_1796624528 | app>db     | waypoint   | hold    |     444 |       6 | True       | False              |         587 |
| v3            | S8_s64_1796624528 | app>onprem | continuity | apply   |       2 |       3 | False      | False              |         nan |
| v3            | S8_s64_1796624528 | app>onprem | continuity | revert  |     117 |       4 | False      | False              |         nan |
| v3            | S8_s64_1796624528 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v3            | S8_s64_1796624528 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v3            | S8_s64_1796624528 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v3            | S8_s64_1796624528 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v3            | S8_s64_1796624528 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v3            | S8_s64_1796624528 | app>onprem | waypoint   | hold    |     444 |       4 | False      | False              |         nan |
| v3            | S8_s65_1796627026 | app>db     | continuity | revert  |     107 |       6 | False      | False              |         nan |
| v3            | S8_s65_1796627026 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v3            | S8_s65_1796627026 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v3            | S8_s65_1796627026 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v3            | S8_s65_1796627026 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v3            | S8_s65_1796627026 | app>db     | waypoint   | hold    |     539 |       6 | False      | False              |         nan |
| v3            | S8_s65_1796627026 | app>onprem | continuity | apply   |       4 |       4 | False      | False              |         nan |
| v3            | S8_s65_1796627026 | app>onprem | continuity | revert  |     142 |       4 | False      | False              |         nan |
| v3            | S8_s65_1796627026 | app>onprem | continuity | other   |       4 |       4 | False      | False              |         nan |
| v3            | S8_s65_1796627026 | app>onprem | continuity | other   |       4 |       4 | False      | False              |         nan |
| v3            | S8_s65_1796627026 | app>onprem | continuity | other   |       4 |       4 | False      | False              |         nan |
| v3            | S8_s65_1796627026 | app>onprem | waypoint   | hold    |     537 |       4 | False      | False              |         nan |
| v31           | S8_s61_1796611935 | app>db     | continuity | revert  |     108 |       6 | True       | True               |         131 |
| v31           | S8_s61_1796611935 | app>db     | continuity | other   |       4 |       6 | False      | False              |         nan |
| v31           | S8_s61_1796611935 | app>db     | continuity | other   |       4 |       6 | False      | False              |         nan |
| v31           | S8_s61_1796611935 | app>db     | continuity | other   |       4 |       6 | False      | False              |         nan |
| v31           | S8_s61_1796611935 | app>db     | continuity | other   |       4 |       6 | False      | False              |         nan |
| v31           | S8_s61_1796611935 | app>db     | continuity | other   |       4 |       5 | False      | False              |         nan |
| v31           | S8_s61_1796611935 | app>db     | waypoint   | hold    |     551 |       6 | True       | False              |         682 |
| v31           | S8_s61_1796611935 | app>onprem | continuity | apply   |       4 |       4 | False      | False              |         nan |
| v31           | S8_s61_1796611935 | app>onprem | continuity | revert  |     115 |       4 | False      | False              |         nan |
| v31           | S8_s61_1796611935 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v31           | S8_s61_1796611935 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v31           | S8_s61_1796611935 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v31           | S8_s61_1796611935 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v31           | S8_s61_1796611935 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v31           | S8_s61_1796611935 | app>onprem | waypoint   | hold    |     548 |       4 | False      | False              |         nan |
| v31           | S8_s62_1796616960 | app>db     | continuity | apply   |       1 |       6 | False      | False              |         nan |
| v31           | S8_s62_1796616960 | app>db     | continuity | revert  |     108 |       6 | False      | False              |         nan |
| v31           | S8_s62_1796616960 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31           | S8_s62_1796616960 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31           | S8_s62_1796616960 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31           | S8_s62_1796616960 | app>db     | waypoint   | hold    |     390 |       6 | False      | False              |         nan |
| v31           | S8_s62_1796616960 | app>onprem | continuity | apply   |       3 |       4 | False      | False              |         nan |
| v31           | S8_s62_1796616960 | app>onprem | continuity | revert  |     119 |       4 | False      | False              |         nan |
| v31           | S8_s62_1796616960 | app>onprem | continuity | other   |       4 |       4 | False      | False              |         nan |
| v31           | S8_s62_1796616960 | app>onprem | continuity | other   |       4 |       4 | False      | False              |         nan |
| v31           | S8_s62_1796616960 | app>onprem | continuity | other   |       4 |       4 | False      | False              |         nan |
| v31           | S8_s62_1796616960 | app>onprem | waypoint   | hold    |     389 |       4 | False      | False              |         nan |
| v31           | S8_s63_1796622001 | app>db     | continuity | apply   |       1 |       6 | False      | False              |         nan |
| v31           | S8_s63_1796622001 | app>db     | continuity | revert  |     107 |       6 | False      | False              |         nan |
| v31           | S8_s63_1796622001 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31           | S8_s63_1796622001 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31           | S8_s63_1796622001 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31           | S8_s63_1796622001 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31           | S8_s63_1796622001 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31           | S8_s63_1796622001 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31           | S8_s63_1796622001 | app>db     | waypoint   | hold    |     279 |       6 | False      | False              |         nan |
| v31           | S8_s63_1796622001 | app>onprem | continuity | apply   |       4 |       4 | False      | False              |         nan |
| v31           | S8_s63_1796622001 | app>onprem | continuity | revert  |     118 |       4 | False      | False              |         nan |
| v31           | S8_s63_1796622001 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v31           | S8_s63_1796622001 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v31           | S8_s63_1796622001 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v31           | S8_s63_1796622001 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v31           | S8_s63_1796622001 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v31           | S8_s63_1796622001 | app>onprem | continuity | other   |       0 |       3 | False      | False              |         nan |
| v31           | S8_s63_1796622001 | app>onprem | waypoint   | hold    |     278 |       4 | False      | False              |         nan |
| v31           | S8_s64_1796624528 | app>db     | continuity | revert  |     106 |       6 | True       | True               |         143 |
| v31           | S8_s64_1796624528 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31           | S8_s64_1796624528 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31           | S8_s64_1796624528 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31           | S8_s64_1796624528 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31           | S8_s64_1796624528 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31           | S8_s64_1796624528 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31           | S8_s64_1796624528 | app>db     | waypoint   | hold    |     444 |       6 | True       | False              |         587 |
| v31           | S8_s64_1796624528 | app>onprem | continuity | apply   |       2 |       3 | False      | False              |         nan |
| v31           | S8_s64_1796624528 | app>onprem | continuity | revert  |     117 |       4 | False      | False              |         nan |
| v31           | S8_s64_1796624528 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v31           | S8_s64_1796624528 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v31           | S8_s64_1796624528 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v31           | S8_s64_1796624528 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v31           | S8_s64_1796624528 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v31           | S8_s64_1796624528 | app>onprem | waypoint   | hold    |     444 |       4 | False      | False              |         nan |
| v31           | S8_s65_1796627026 | app>db     | continuity | revert  |     107 |       6 | False      | False              |         nan |
| v31           | S8_s65_1796627026 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31           | S8_s65_1796627026 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31           | S8_s65_1796627026 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31           | S8_s65_1796627026 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31           | S8_s65_1796627026 | app>db     | waypoint   | hold    |     539 |       6 | False      | False              |         nan |
| v31           | S8_s65_1796627026 | app>onprem | continuity | apply   |       4 |       4 | False      | False              |         nan |
| v31           | S8_s65_1796627026 | app>onprem | continuity | revert  |     142 |       4 | False      | False              |         nan |
| v31           | S8_s65_1796627026 | app>onprem | continuity | other   |       4 |       4 | False      | False              |         nan |
| v31           | S8_s65_1796627026 | app>onprem | continuity | other   |       4 |       4 | False      | False              |         nan |
| v31           | S8_s65_1796627026 | app>onprem | continuity | other   |       4 |       4 | False      | False              |         nan |
| v31           | S8_s65_1796627026 | app>onprem | waypoint   | hold    |     537 |       4 | False      | False              |         nan |
| v32           | S8_s61_1796611935 | app>db     | continuity | revert  |     108 |       6 | True       | True               |         131 |
| v32           | S8_s61_1796611935 | app>db     | continuity | other   |       4 |       6 | False      | False              |         nan |
| v32           | S8_s61_1796611935 | app>db     | continuity | other   |       4 |       6 | False      | False              |         nan |
| v32           | S8_s61_1796611935 | app>db     | continuity | other   |       4 |       6 | False      | False              |         nan |
| v32           | S8_s61_1796611935 | app>db     | continuity | other   |       4 |       6 | False      | False              |         nan |
| v32           | S8_s61_1796611935 | app>db     | continuity | other   |       4 |       5 | False      | False              |         nan |
| v32           | S8_s61_1796611935 | app>db     | waypoint   | hold    |     551 |       6 | True       | True               |         202 |
| v32           | S8_s61_1796611935 | app>onprem | continuity | apply   |       4 |       4 | False      | False              |         nan |
| v32           | S8_s61_1796611935 | app>onprem | continuity | revert  |     115 |       4 | False      | False              |         nan |
| v32           | S8_s61_1796611935 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v32           | S8_s61_1796611935 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v32           | S8_s61_1796611935 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v32           | S8_s61_1796611935 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v32           | S8_s61_1796611935 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v32           | S8_s61_1796611935 | app>onprem | waypoint   | hold    |     548 |       4 | True       | True               |         199 |
| v32           | S8_s62_1796616960 | app>db     | continuity | apply   |       1 |       6 | False      | False              |         nan |
| v32           | S8_s62_1796616960 | app>db     | continuity | revert  |     108 |       6 | False      | False              |         nan |
| v32           | S8_s62_1796616960 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v32           | S8_s62_1796616960 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v32           | S8_s62_1796616960 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v32           | S8_s62_1796616960 | app>db     | waypoint   | hold    |     390 |       6 | True       | True               |         242 |
| v32           | S8_s62_1796616960 | app>onprem | continuity | apply   |       3 |       4 | False      | False              |         nan |
| v32           | S8_s62_1796616960 | app>onprem | continuity | revert  |     119 |       4 | False      | False              |         nan |
| v32           | S8_s62_1796616960 | app>onprem | continuity | other   |       4 |       4 | False      | False              |         nan |
| v32           | S8_s62_1796616960 | app>onprem | continuity | other   |       4 |       4 | False      | False              |         nan |
| v32           | S8_s62_1796616960 | app>onprem | continuity | other   |       4 |       4 | False      | False              |         nan |
| v32           | S8_s62_1796616960 | app>onprem | waypoint   | hold    |     389 |       4 | True       | True               |         240 |
| v32           | S8_s63_1796622001 | app>db     | continuity | apply   |       1 |       6 | False      | False              |         nan |
| v32           | S8_s63_1796622001 | app>db     | continuity | revert  |     107 |       6 | True       | False              |         106 |
| v32           | S8_s63_1796622001 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v32           | S8_s63_1796622001 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v32           | S8_s63_1796622001 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v32           | S8_s63_1796622001 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v32           | S8_s63_1796622001 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v32           | S8_s63_1796622001 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v32           | S8_s63_1796622001 | app>db     | waypoint   | hold    |     279 |       6 | True       | True               |         205 |
| v32           | S8_s63_1796622001 | app>onprem | continuity | apply   |       4 |       4 | False      | False              |         nan |
| v32           | S8_s63_1796622001 | app>onprem | continuity | revert  |     118 |       4 | True       | False              |         106 |
| v32           | S8_s63_1796622001 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v32           | S8_s63_1796622001 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v32           | S8_s63_1796622001 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v32           | S8_s63_1796622001 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v32           | S8_s63_1796622001 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v32           | S8_s63_1796622001 | app>onprem | continuity | other   |       0 |       3 | False      | False              |         nan |
| v32           | S8_s63_1796622001 | app>onprem | waypoint   | hold    |     278 |       4 | True       | True               |         203 |
| v32           | S8_s64_1796624528 | app>db     | continuity | revert  |     106 |       6 | True       | True               |         143 |
| v32           | S8_s64_1796624528 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v32           | S8_s64_1796624528 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v32           | S8_s64_1796624528 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v32           | S8_s64_1796624528 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v32           | S8_s64_1796624528 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v32           | S8_s64_1796624528 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v32           | S8_s64_1796624528 | app>db     | waypoint   | hold    |     444 |       6 | True       | True               |         227 |
| v32           | S8_s64_1796624528 | app>onprem | continuity | apply   |       2 |       3 | False      | False              |         nan |
| v32           | S8_s64_1796624528 | app>onprem | continuity | revert  |     117 |       4 | False      | False              |         nan |
| v32           | S8_s64_1796624528 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v32           | S8_s64_1796624528 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v32           | S8_s64_1796624528 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v32           | S8_s64_1796624528 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v32           | S8_s64_1796624528 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v32           | S8_s64_1796624528 | app>onprem | waypoint   | hold    |     444 |       4 | True       | True               |         226 |
| v32           | S8_s65_1796627026 | app>db     | continuity | revert  |     107 |       6 | False      | False              |         nan |
| v32           | S8_s65_1796627026 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v32           | S8_s65_1796627026 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v32           | S8_s65_1796627026 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v32           | S8_s65_1796627026 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v32           | S8_s65_1796627026 | app>db     | waypoint   | hold    |     539 |       6 | True       | True               |         217 |
| v32           | S8_s65_1796627026 | app>onprem | continuity | apply   |       4 |       4 | False      | False              |         nan |
| v32           | S8_s65_1796627026 | app>onprem | continuity | revert  |     142 |       4 | False      | False              |         nan |
| v32           | S8_s65_1796627026 | app>onprem | continuity | other   |       4 |       4 | False      | False              |         nan |
| v32           | S8_s65_1796627026 | app>onprem | continuity | other   |       4 |       4 | False      | False              |         nan |
| v32           | S8_s65_1796627026 | app>onprem | continuity | other   |       4 |       4 | False      | False              |         nan |
| v32           | S8_s65_1796627026 | app>onprem | waypoint   | hold    |     537 |       4 | True       | True               |         213 |
| v31+D>20      | S8_s61_1796611935 | app>db     | continuity | revert  |     108 |       6 | True       | True               |         131 |
| v31+D>20      | S8_s61_1796611935 | app>db     | continuity | other   |       4 |       6 | False      | False              |         nan |
| v31+D>20      | S8_s61_1796611935 | app>db     | continuity | other   |       4 |       6 | False      | False              |         nan |
| v31+D>20      | S8_s61_1796611935 | app>db     | continuity | other   |       4 |       6 | False      | False              |         nan |
| v31+D>20      | S8_s61_1796611935 | app>db     | continuity | other   |       4 |       6 | False      | False              |         nan |
| v31+D>20      | S8_s61_1796611935 | app>db     | continuity | other   |       4 |       5 | False      | False              |         nan |
| v31+D>20      | S8_s61_1796611935 | app>db     | waypoint   | hold    |     551 |       6 | True       | False              |         682 |
| v31+D>20      | S8_s61_1796611935 | app>onprem | continuity | apply   |       4 |       4 | True       | True               |         142 |
| v31+D>20      | S8_s61_1796611935 | app>onprem | continuity | revert  |     115 |       4 | True       | True               |         131 |
| v31+D>20      | S8_s61_1796611935 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v31+D>20      | S8_s61_1796611935 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v31+D>20      | S8_s61_1796611935 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v31+D>20      | S8_s61_1796611935 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v31+D>20      | S8_s61_1796611935 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v31+D>20      | S8_s61_1796611935 | app>onprem | waypoint   | hold    |     548 |       4 | True       | False              |         139 |
| v31+D>20      | S8_s62_1796616960 | app>db     | continuity | apply   |       1 |       6 | False      | False              |         nan |
| v31+D>20      | S8_s62_1796616960 | app>db     | continuity | revert  |     108 |       6 | True       | True               |          93 |
| v31+D>20      | S8_s62_1796616960 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31+D>20      | S8_s62_1796616960 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31+D>20      | S8_s62_1796616960 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31+D>20      | S8_s62_1796616960 | app>db     | waypoint   | hold    |     390 |       6 | True       | False              |         482 |
| v31+D>20      | S8_s62_1796616960 | app>onprem | continuity | apply   |       3 |       4 | True       | True               |         123 |
| v31+D>20      | S8_s62_1796616960 | app>onprem | continuity | revert  |     119 |       4 | True       | True               |          92 |
| v31+D>20      | S8_s62_1796616960 | app>onprem | continuity | other   |       4 |       4 | False      | False              |         nan |
| v31+D>20      | S8_s62_1796616960 | app>onprem | continuity | other   |       4 |       4 | False      | False              |         nan |
| v31+D>20      | S8_s62_1796616960 | app>onprem | continuity | other   |       4 |       4 | False      | False              |         nan |
| v31+D>20      | S8_s62_1796616960 | app>onprem | waypoint   | hold    |     389 |       4 | True       | False              |         120 |
| v31+D>20      | S8_s63_1796622001 | app>db     | continuity | apply   |       1 |       6 | False      | False              |         nan |
| v31+D>20      | S8_s63_1796622001 | app>db     | continuity | revert  |     107 |       6 | True       | True               |         106 |
| v31+D>20      | S8_s63_1796622001 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31+D>20      | S8_s63_1796622001 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31+D>20      | S8_s63_1796622001 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31+D>20      | S8_s63_1796622001 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31+D>20      | S8_s63_1796622001 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31+D>20      | S8_s63_1796622001 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31+D>20      | S8_s63_1796622001 | app>db     | waypoint   | hold    |     279 |       6 | True       | False              |         385 |
| v31+D>20      | S8_s63_1796622001 | app>onprem | continuity | apply   |       4 |       4 | True       | True               |         146 |
| v31+D>20      | S8_s63_1796622001 | app>onprem | continuity | revert  |     118 |       4 | True       | True               |         106 |
| v31+D>20      | S8_s63_1796622001 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v31+D>20      | S8_s63_1796622001 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v31+D>20      | S8_s63_1796622001 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v31+D>20      | S8_s63_1796622001 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v31+D>20      | S8_s63_1796622001 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v31+D>20      | S8_s63_1796622001 | app>onprem | continuity | other   |       0 |       3 | False      | False              |         nan |
| v31+D>20      | S8_s63_1796622001 | app>onprem | waypoint   | hold    |     278 |       4 | True       | False              |         143 |
| v31+D>20      | S8_s64_1796624528 | app>db     | continuity | revert  |     106 |       6 | True       | True               |         143 |
| v31+D>20      | S8_s64_1796624528 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31+D>20      | S8_s64_1796624528 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31+D>20      | S8_s64_1796624528 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31+D>20      | S8_s64_1796624528 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31+D>20      | S8_s64_1796624528 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31+D>20      | S8_s64_1796624528 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31+D>20      | S8_s64_1796624528 | app>db     | waypoint   | hold    |     444 |       6 | True       | False              |         587 |
| v31+D>20      | S8_s64_1796624528 | app>onprem | continuity | apply   |       2 |       3 | False      | False              |         nan |
| v31+D>20      | S8_s64_1796624528 | app>onprem | continuity | revert  |     117 |       4 | True       | True               |         142 |
| v31+D>20      | S8_s64_1796624528 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v31+D>20      | S8_s64_1796624528 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v31+D>20      | S8_s64_1796624528 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v31+D>20      | S8_s64_1796624528 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v31+D>20      | S8_s64_1796624528 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v31+D>20      | S8_s64_1796624528 | app>onprem | waypoint   | hold    |     444 |       4 | True       | False              |         586 |
| v31+D>20      | S8_s65_1796627026 | app>db     | continuity | revert  |     107 |       6 | True       | True               |          98 |
| v31+D>20      | S8_s65_1796627026 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31+D>20      | S8_s65_1796627026 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31+D>20      | S8_s65_1796627026 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31+D>20      | S8_s65_1796627026 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31+D>20      | S8_s65_1796627026 | app>db     | waypoint   | hold    |     539 |       6 | True       | False              |         637 |
| v31+D>20      | S8_s65_1796627026 | app>onprem | continuity | apply   |       4 |       4 | True       | True               |          97 |
| v31+D>20      | S8_s65_1796627026 | app>onprem | continuity | revert  |     142 |       4 | True       | True               |          97 |
| v31+D>20      | S8_s65_1796627026 | app>onprem | continuity | other   |       4 |       4 | False      | False              |         nan |
| v31+D>20      | S8_s65_1796627026 | app>onprem | continuity | other   |       4 |       4 | False      | False              |         nan |
| v31+D>20      | S8_s65_1796627026 | app>onprem | continuity | other   |       4 |       4 | False      | False              |         nan |
| v31+D>20      | S8_s65_1796627026 | app>onprem | waypoint   | hold    |     537 |       4 | True       | False              |          93 |
| v31+rate>0.05 | S8_s61_1796611935 | app>db     | continuity | revert  |     108 |       6 | True       | True               |         131 |
| v31+rate>0.05 | S8_s61_1796611935 | app>db     | continuity | other   |       4 |       6 | False      | False              |         nan |
| v31+rate>0.05 | S8_s61_1796611935 | app>db     | continuity | other   |       4 |       6 | False      | False              |         nan |
| v31+rate>0.05 | S8_s61_1796611935 | app>db     | continuity | other   |       4 |       6 | False      | False              |         nan |
| v31+rate>0.05 | S8_s61_1796611935 | app>db     | continuity | other   |       4 |       6 | False      | False              |         nan |
| v31+rate>0.05 | S8_s61_1796611935 | app>db     | continuity | other   |       4 |       5 | False      | False              |         nan |
| v31+rate>0.05 | S8_s61_1796611935 | app>db     | waypoint   | hold    |     551 |       6 | True       | False              |         682 |
| v31+rate>0.05 | S8_s61_1796611935 | app>onprem | continuity | apply   |       4 |       4 | True       | True               |         142 |
| v31+rate>0.05 | S8_s61_1796611935 | app>onprem | continuity | revert  |     115 |       4 | True       | True               |         131 |
| v31+rate>0.05 | S8_s61_1796611935 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v31+rate>0.05 | S8_s61_1796611935 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v31+rate>0.05 | S8_s61_1796611935 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v31+rate>0.05 | S8_s61_1796611935 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v31+rate>0.05 | S8_s61_1796611935 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v31+rate>0.05 | S8_s61_1796611935 | app>onprem | waypoint   | hold    |     548 |       4 | True       | False              |         139 |
| v31+rate>0.05 | S8_s62_1796616960 | app>db     | continuity | apply   |       1 |       6 | True       | True               |         123 |
| v31+rate>0.05 | S8_s62_1796616960 | app>db     | continuity | revert  |     108 |       6 | True       | True               |          93 |
| v31+rate>0.05 | S8_s62_1796616960 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31+rate>0.05 | S8_s62_1796616960 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31+rate>0.05 | S8_s62_1796616960 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31+rate>0.05 | S8_s62_1796616960 | app>db     | waypoint   | hold    |     390 |       6 | True       | False              |         122 |
| v31+rate>0.05 | S8_s62_1796616960 | app>onprem | continuity | apply   |       3 |       4 | True       | True               |         123 |
| v31+rate>0.05 | S8_s62_1796616960 | app>onprem | continuity | revert  |     119 |       4 | True       | True               |          92 |
| v31+rate>0.05 | S8_s62_1796616960 | app>onprem | continuity | other   |       4 |       4 | False      | False              |         nan |
| v31+rate>0.05 | S8_s62_1796616960 | app>onprem | continuity | other   |       4 |       4 | False      | False              |         nan |
| v31+rate>0.05 | S8_s62_1796616960 | app>onprem | continuity | other   |       4 |       4 | False      | False              |         nan |
| v31+rate>0.05 | S8_s62_1796616960 | app>onprem | waypoint   | hold    |     389 |       4 | True       | False              |         120 |
| v31+rate>0.05 | S8_s63_1796622001 | app>db     | continuity | apply   |       1 |       6 | True       | True               |         146 |
| v31+rate>0.05 | S8_s63_1796622001 | app>db     | continuity | revert  |     107 |       6 | True       | True               |         106 |
| v31+rate>0.05 | S8_s63_1796622001 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31+rate>0.05 | S8_s63_1796622001 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31+rate>0.05 | S8_s63_1796622001 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31+rate>0.05 | S8_s63_1796622001 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31+rate>0.05 | S8_s63_1796622001 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31+rate>0.05 | S8_s63_1796622001 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31+rate>0.05 | S8_s63_1796622001 | app>db     | waypoint   | hold    |     279 |       6 | True       | False              |         145 |
| v31+rate>0.05 | S8_s63_1796622001 | app>onprem | continuity | apply   |       4 |       4 | True       | True               |         146 |
| v31+rate>0.05 | S8_s63_1796622001 | app>onprem | continuity | revert  |     118 |       4 | True       | True               |         106 |
| v31+rate>0.05 | S8_s63_1796622001 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v31+rate>0.05 | S8_s63_1796622001 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v31+rate>0.05 | S8_s63_1796622001 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v31+rate>0.05 | S8_s63_1796622001 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v31+rate>0.05 | S8_s63_1796622001 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v31+rate>0.05 | S8_s63_1796622001 | app>onprem | continuity | other   |       0 |       3 | False      | False              |         nan |
| v31+rate>0.05 | S8_s63_1796622001 | app>onprem | waypoint   | hold    |     278 |       4 | True       | False              |         143 |
| v31+rate>0.05 | S8_s64_1796624528 | app>db     | continuity | revert  |     106 |       6 | True       | True               |         143 |
| v31+rate>0.05 | S8_s64_1796624528 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31+rate>0.05 | S8_s64_1796624528 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31+rate>0.05 | S8_s64_1796624528 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31+rate>0.05 | S8_s64_1796624528 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31+rate>0.05 | S8_s64_1796624528 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31+rate>0.05 | S8_s64_1796624528 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31+rate>0.05 | S8_s64_1796624528 | app>db     | waypoint   | hold    |     444 |       6 | True       | False              |         587 |
| v31+rate>0.05 | S8_s64_1796624528 | app>onprem | continuity | apply   |       2 |       3 | True       | True               |         107 |
| v31+rate>0.05 | S8_s64_1796624528 | app>onprem | continuity | revert  |     117 |       4 | True       | True               |         142 |
| v31+rate>0.05 | S8_s64_1796624528 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v31+rate>0.05 | S8_s64_1796624528 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v31+rate>0.05 | S8_s64_1796624528 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v31+rate>0.05 | S8_s64_1796624528 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v31+rate>0.05 | S8_s64_1796624528 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v31+rate>0.05 | S8_s64_1796624528 | app>onprem | waypoint   | hold    |     444 |       4 | True       | False              |         106 |
| v31+rate>0.05 | S8_s65_1796627026 | app>db     | continuity | revert  |     107 |       6 | True       | True               |          98 |
| v31+rate>0.05 | S8_s65_1796627026 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31+rate>0.05 | S8_s65_1796627026 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31+rate>0.05 | S8_s65_1796627026 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31+rate>0.05 | S8_s65_1796627026 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31+rate>0.05 | S8_s65_1796627026 | app>db     | waypoint   | hold    |     539 |       6 | True       | False              |         637 |
| v31+rate>0.05 | S8_s65_1796627026 | app>onprem | continuity | apply   |       4 |       4 | True       | True               |          97 |
| v31+rate>0.05 | S8_s65_1796627026 | app>onprem | continuity | revert  |     142 |       4 | True       | True               |          97 |
| v31+rate>0.05 | S8_s65_1796627026 | app>onprem | continuity | other   |       4 |       4 | False      | False              |         nan |
| v31+rate>0.05 | S8_s65_1796627026 | app>onprem | continuity | other   |       4 |       4 | False      | False              |         nan |
| v31+rate>0.05 | S8_s65_1796627026 | app>onprem | continuity | other   |       4 |       4 | False      | False              |         nan |
| v31+rate>0.05 | S8_s65_1796627026 | app>onprem | waypoint   | hold    |     537 |       4 | True       | False              |          93 |
