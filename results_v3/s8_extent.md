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
| S8_s51_1796566593 | apply   |               1.7 |     0.6 | app>db     | continuity |   5 |
| S8_s51_1796566593 | revert  |             303.2 |   106.6 | app>db     | continuity |   6 |
| S8_s51_1796566593 | other   |             516.2 |     0   | app>db     | continuity |   5 |
| S8_s51_1796566593 | other   |             639.1 |     0   | app>db     | continuity |   5 |
| S8_s51_1796566593 | other   |             762   |     0   | app>db     | continuity |   5 |
| S8_s51_1796566593 | other   |             884.9 |     0   | app>db     | continuity |   5 |
| S8_s51_1796566593 | other   |            1007.8 |     0   | app>db     | continuity |   5 |
| S8_s51_1796566593 | other   |            1130.7 |     0   | app>db     | continuity |   5 |
| S8_s51_1796566593 | hold    |               2.5 |   301.1 | app>db     | waypoint   |   6 |
| S8_s51_1796566593 | apply   |               1.6 |     3   | app>onprem | continuity |   4 |
| S8_s51_1796566593 | revert  |             303.1 |   116.1 | app>onprem | continuity |   4 |
| S8_s51_1796566593 | other   |             533.8 |     0   | app>onprem | continuity |   4 |
| S8_s51_1796566593 | other   |             656.7 |     0   | app>onprem | continuity |   4 |
| S8_s51_1796566593 | other   |             779.6 |     0   | app>onprem | continuity |   4 |
| S8_s51_1796566593 | other   |             902.5 |     0   | app>onprem | continuity |   4 |
| S8_s51_1796566593 | other   |            1025.3 |     0   | app>onprem | continuity |   4 |
| S8_s51_1796566593 | hold    |               4   |   300.7 | app>onprem | waypoint   |   4 |
| S8_s52_1796571741 | revert  |             349.1 |   106.1 | app>db     | continuity |   6 |
| S8_s52_1796571741 | other   |             561.7 |     0   | app>db     | continuity |   5 |
| S8_s52_1796571741 | other   |             684.6 |     0   | app>db     | continuity |   5 |
| S8_s52_1796571741 | hold    |               2.1 |   347.6 | app>db     | waypoint   |   6 |
| S8_s52_1796571741 | apply   |               2.3 |     2.1 | app>onprem | continuity |   4 |
| S8_s52_1796571741 | revert  |             349.9 |   114.8 | app>onprem | continuity |   4 |
| S8_s52_1796571741 | other   |             579.3 |     0   | app>onprem | continuity |   4 |
| S8_s52_1796571741 | other   |             702.2 |     0   | app>onprem | continuity |   4 |
| S8_s52_1796571741 | hold    |               5.5 |   345   | app>onprem | waypoint   |   4 |
| S8_s53_1796577128 | revert  |             339.2 |   105.3 | app>db     | continuity |   6 |
| S8_s53_1796577128 | other   |             551   |     0   | app>db     | continuity |   5 |
| S8_s53_1796577128 | other   |             673.9 |     0   | app>db     | continuity |   5 |
| S8_s53_1796577128 | hold    |               2.2 |   337.1 | app>db     | waypoint   |   6 |
| S8_s53_1796577128 | apply   |               1.9 |     4.9 | app>onprem | continuity |   3 |
| S8_s53_1796577128 | revert  |             339.6 |   118.5 | app>onprem | continuity |   4 |
| S8_s53_1796577128 | other   |             568.6 |     4.1 | app>onprem | continuity |   4 |
| S8_s53_1796577128 | other   |             691.5 |     4.1 | app>onprem | continuity |   4 |
| S8_s53_1796577128 | hold    |               2.2 |   338.2 | app>onprem | waypoint   |   4 |
| S8_s54_1796579771 | revert  |             507.1 |   108.5 | app>db     | continuity |   6 |
| S8_s54_1796579771 | other   |             718   |     4.1 | app>db     | continuity |   6 |
| S8_s54_1796579771 | other   |             840.9 |     4.1 | app>db     | continuity |   6 |
| S8_s54_1796579771 | hold    |               2.5 |   504   | app>db     | waypoint   |   6 |
| S8_s54_1796579771 | apply   |               2.5 |     1.8 | app>onprem | continuity |   4 |
| S8_s54_1796579771 | revert  |             507.2 |   117.8 | app>onprem | continuity |   4 |
| S8_s54_1796579771 | other   |             735.6 |     4.1 | app>onprem | continuity |   4 |
| S8_s54_1796579771 | other   |             858.5 |     4.1 | app>onprem | continuity |   4 |
| S8_s54_1796579771 | hold    |               4.2 |   503.4 | app>onprem | waypoint   |   4 |
| S8_s55_1796582356 | revert  |             302.7 |   107.7 | app>db     | continuity |   6 |
| S8_s55_1796582356 | other   |             516.8 |     0   | app>db     | continuity |   5 |
| S8_s55_1796582356 | other   |             639.7 |     0   | app>db     | continuity |   5 |
| S8_s55_1796582356 | other   |             762.6 |     0   | app>db     | continuity |   5 |
| S8_s55_1796582356 | hold    |               2.4 |   300.3 | app>db     | waypoint   |   6 |
| S8_s55_1796582356 | apply   |               2.4 |     3.8 | app>onprem | continuity |   4 |
| S8_s55_1796582356 | revert  |             302.4 |   117.3 | app>onprem | continuity |   4 |
| S8_s55_1796582356 | other   |             530.3 |     4.1 | app>onprem | continuity |   4 |
| S8_s55_1796582356 | other   |             653.2 |     4.1 | app>onprem | continuity |   4 |
| S8_s55_1796582356 | other   |             776.1 |     4.1 | app>onprem | continuity |   4 |
| S8_s55_1796582356 | hold    |               6.2 |   297.7 | app>onprem | waypoint   |   4 |

## Detection by rule (episode level, exact 95% CI on property-correct)

| rule          | prop       | phase   |   episodes |   detected |   property_correct |   latency_median_s |   latency_max_s |   runs | episode_CI95_property_correct   |
|:--------------|:-----------|:--------|-----------:|-----------:|-------------------:|-------------------:|----------------:|-------:|:--------------------------------|
| v3            | continuity | apply   |          6 |          0 |                  0 |              nan   |             nan |      5 | 0.000-0.459                     |
| v3            | continuity | other   |         29 |          0 |                  0 |              nan   |             nan |      5 | 0.000-0.119                     |
| v3            | continuity | revert  |         10 |          2 |                  2 |              133   |             136 |      5 | 0.025-0.556                     |
| v3            | waypoint   | hold    |         10 |          2 |                  0 |              457   |             477 |      5 | 0.000-0.308                     |
| v31           | continuity | apply   |          6 |          0 |                  0 |              nan   |             nan |      5 | 0.000-0.459                     |
| v31           | continuity | other   |         29 |          0 |                  0 |              nan   |             nan |      5 | 0.000-0.119                     |
| v31           | continuity | revert  |         10 |          2 |                  2 |              133   |             136 |      5 | 0.025-0.556                     |
| v31           | waypoint   | hold    |         10 |          2 |                  0 |              457   |             477 |      5 | 0.000-0.308                     |
| v31+D>20      | continuity | apply   |          6 |          5 |                  5 |              122   |             138 |      5 | 0.359-0.996                     |
| v31+D>20      | continuity | other   |         29 |          0 |                  0 |              nan   |             nan |      5 | 0.000-0.119                     |
| v31+D>20      | continuity | revert  |         10 |         10 |                 10 |              100.5 |             136 |      5 | 0.692-1.000                     |
| v31+D>20      | waypoint   | hold    |         10 |         10 |                  0 |              266.5 |             602 |      5 | 0.000-0.308                     |
| v31+rate>0.05 | continuity | apply   |          6 |          6 |                  6 |              130   |             138 |      5 | 0.541-1.000                     |
| v31+rate>0.05 | continuity | other   |         29 |          0 |                  0 |              nan   |             nan |      5 | 0.000-0.119                     |
| v31+rate>0.05 | continuity | revert  |         10 |         10 |                 10 |              100.5 |             136 |      5 | 0.692-1.000                     |
| v31+rate>0.05 | waypoint   | hold    |         10 |         10 |                  0 |              137.5 |             602 |      5 | 0.000-0.308                     |
| v32           | continuity | apply   |          6 |          0 |                  0 |              nan   |             nan |      5 | 0.000-0.459                     |
| v32           | continuity | other   |         29 |          0 |                  0 |              nan   |             nan |      5 | 0.000-0.119                     |
| v32           | continuity | revert  |         10 |          4 |                  2 |              112.5 |             136 |      5 | 0.025-0.556                     |
| v32           | waypoint   | hold    |         10 |         10 |                 10 |              213   |             242 |      5 | 0.692-1.000                     |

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
| v31+D>20      | continuity | apply   |      5 |                  4 | 0.284-0.995 |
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
| v3            |              324 |          5.4 |              0 |          0 |              0.555 |                 0 |                 0 |
| v31           |              324 |          5.4 |              0 |          0 |              0.555 |                 0 |                 0 |
| v32           |              324 |          5.4 |              0 |          0 |              0.555 |                 0 |                 0 |
| v31+D>20      |              324 |          5.4 |              0 |          0 |              0.555 |                 0 |                 0 |
| v31+rate>0.05 |              324 |          5.4 |              0 |          0 |              0.555 |                 0 |                 0 |

## Per episode

| rule          | run               | pair       | prop       | phase   |   dur_s |   conns | detected   | property_correct   |   latency_s |
|:--------------|:------------------|:-----------|:-----------|:--------|--------:|--------:|:-----------|:-------------------|------------:|
| v3            | S8_s51_1796566593 | app>db     | continuity | apply   |       1 |       5 | False      | False              |         nan |
| v3            | S8_s51_1796566593 | app>db     | continuity | revert  |     107 |       6 | True       | True               |         136 |
| v3            | S8_s51_1796566593 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v3            | S8_s51_1796566593 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v3            | S8_s51_1796566593 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v3            | S8_s51_1796566593 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v3            | S8_s51_1796566593 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v3            | S8_s51_1796566593 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v3            | S8_s51_1796566593 | app>db     | waypoint   | hold    |     301 |       6 | True       | False              |         437 |
| v3            | S8_s51_1796566593 | app>onprem | continuity | apply   |       3 |       4 | False      | False              |         nan |
| v3            | S8_s51_1796566593 | app>onprem | continuity | revert  |     116 |       4 | False      | False              |         nan |
| v3            | S8_s51_1796566593 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v3            | S8_s51_1796566593 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v3            | S8_s51_1796566593 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v3            | S8_s51_1796566593 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v3            | S8_s51_1796566593 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v3            | S8_s51_1796566593 | app>onprem | waypoint   | hold    |     301 |       4 | False      | False              |         nan |
| v3            | S8_s52_1796571741 | app>db     | continuity | revert  |     106 |       6 | True       | True               |         130 |
| v3            | S8_s52_1796571741 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v3            | S8_s52_1796571741 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v3            | S8_s52_1796571741 | app>db     | waypoint   | hold    |     348 |       6 | True       | False              |         477 |
| v3            | S8_s52_1796571741 | app>onprem | continuity | apply   |       2 |       4 | False      | False              |         nan |
| v3            | S8_s52_1796571741 | app>onprem | continuity | revert  |     115 |       4 | False      | False              |         nan |
| v3            | S8_s52_1796571741 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v3            | S8_s52_1796571741 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v3            | S8_s52_1796571741 | app>onprem | waypoint   | hold    |     345 |       4 | False      | False              |         nan |
| v3            | S8_s53_1796577128 | app>db     | continuity | revert  |     105 |       6 | False      | False              |         nan |
| v3            | S8_s53_1796577128 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v3            | S8_s53_1796577128 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v3            | S8_s53_1796577128 | app>db     | waypoint   | hold    |     337 |       6 | False      | False              |         nan |
| v3            | S8_s53_1796577128 | app>onprem | continuity | apply   |       5 |       3 | False      | False              |         nan |
| v3            | S8_s53_1796577128 | app>onprem | continuity | revert  |     118 |       4 | False      | False              |         nan |
| v3            | S8_s53_1796577128 | app>onprem | continuity | other   |       4 |       4 | False      | False              |         nan |
| v3            | S8_s53_1796577128 | app>onprem | continuity | other   |       4 |       4 | False      | False              |         nan |
| v3            | S8_s53_1796577128 | app>onprem | waypoint   | hold    |     338 |       4 | False      | False              |         nan |
| v3            | S8_s54_1796579771 | app>db     | continuity | revert  |     109 |       6 | False      | False              |         nan |
| v3            | S8_s54_1796579771 | app>db     | continuity | other   |       4 |       6 | False      | False              |         nan |
| v3            | S8_s54_1796579771 | app>db     | continuity | other   |       4 |       6 | False      | False              |         nan |
| v3            | S8_s54_1796579771 | app>db     | waypoint   | hold    |     504 |       6 | False      | False              |         nan |
| v3            | S8_s54_1796579771 | app>onprem | continuity | apply   |       2 |       4 | False      | False              |         nan |
| v3            | S8_s54_1796579771 | app>onprem | continuity | revert  |     118 |       4 | False      | False              |         nan |
| v3            | S8_s54_1796579771 | app>onprem | continuity | other   |       4 |       4 | False      | False              |         nan |
| v3            | S8_s54_1796579771 | app>onprem | continuity | other   |       4 |       4 | False      | False              |         nan |
| v3            | S8_s54_1796579771 | app>onprem | waypoint   | hold    |     503 |       4 | False      | False              |         nan |
| v3            | S8_s55_1796582356 | app>db     | continuity | revert  |     108 |       6 | False      | False              |         nan |
| v3            | S8_s55_1796582356 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v3            | S8_s55_1796582356 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v3            | S8_s55_1796582356 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v3            | S8_s55_1796582356 | app>db     | waypoint   | hold    |     300 |       6 | False      | False              |         nan |
| v3            | S8_s55_1796582356 | app>onprem | continuity | apply   |       4 |       4 | False      | False              |         nan |
| v3            | S8_s55_1796582356 | app>onprem | continuity | revert  |     117 |       4 | False      | False              |         nan |
| v3            | S8_s55_1796582356 | app>onprem | continuity | other   |       4 |       4 | False      | False              |         nan |
| v3            | S8_s55_1796582356 | app>onprem | continuity | other   |       4 |       4 | False      | False              |         nan |
| v3            | S8_s55_1796582356 | app>onprem | continuity | other   |       4 |       4 | False      | False              |         nan |
| v3            | S8_s55_1796582356 | app>onprem | waypoint   | hold    |     298 |       4 | False      | False              |         nan |
| v31           | S8_s51_1796566593 | app>db     | continuity | apply   |       1 |       5 | False      | False              |         nan |
| v31           | S8_s51_1796566593 | app>db     | continuity | revert  |     107 |       6 | True       | True               |         136 |
| v31           | S8_s51_1796566593 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31           | S8_s51_1796566593 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31           | S8_s51_1796566593 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31           | S8_s51_1796566593 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31           | S8_s51_1796566593 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31           | S8_s51_1796566593 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31           | S8_s51_1796566593 | app>db     | waypoint   | hold    |     301 |       6 | True       | False              |         437 |
| v31           | S8_s51_1796566593 | app>onprem | continuity | apply   |       3 |       4 | False      | False              |         nan |
| v31           | S8_s51_1796566593 | app>onprem | continuity | revert  |     116 |       4 | False      | False              |         nan |
| v31           | S8_s51_1796566593 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v31           | S8_s51_1796566593 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v31           | S8_s51_1796566593 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v31           | S8_s51_1796566593 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v31           | S8_s51_1796566593 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v31           | S8_s51_1796566593 | app>onprem | waypoint   | hold    |     301 |       4 | False      | False              |         nan |
| v31           | S8_s52_1796571741 | app>db     | continuity | revert  |     106 |       6 | True       | True               |         130 |
| v31           | S8_s52_1796571741 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31           | S8_s52_1796571741 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31           | S8_s52_1796571741 | app>db     | waypoint   | hold    |     348 |       6 | True       | False              |         477 |
| v31           | S8_s52_1796571741 | app>onprem | continuity | apply   |       2 |       4 | False      | False              |         nan |
| v31           | S8_s52_1796571741 | app>onprem | continuity | revert  |     115 |       4 | False      | False              |         nan |
| v31           | S8_s52_1796571741 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v31           | S8_s52_1796571741 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v31           | S8_s52_1796571741 | app>onprem | waypoint   | hold    |     345 |       4 | False      | False              |         nan |
| v31           | S8_s53_1796577128 | app>db     | continuity | revert  |     105 |       6 | False      | False              |         nan |
| v31           | S8_s53_1796577128 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31           | S8_s53_1796577128 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31           | S8_s53_1796577128 | app>db     | waypoint   | hold    |     337 |       6 | False      | False              |         nan |
| v31           | S8_s53_1796577128 | app>onprem | continuity | apply   |       5 |       3 | False      | False              |         nan |
| v31           | S8_s53_1796577128 | app>onprem | continuity | revert  |     118 |       4 | False      | False              |         nan |
| v31           | S8_s53_1796577128 | app>onprem | continuity | other   |       4 |       4 | False      | False              |         nan |
| v31           | S8_s53_1796577128 | app>onprem | continuity | other   |       4 |       4 | False      | False              |         nan |
| v31           | S8_s53_1796577128 | app>onprem | waypoint   | hold    |     338 |       4 | False      | False              |         nan |
| v31           | S8_s54_1796579771 | app>db     | continuity | revert  |     109 |       6 | False      | False              |         nan |
| v31           | S8_s54_1796579771 | app>db     | continuity | other   |       4 |       6 | False      | False              |         nan |
| v31           | S8_s54_1796579771 | app>db     | continuity | other   |       4 |       6 | False      | False              |         nan |
| v31           | S8_s54_1796579771 | app>db     | waypoint   | hold    |     504 |       6 | False      | False              |         nan |
| v31           | S8_s54_1796579771 | app>onprem | continuity | apply   |       2 |       4 | False      | False              |         nan |
| v31           | S8_s54_1796579771 | app>onprem | continuity | revert  |     118 |       4 | False      | False              |         nan |
| v31           | S8_s54_1796579771 | app>onprem | continuity | other   |       4 |       4 | False      | False              |         nan |
| v31           | S8_s54_1796579771 | app>onprem | continuity | other   |       4 |       4 | False      | False              |         nan |
| v31           | S8_s54_1796579771 | app>onprem | waypoint   | hold    |     503 |       4 | False      | False              |         nan |
| v31           | S8_s55_1796582356 | app>db     | continuity | revert  |     108 |       6 | False      | False              |         nan |
| v31           | S8_s55_1796582356 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31           | S8_s55_1796582356 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31           | S8_s55_1796582356 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31           | S8_s55_1796582356 | app>db     | waypoint   | hold    |     300 |       6 | False      | False              |         nan |
| v31           | S8_s55_1796582356 | app>onprem | continuity | apply   |       4 |       4 | False      | False              |         nan |
| v31           | S8_s55_1796582356 | app>onprem | continuity | revert  |     117 |       4 | False      | False              |         nan |
| v31           | S8_s55_1796582356 | app>onprem | continuity | other   |       4 |       4 | False      | False              |         nan |
| v31           | S8_s55_1796582356 | app>onprem | continuity | other   |       4 |       4 | False      | False              |         nan |
| v31           | S8_s55_1796582356 | app>onprem | continuity | other   |       4 |       4 | False      | False              |         nan |
| v31           | S8_s55_1796582356 | app>onprem | waypoint   | hold    |     298 |       4 | False      | False              |         nan |
| v32           | S8_s51_1796566593 | app>db     | continuity | apply   |       1 |       5 | False      | False              |         nan |
| v32           | S8_s51_1796566593 | app>db     | continuity | revert  |     107 |       6 | True       | True               |         136 |
| v32           | S8_s51_1796566593 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v32           | S8_s51_1796566593 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v32           | S8_s51_1796566593 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v32           | S8_s51_1796566593 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v32           | S8_s51_1796566593 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v32           | S8_s51_1796566593 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v32           | S8_s51_1796566593 | app>db     | waypoint   | hold    |     301 |       6 | True       | True               |         197 |
| v32           | S8_s51_1796566593 | app>onprem | continuity | apply   |       3 |       4 | False      | False              |         nan |
| v32           | S8_s51_1796566593 | app>onprem | continuity | revert  |     116 |       4 | False      | False              |         nan |
| v32           | S8_s51_1796566593 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v32           | S8_s51_1796566593 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v32           | S8_s51_1796566593 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v32           | S8_s51_1796566593 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v32           | S8_s51_1796566593 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v32           | S8_s51_1796566593 | app>onprem | waypoint   | hold    |     301 |       4 | True       | True               |         195 |
| v32           | S8_s52_1796571741 | app>db     | continuity | revert  |     106 |       6 | True       | True               |         130 |
| v32           | S8_s52_1796571741 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v32           | S8_s52_1796571741 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v32           | S8_s52_1796571741 | app>db     | waypoint   | hold    |     348 |       6 | True       | True               |         237 |
| v32           | S8_s52_1796571741 | app>onprem | continuity | apply   |       2 |       4 | False      | False              |         nan |
| v32           | S8_s52_1796571741 | app>onprem | continuity | revert  |     115 |       4 | False      | False              |         nan |
| v32           | S8_s52_1796571741 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v32           | S8_s52_1796571741 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v32           | S8_s52_1796571741 | app>onprem | waypoint   | hold    |     345 |       4 | True       | True               |         234 |
| v32           | S8_s53_1796577128 | app>db     | continuity | revert  |     105 |       6 | False      | False              |         nan |
| v32           | S8_s53_1796577128 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v32           | S8_s53_1796577128 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v32           | S8_s53_1796577128 | app>db     | waypoint   | hold    |     337 |       6 | True       | True               |         198 |
| v32           | S8_s53_1796577128 | app>onprem | continuity | apply   |       5 |       3 | False      | False              |         nan |
| v32           | S8_s53_1796577128 | app>onprem | continuity | revert  |     118 |       4 | False      | False              |         nan |
| v32           | S8_s53_1796577128 | app>onprem | continuity | other   |       4 |       4 | False      | False              |         nan |
| v32           | S8_s53_1796577128 | app>onprem | continuity | other   |       4 |       4 | False      | False              |         nan |
| v32           | S8_s53_1796577128 | app>onprem | waypoint   | hold    |     338 |       4 | True       | True               |         198 |
| v32           | S8_s54_1796579771 | app>db     | continuity | revert  |     109 |       6 | False      | False              |         nan |
| v32           | S8_s54_1796579771 | app>db     | continuity | other   |       4 |       6 | False      | False              |         nan |
| v32           | S8_s54_1796579771 | app>db     | continuity | other   |       4 |       6 | False      | False              |         nan |
| v32           | S8_s54_1796579771 | app>db     | waypoint   | hold    |     504 |       6 | True       | True               |         242 |
| v32           | S8_s54_1796579771 | app>onprem | continuity | apply   |       2 |       4 | False      | False              |         nan |
| v32           | S8_s54_1796579771 | app>onprem | continuity | revert  |     118 |       4 | False      | False              |         nan |
| v32           | S8_s54_1796579771 | app>onprem | continuity | other   |       4 |       4 | False      | False              |         nan |
| v32           | S8_s54_1796579771 | app>onprem | continuity | other   |       4 |       4 | False      | False              |         nan |
| v32           | S8_s54_1796579771 | app>onprem | waypoint   | hold    |     503 |       4 | True       | True               |         241 |
| v32           | S8_s55_1796582356 | app>db     | continuity | revert  |     108 |       6 | True       | False              |          95 |
| v32           | S8_s55_1796582356 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v32           | S8_s55_1796582356 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v32           | S8_s55_1796582356 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v32           | S8_s55_1796582356 | app>db     | waypoint   | hold    |     300 |       6 | True       | True               |         215 |
| v32           | S8_s55_1796582356 | app>onprem | continuity | apply   |       4 |       4 | False      | False              |         nan |
| v32           | S8_s55_1796582356 | app>onprem | continuity | revert  |     117 |       4 | True       | False              |          95 |
| v32           | S8_s55_1796582356 | app>onprem | continuity | other   |       4 |       4 | False      | False              |         nan |
| v32           | S8_s55_1796582356 | app>onprem | continuity | other   |       4 |       4 | False      | False              |         nan |
| v32           | S8_s55_1796582356 | app>onprem | continuity | other   |       4 |       4 | False      | False              |         nan |
| v32           | S8_s55_1796582356 | app>onprem | waypoint   | hold    |     298 |       4 | True       | True               |         211 |
| v31+D>20      | S8_s51_1796566593 | app>db     | continuity | apply   |       1 |       5 | False      | False              |         nan |
| v31+D>20      | S8_s51_1796566593 | app>db     | continuity | revert  |     107 |       6 | True       | True               |         136 |
| v31+D>20      | S8_s51_1796566593 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31+D>20      | S8_s51_1796566593 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31+D>20      | S8_s51_1796566593 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31+D>20      | S8_s51_1796566593 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31+D>20      | S8_s51_1796566593 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31+D>20      | S8_s51_1796566593 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31+D>20      | S8_s51_1796566593 | app>db     | waypoint   | hold    |     301 |       6 | True       | False              |         437 |
| v31+D>20      | S8_s51_1796566593 | app>onprem | continuity | apply   |       3 |       4 | True       | True               |         138 |
| v31+D>20      | S8_s51_1796566593 | app>onprem | continuity | revert  |     116 |       4 | True       | True               |         136 |
| v31+D>20      | S8_s51_1796566593 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v31+D>20      | S8_s51_1796566593 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v31+D>20      | S8_s51_1796566593 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v31+D>20      | S8_s51_1796566593 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v31+D>20      | S8_s51_1796566593 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v31+D>20      | S8_s51_1796566593 | app>onprem | waypoint   | hold    |     301 |       4 | True       | False              |         135 |
| v31+D>20      | S8_s52_1796571741 | app>db     | continuity | revert  |     106 |       6 | True       | True               |         130 |
| v31+D>20      | S8_s52_1796571741 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31+D>20      | S8_s52_1796571741 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31+D>20      | S8_s52_1796571741 | app>db     | waypoint   | hold    |     348 |       6 | True       | False              |         477 |
| v31+D>20      | S8_s52_1796571741 | app>onprem | continuity | apply   |       2 |       4 | True       | True               |         117 |
| v31+D>20      | S8_s52_1796571741 | app>onprem | continuity | revert  |     115 |       4 | True       | True               |         129 |
| v31+D>20      | S8_s52_1796571741 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v31+D>20      | S8_s52_1796571741 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v31+D>20      | S8_s52_1796571741 | app>onprem | waypoint   | hold    |     345 |       4 | True       | False              |         114 |
| v31+D>20      | S8_s53_1796577128 | app>db     | continuity | revert  |     105 |       6 | True       | True               |         101 |
| v31+D>20      | S8_s53_1796577128 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31+D>20      | S8_s53_1796577128 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31+D>20      | S8_s53_1796577128 | app>db     | waypoint   | hold    |     337 |       6 | True       | False              |         438 |
| v31+D>20      | S8_s53_1796577128 | app>onprem | continuity | apply   |       5 |       3 | True       | True               |         138 |
| v31+D>20      | S8_s53_1796577128 | app>onprem | continuity | revert  |     118 |       4 | True       | True               |         100 |
| v31+D>20      | S8_s53_1796577128 | app>onprem | continuity | other   |       4 |       4 | False      | False              |         nan |
| v31+D>20      | S8_s53_1796577128 | app>onprem | continuity | other   |       4 |       4 | False      | False              |         nan |
| v31+D>20      | S8_s53_1796577128 | app>onprem | waypoint   | hold    |     338 |       4 | True       | False              |         138 |
| v31+D>20      | S8_s54_1796579771 | app>db     | continuity | revert  |     109 |       6 | True       | True               |          98 |
| v31+D>20      | S8_s54_1796579771 | app>db     | continuity | other   |       4 |       6 | False      | False              |         nan |
| v31+D>20      | S8_s54_1796579771 | app>db     | continuity | other   |       4 |       6 | False      | False              |         nan |
| v31+D>20      | S8_s54_1796579771 | app>db     | waypoint   | hold    |     504 |       6 | True       | False              |         602 |
| v31+D>20      | S8_s54_1796579771 | app>onprem | continuity | apply   |       2 |       4 | True       | True               |         122 |
| v31+D>20      | S8_s54_1796579771 | app>onprem | continuity | revert  |     118 |       4 | True       | True               |          98 |
| v31+D>20      | S8_s54_1796579771 | app>onprem | continuity | other   |       4 |       4 | False      | False              |         nan |
| v31+D>20      | S8_s54_1796579771 | app>onprem | continuity | other   |       4 |       4 | False      | False              |         nan |
| v31+D>20      | S8_s54_1796579771 | app>onprem | waypoint   | hold    |     503 |       4 | True       | False              |         121 |
| v31+D>20      | S8_s55_1796582356 | app>db     | continuity | revert  |     108 |       6 | True       | True               |          95 |
| v31+D>20      | S8_s55_1796582356 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31+D>20      | S8_s55_1796582356 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31+D>20      | S8_s55_1796582356 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31+D>20      | S8_s55_1796582356 | app>db     | waypoint   | hold    |     300 |       6 | True       | False              |         395 |
| v31+D>20      | S8_s55_1796582356 | app>onprem | continuity | apply   |       4 |       4 | True       | True               |          95 |
| v31+D>20      | S8_s55_1796582356 | app>onprem | continuity | revert  |     117 |       4 | True       | True               |          95 |
| v31+D>20      | S8_s55_1796582356 | app>onprem | continuity | other   |       4 |       4 | False      | False              |         nan |
| v31+D>20      | S8_s55_1796582356 | app>onprem | continuity | other   |       4 |       4 | False      | False              |         nan |
| v31+D>20      | S8_s55_1796582356 | app>onprem | continuity | other   |       4 |       4 | False      | False              |         nan |
| v31+D>20      | S8_s55_1796582356 | app>onprem | waypoint   | hold    |     298 |       4 | True       | False              |          91 |
| v31+rate>0.05 | S8_s51_1796566593 | app>db     | continuity | apply   |       1 |       5 | True       | True               |         138 |
| v31+rate>0.05 | S8_s51_1796566593 | app>db     | continuity | revert  |     107 |       6 | True       | True               |         136 |
| v31+rate>0.05 | S8_s51_1796566593 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31+rate>0.05 | S8_s51_1796566593 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31+rate>0.05 | S8_s51_1796566593 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31+rate>0.05 | S8_s51_1796566593 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31+rate>0.05 | S8_s51_1796566593 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31+rate>0.05 | S8_s51_1796566593 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31+rate>0.05 | S8_s51_1796566593 | app>db     | waypoint   | hold    |     301 |       6 | True       | False              |         137 |
| v31+rate>0.05 | S8_s51_1796566593 | app>onprem | continuity | apply   |       3 |       4 | True       | True               |         138 |
| v31+rate>0.05 | S8_s51_1796566593 | app>onprem | continuity | revert  |     116 |       4 | True       | True               |         136 |
| v31+rate>0.05 | S8_s51_1796566593 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v31+rate>0.05 | S8_s51_1796566593 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v31+rate>0.05 | S8_s51_1796566593 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v31+rate>0.05 | S8_s51_1796566593 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v31+rate>0.05 | S8_s51_1796566593 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v31+rate>0.05 | S8_s51_1796566593 | app>onprem | waypoint   | hold    |     301 |       4 | True       | False              |         135 |
| v31+rate>0.05 | S8_s52_1796571741 | app>db     | continuity | revert  |     106 |       6 | True       | True               |         130 |
| v31+rate>0.05 | S8_s52_1796571741 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31+rate>0.05 | S8_s52_1796571741 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31+rate>0.05 | S8_s52_1796571741 | app>db     | waypoint   | hold    |     348 |       6 | True       | False              |         477 |
| v31+rate>0.05 | S8_s52_1796571741 | app>onprem | continuity | apply   |       2 |       4 | True       | True               |         117 |
| v31+rate>0.05 | S8_s52_1796571741 | app>onprem | continuity | revert  |     115 |       4 | True       | True               |         129 |
| v31+rate>0.05 | S8_s52_1796571741 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v31+rate>0.05 | S8_s52_1796571741 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v31+rate>0.05 | S8_s52_1796571741 | app>onprem | waypoint   | hold    |     345 |       4 | True       | False              |         114 |
| v31+rate>0.05 | S8_s53_1796577128 | app>db     | continuity | revert  |     105 |       6 | True       | True               |         101 |
| v31+rate>0.05 | S8_s53_1796577128 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31+rate>0.05 | S8_s53_1796577128 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31+rate>0.05 | S8_s53_1796577128 | app>db     | waypoint   | hold    |     337 |       6 | True       | False              |         438 |
| v31+rate>0.05 | S8_s53_1796577128 | app>onprem | continuity | apply   |       5 |       3 | True       | True               |         138 |
| v31+rate>0.05 | S8_s53_1796577128 | app>onprem | continuity | revert  |     118 |       4 | True       | True               |         100 |
| v31+rate>0.05 | S8_s53_1796577128 | app>onprem | continuity | other   |       4 |       4 | False      | False              |         nan |
| v31+rate>0.05 | S8_s53_1796577128 | app>onprem | continuity | other   |       4 |       4 | False      | False              |         nan |
| v31+rate>0.05 | S8_s53_1796577128 | app>onprem | waypoint   | hold    |     338 |       4 | True       | False              |         138 |
| v31+rate>0.05 | S8_s54_1796579771 | app>db     | continuity | revert  |     109 |       6 | True       | True               |          98 |
| v31+rate>0.05 | S8_s54_1796579771 | app>db     | continuity | other   |       4 |       6 | False      | False              |         nan |
| v31+rate>0.05 | S8_s54_1796579771 | app>db     | continuity | other   |       4 |       6 | False      | False              |         nan |
| v31+rate>0.05 | S8_s54_1796579771 | app>db     | waypoint   | hold    |     504 |       6 | True       | False              |         602 |
| v31+rate>0.05 | S8_s54_1796579771 | app>onprem | continuity | apply   |       2 |       4 | True       | True               |         122 |
| v31+rate>0.05 | S8_s54_1796579771 | app>onprem | continuity | revert  |     118 |       4 | True       | True               |          98 |
| v31+rate>0.05 | S8_s54_1796579771 | app>onprem | continuity | other   |       4 |       4 | False      | False              |         nan |
| v31+rate>0.05 | S8_s54_1796579771 | app>onprem | continuity | other   |       4 |       4 | False      | False              |         nan |
| v31+rate>0.05 | S8_s54_1796579771 | app>onprem | waypoint   | hold    |     503 |       4 | True       | False              |         121 |
| v31+rate>0.05 | S8_s55_1796582356 | app>db     | continuity | revert  |     108 |       6 | True       | True               |          95 |
| v31+rate>0.05 | S8_s55_1796582356 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31+rate>0.05 | S8_s55_1796582356 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31+rate>0.05 | S8_s55_1796582356 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31+rate>0.05 | S8_s55_1796582356 | app>db     | waypoint   | hold    |     300 |       6 | True       | False              |         395 |
| v31+rate>0.05 | S8_s55_1796582356 | app>onprem | continuity | apply   |       4 |       4 | True       | True               |          95 |
| v31+rate>0.05 | S8_s55_1796582356 | app>onprem | continuity | revert  |     117 |       4 | True       | True               |          95 |
| v31+rate>0.05 | S8_s55_1796582356 | app>onprem | continuity | other   |       4 |       4 | False      | False              |         nan |
| v31+rate>0.05 | S8_s55_1796582356 | app>onprem | continuity | other   |       4 |       4 | False      | False              |         nan |
| v31+rate>0.05 | S8_s55_1796582356 | app>onprem | continuity | other   |       4 |       4 | False      | False              |         nan |
| v31+rate>0.05 | S8_s55_1796582356 | app>onprem | waypoint   | hold    |     298 |       4 | True       | False              |          91 |
