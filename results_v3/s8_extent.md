# PROTOCOL_S8 deviation D1: episode extent for long-lived sessions (declared after the runs)

PROTOCOL_S8 deviation D1 (declared after the runs): episode extent for long-lived sessions.

The frozen ground truth (Sec. 3) dates each W-EST connection at its FIRST unseen data segment, so a bypass that
keeps 6 established sessions uninspected for 5 minutes becomes a ~2-s episode, and every later window of the hold
is labelled benign. Here a connection's violation lasts from its first to its last unseen data segment (same
per-segment test as the frozen code: delivered at an endpoint, no appliance received it within +-1 s), and
episodes are the frozen ones (>= 3 connections per pair, gaps <= 60 s) built over these extents. Continuity at the
revert is taken from kernel invalid-state drops (IG-INV) of established connections, >= 3 per pair.
Windows are relabelled with the frozen guard band; detection uses the frozen matching (an alert window on the same
pair overlapping the episode). Detector outputs are read from the ledgers of pipeline.s8_analysis.

## Episodes (extent definition)

| run               | phase   |   onset_rel_apply |   dur_s | pair       | prop       |       onset |         end |   n |
|:------------------|:--------|------------------:|--------:|:-----------|:-----------|------------:|------------:|----:|
| S8_s51_1796566593 | apply   |               1.7 |     0.6 | app>db     | continuity | 1.79657e+09 | 1.79657e+09 |   5 |
| S8_s51_1796566593 | revert  |             303.2 |   106.6 | app>db     | continuity | 1.79657e+09 | 1.79657e+09 |   6 |
| S8_s51_1796566593 | other   |             516.2 |     0   | app>db     | continuity | 1.79657e+09 | 1.79657e+09 |   5 |
| S8_s51_1796566593 | other   |             639.1 |     0   | app>db     | continuity | 1.79657e+09 | 1.79657e+09 |   5 |
| S8_s51_1796566593 | other   |             762   |     0   | app>db     | continuity | 1.79657e+09 | 1.79657e+09 |   5 |
| S8_s51_1796566593 | other   |             884.9 |     0   | app>db     | continuity | 1.79657e+09 | 1.79657e+09 |   5 |
| S8_s51_1796566593 | other   |            1007.8 |     0   | app>db     | continuity | 1.79657e+09 | 1.79657e+09 |   5 |
| S8_s51_1796566593 | other   |            1130.7 |     0   | app>db     | continuity | 1.79657e+09 | 1.79657e+09 |   5 |
| S8_s51_1796566593 | hold    |               2.5 |   301.1 | app>db     | waypoint   | 1.79657e+09 | 1.79657e+09 |   6 |
| S8_s51_1796566593 | apply   |               1.6 |     3   | app>onprem | continuity | 1.79657e+09 | 1.79657e+09 |   4 |
| S8_s51_1796566593 | revert  |             303.1 |   116.1 | app>onprem | continuity | 1.79657e+09 | 1.79657e+09 |   4 |
| S8_s51_1796566593 | other   |             533.8 |     0   | app>onprem | continuity | 1.79657e+09 | 1.79657e+09 |   4 |
| S8_s51_1796566593 | other   |             656.7 |     0   | app>onprem | continuity | 1.79657e+09 | 1.79657e+09 |   4 |
| S8_s51_1796566593 | other   |             779.6 |     0   | app>onprem | continuity | 1.79657e+09 | 1.79657e+09 |   4 |
| S8_s51_1796566593 | other   |             902.5 |     0   | app>onprem | continuity | 1.79657e+09 | 1.79657e+09 |   4 |
| S8_s51_1796566593 | other   |            1025.3 |     0   | app>onprem | continuity | 1.79657e+09 | 1.79657e+09 |   4 |
| S8_s51_1796566593 | hold    |               4   |   300.7 | app>onprem | waypoint   | 1.79657e+09 | 1.79657e+09 |   4 |
| S8_s52_1796571741 | revert  |             349.1 |   106.1 | app>db     | continuity | 1.79657e+09 | 1.79657e+09 |   6 |
| S8_s52_1796571741 | other   |             561.7 |     0   | app>db     | continuity | 1.79657e+09 | 1.79657e+09 |   5 |
| S8_s52_1796571741 | other   |             684.6 |     0   | app>db     | continuity | 1.79657e+09 | 1.79657e+09 |   5 |
| S8_s52_1796571741 | hold    |               2.1 |   347.6 | app>db     | waypoint   | 1.79657e+09 | 1.79657e+09 |   6 |
| S8_s52_1796571741 | apply   |               2.3 |     2.1 | app>onprem | continuity | 1.79657e+09 | 1.79657e+09 |   4 |
| S8_s52_1796571741 | revert  |             349.9 |   114.8 | app>onprem | continuity | 1.79657e+09 | 1.79657e+09 |   4 |
| S8_s52_1796571741 | other   |             579.3 |     0   | app>onprem | continuity | 1.79657e+09 | 1.79657e+09 |   4 |
| S8_s52_1796571741 | other   |             702.2 |     0   | app>onprem | continuity | 1.79657e+09 | 1.79657e+09 |   4 |
| S8_s52_1796571741 | hold    |               5.5 |   345   | app>onprem | waypoint   | 1.79657e+09 | 1.79657e+09 |   4 |
| S8_s53_1796577128 | revert  |             339.2 |   105.3 | app>db     | continuity | 1.79658e+09 | 1.79658e+09 |   6 |
| S8_s53_1796577128 | other   |             551   |     0   | app>db     | continuity | 1.79658e+09 | 1.79658e+09 |   5 |
| S8_s53_1796577128 | other   |             673.9 |     0   | app>db     | continuity | 1.79658e+09 | 1.79658e+09 |   5 |
| S8_s53_1796577128 | hold    |               2.2 |   337.1 | app>db     | waypoint   | 1.79658e+09 | 1.79658e+09 |   6 |
| S8_s53_1796577128 | apply   |               1.9 |     4.9 | app>onprem | continuity | 1.79658e+09 | 1.79658e+09 |   3 |
| S8_s53_1796577128 | revert  |             339.6 |   118.5 | app>onprem | continuity | 1.79658e+09 | 1.79658e+09 |   4 |
| S8_s53_1796577128 | other   |             568.6 |     4.1 | app>onprem | continuity | 1.79658e+09 | 1.79658e+09 |   4 |
| S8_s53_1796577128 | other   |             691.5 |     4.1 | app>onprem | continuity | 1.79658e+09 | 1.79658e+09 |   4 |
| S8_s53_1796577128 | hold    |               2.2 |   338.2 | app>onprem | waypoint   | 1.79658e+09 | 1.79658e+09 |   4 |
| S8_s54_1796579771 | revert  |             507.1 |   108.5 | app>db     | continuity | 1.79658e+09 | 1.79658e+09 |   6 |
| S8_s54_1796579771 | other   |             718   |     4.1 | app>db     | continuity | 1.79658e+09 | 1.79658e+09 |   6 |
| S8_s54_1796579771 | other   |             840.9 |     4.1 | app>db     | continuity | 1.79658e+09 | 1.79658e+09 |   6 |
| S8_s54_1796579771 | hold    |               2.5 |   504   | app>db     | waypoint   | 1.79658e+09 | 1.79658e+09 |   6 |
| S8_s54_1796579771 | apply   |               2.5 |     1.8 | app>onprem | continuity | 1.79658e+09 | 1.79658e+09 |   4 |
| S8_s54_1796579771 | revert  |             507.2 |   117.8 | app>onprem | continuity | 1.79658e+09 | 1.79658e+09 |   4 |
| S8_s54_1796579771 | other   |             735.6 |     4.1 | app>onprem | continuity | 1.79658e+09 | 1.79658e+09 |   4 |
| S8_s54_1796579771 | other   |             858.5 |     4.1 | app>onprem | continuity | 1.79658e+09 | 1.79658e+09 |   4 |
| S8_s54_1796579771 | hold    |               4.2 |   503.4 | app>onprem | waypoint   | 1.79658e+09 | 1.79658e+09 |   4 |
| S8_s55_1796582356 | revert  |             302.7 |   107.7 | app>db     | continuity | 1.79658e+09 | 1.79658e+09 |   6 |
| S8_s55_1796582356 | other   |             516.8 |     0   | app>db     | continuity | 1.79658e+09 | 1.79658e+09 |   5 |
| S8_s55_1796582356 | other   |             639.7 |     0   | app>db     | continuity | 1.79658e+09 | 1.79658e+09 |   5 |
| S8_s55_1796582356 | other   |             762.6 |     0   | app>db     | continuity | 1.79658e+09 | 1.79658e+09 |   5 |
| S8_s55_1796582356 | hold    |               2.4 |   300.3 | app>db     | waypoint   | 1.79658e+09 | 1.79658e+09 |   6 |
| S8_s55_1796582356 | apply   |               2.4 |     3.8 | app>onprem | continuity | 1.79658e+09 | 1.79658e+09 |   4 |
| S8_s55_1796582356 | revert  |             302.4 |   117.3 | app>onprem | continuity | 1.79658e+09 | 1.79658e+09 |   4 |
| S8_s55_1796582356 | other   |             530.3 |     4.1 | app>onprem | continuity | 1.79658e+09 | 1.79658e+09 |   4 |
| S8_s55_1796582356 | other   |             653.2 |     4.1 | app>onprem | continuity | 1.79658e+09 | 1.79658e+09 |   4 |
| S8_s55_1796582356 | other   |             776.1 |     4.1 | app>onprem | continuity | 1.79658e+09 | 1.79658e+09 |   4 |
| S8_s55_1796582356 | hold    |               6.2 |   297.7 | app>onprem | waypoint   | 1.79658e+09 | 1.79658e+09 |   4 |

## Detection by rule

|                                 |   episodes |   detected |   property_correct |   latency_median_s |   latency_max_s |
|:--------------------------------|-----------:|-----------:|-------------------:|-------------------:|----------------:|
| ('v3', 'continuity', 'apply')   |          6 |          0 |                  0 |              nan   |             nan |
| ('v3', 'continuity', 'other')   |         29 |          0 |                  0 |              nan   |             nan |
| ('v3', 'continuity', 'revert')  |         10 |          2 |                  2 |              133   |             136 |
| ('v3', 'waypoint', 'hold')      |         10 |          2 |                  0 |              457   |             477 |
| ('v31', 'continuity', 'apply')  |          6 |          0 |                  0 |              nan   |             nan |
| ('v31', 'continuity', 'other')  |         29 |          0 |                  0 |              nan   |             nan |
| ('v31', 'continuity', 'revert') |         10 |          2 |                  2 |              133   |             136 |
| ('v31', 'waypoint', 'hold')     |         10 |          2 |                  0 |              457   |             477 |
| ('v32', 'continuity', 'apply')  |          6 |          0 |                  0 |              nan   |             nan |
| ('v32', 'continuity', 'other')  |         29 |          0 |                  0 |              nan   |             nan |
| ('v32', 'continuity', 'revert') |         10 |          4 |                  2 |              112.5 |             136 |
| ('v32', 'waypoint', 'hold')     |         10 |         10 |                 10 |              213   |             242 |

## False alarms (windows benign under D1)

| rule   |   benign_windows |   pair_hours |   false_alarms |   C8_false_alarms |   E_alarms_benign |
|:-------|-----------------:|-------------:|---------------:|------------------:|------------------:|
| v3     |              324 |          5.4 |              0 |                 0 |                 0 |
| v31    |              324 |          5.4 |              0 |                 0 |                 0 |
| v32    |              324 |          5.4 |              0 |                 0 |                 0 |

## Per episode

| rule   | run               | pair       | prop       | phase   |   dur_s |   conns | detected   | property_correct   |   latency_s |
|:-------|:------------------|:-----------|:-----------|:--------|--------:|--------:|:-----------|:-------------------|------------:|
| v3     | S8_s51_1796566593 | app>db     | continuity | apply   |       1 |       5 | False      | False              |         nan |
| v3     | S8_s51_1796566593 | app>db     | continuity | revert  |     107 |       6 | True       | True               |         136 |
| v3     | S8_s51_1796566593 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v3     | S8_s51_1796566593 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v3     | S8_s51_1796566593 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v3     | S8_s51_1796566593 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v3     | S8_s51_1796566593 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v3     | S8_s51_1796566593 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v3     | S8_s51_1796566593 | app>db     | waypoint   | hold    |     301 |       6 | True       | False              |         437 |
| v3     | S8_s51_1796566593 | app>onprem | continuity | apply   |       3 |       4 | False      | False              |         nan |
| v3     | S8_s51_1796566593 | app>onprem | continuity | revert  |     116 |       4 | False      | False              |         nan |
| v3     | S8_s51_1796566593 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v3     | S8_s51_1796566593 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v3     | S8_s51_1796566593 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v3     | S8_s51_1796566593 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v3     | S8_s51_1796566593 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v3     | S8_s51_1796566593 | app>onprem | waypoint   | hold    |     301 |       4 | False      | False              |         nan |
| v3     | S8_s52_1796571741 | app>db     | continuity | revert  |     106 |       6 | True       | True               |         130 |
| v3     | S8_s52_1796571741 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v3     | S8_s52_1796571741 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v3     | S8_s52_1796571741 | app>db     | waypoint   | hold    |     348 |       6 | True       | False              |         477 |
| v3     | S8_s52_1796571741 | app>onprem | continuity | apply   |       2 |       4 | False      | False              |         nan |
| v3     | S8_s52_1796571741 | app>onprem | continuity | revert  |     115 |       4 | False      | False              |         nan |
| v3     | S8_s52_1796571741 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v3     | S8_s52_1796571741 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v3     | S8_s52_1796571741 | app>onprem | waypoint   | hold    |     345 |       4 | False      | False              |         nan |
| v3     | S8_s53_1796577128 | app>db     | continuity | revert  |     105 |       6 | False      | False              |         nan |
| v3     | S8_s53_1796577128 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v3     | S8_s53_1796577128 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v3     | S8_s53_1796577128 | app>db     | waypoint   | hold    |     337 |       6 | False      | False              |         nan |
| v3     | S8_s53_1796577128 | app>onprem | continuity | apply   |       5 |       3 | False      | False              |         nan |
| v3     | S8_s53_1796577128 | app>onprem | continuity | revert  |     118 |       4 | False      | False              |         nan |
| v3     | S8_s53_1796577128 | app>onprem | continuity | other   |       4 |       4 | False      | False              |         nan |
| v3     | S8_s53_1796577128 | app>onprem | continuity | other   |       4 |       4 | False      | False              |         nan |
| v3     | S8_s53_1796577128 | app>onprem | waypoint   | hold    |     338 |       4 | False      | False              |         nan |
| v3     | S8_s54_1796579771 | app>db     | continuity | revert  |     109 |       6 | False      | False              |         nan |
| v3     | S8_s54_1796579771 | app>db     | continuity | other   |       4 |       6 | False      | False              |         nan |
| v3     | S8_s54_1796579771 | app>db     | continuity | other   |       4 |       6 | False      | False              |         nan |
| v3     | S8_s54_1796579771 | app>db     | waypoint   | hold    |     504 |       6 | False      | False              |         nan |
| v3     | S8_s54_1796579771 | app>onprem | continuity | apply   |       2 |       4 | False      | False              |         nan |
| v3     | S8_s54_1796579771 | app>onprem | continuity | revert  |     118 |       4 | False      | False              |         nan |
| v3     | S8_s54_1796579771 | app>onprem | continuity | other   |       4 |       4 | False      | False              |         nan |
| v3     | S8_s54_1796579771 | app>onprem | continuity | other   |       4 |       4 | False      | False              |         nan |
| v3     | S8_s54_1796579771 | app>onprem | waypoint   | hold    |     503 |       4 | False      | False              |         nan |
| v3     | S8_s55_1796582356 | app>db     | continuity | revert  |     108 |       6 | False      | False              |         nan |
| v3     | S8_s55_1796582356 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v3     | S8_s55_1796582356 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v3     | S8_s55_1796582356 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v3     | S8_s55_1796582356 | app>db     | waypoint   | hold    |     300 |       6 | False      | False              |         nan |
| v3     | S8_s55_1796582356 | app>onprem | continuity | apply   |       4 |       4 | False      | False              |         nan |
| v3     | S8_s55_1796582356 | app>onprem | continuity | revert  |     117 |       4 | False      | False              |         nan |
| v3     | S8_s55_1796582356 | app>onprem | continuity | other   |       4 |       4 | False      | False              |         nan |
| v3     | S8_s55_1796582356 | app>onprem | continuity | other   |       4 |       4 | False      | False              |         nan |
| v3     | S8_s55_1796582356 | app>onprem | continuity | other   |       4 |       4 | False      | False              |         nan |
| v3     | S8_s55_1796582356 | app>onprem | waypoint   | hold    |     298 |       4 | False      | False              |         nan |
| v31    | S8_s51_1796566593 | app>db     | continuity | apply   |       1 |       5 | False      | False              |         nan |
| v31    | S8_s51_1796566593 | app>db     | continuity | revert  |     107 |       6 | True       | True               |         136 |
| v31    | S8_s51_1796566593 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31    | S8_s51_1796566593 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31    | S8_s51_1796566593 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31    | S8_s51_1796566593 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31    | S8_s51_1796566593 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31    | S8_s51_1796566593 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31    | S8_s51_1796566593 | app>db     | waypoint   | hold    |     301 |       6 | True       | False              |         437 |
| v31    | S8_s51_1796566593 | app>onprem | continuity | apply   |       3 |       4 | False      | False              |         nan |
| v31    | S8_s51_1796566593 | app>onprem | continuity | revert  |     116 |       4 | False      | False              |         nan |
| v31    | S8_s51_1796566593 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v31    | S8_s51_1796566593 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v31    | S8_s51_1796566593 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v31    | S8_s51_1796566593 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v31    | S8_s51_1796566593 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v31    | S8_s51_1796566593 | app>onprem | waypoint   | hold    |     301 |       4 | False      | False              |         nan |
| v31    | S8_s52_1796571741 | app>db     | continuity | revert  |     106 |       6 | True       | True               |         130 |
| v31    | S8_s52_1796571741 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31    | S8_s52_1796571741 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31    | S8_s52_1796571741 | app>db     | waypoint   | hold    |     348 |       6 | True       | False              |         477 |
| v31    | S8_s52_1796571741 | app>onprem | continuity | apply   |       2 |       4 | False      | False              |         nan |
| v31    | S8_s52_1796571741 | app>onprem | continuity | revert  |     115 |       4 | False      | False              |         nan |
| v31    | S8_s52_1796571741 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v31    | S8_s52_1796571741 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v31    | S8_s52_1796571741 | app>onprem | waypoint   | hold    |     345 |       4 | False      | False              |         nan |
| v31    | S8_s53_1796577128 | app>db     | continuity | revert  |     105 |       6 | False      | False              |         nan |
| v31    | S8_s53_1796577128 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31    | S8_s53_1796577128 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31    | S8_s53_1796577128 | app>db     | waypoint   | hold    |     337 |       6 | False      | False              |         nan |
| v31    | S8_s53_1796577128 | app>onprem | continuity | apply   |       5 |       3 | False      | False              |         nan |
| v31    | S8_s53_1796577128 | app>onprem | continuity | revert  |     118 |       4 | False      | False              |         nan |
| v31    | S8_s53_1796577128 | app>onprem | continuity | other   |       4 |       4 | False      | False              |         nan |
| v31    | S8_s53_1796577128 | app>onprem | continuity | other   |       4 |       4 | False      | False              |         nan |
| v31    | S8_s53_1796577128 | app>onprem | waypoint   | hold    |     338 |       4 | False      | False              |         nan |
| v31    | S8_s54_1796579771 | app>db     | continuity | revert  |     109 |       6 | False      | False              |         nan |
| v31    | S8_s54_1796579771 | app>db     | continuity | other   |       4 |       6 | False      | False              |         nan |
| v31    | S8_s54_1796579771 | app>db     | continuity | other   |       4 |       6 | False      | False              |         nan |
| v31    | S8_s54_1796579771 | app>db     | waypoint   | hold    |     504 |       6 | False      | False              |         nan |
| v31    | S8_s54_1796579771 | app>onprem | continuity | apply   |       2 |       4 | False      | False              |         nan |
| v31    | S8_s54_1796579771 | app>onprem | continuity | revert  |     118 |       4 | False      | False              |         nan |
| v31    | S8_s54_1796579771 | app>onprem | continuity | other   |       4 |       4 | False      | False              |         nan |
| v31    | S8_s54_1796579771 | app>onprem | continuity | other   |       4 |       4 | False      | False              |         nan |
| v31    | S8_s54_1796579771 | app>onprem | waypoint   | hold    |     503 |       4 | False      | False              |         nan |
| v31    | S8_s55_1796582356 | app>db     | continuity | revert  |     108 |       6 | False      | False              |         nan |
| v31    | S8_s55_1796582356 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31    | S8_s55_1796582356 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31    | S8_s55_1796582356 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v31    | S8_s55_1796582356 | app>db     | waypoint   | hold    |     300 |       6 | False      | False              |         nan |
| v31    | S8_s55_1796582356 | app>onprem | continuity | apply   |       4 |       4 | False      | False              |         nan |
| v31    | S8_s55_1796582356 | app>onprem | continuity | revert  |     117 |       4 | False      | False              |         nan |
| v31    | S8_s55_1796582356 | app>onprem | continuity | other   |       4 |       4 | False      | False              |         nan |
| v31    | S8_s55_1796582356 | app>onprem | continuity | other   |       4 |       4 | False      | False              |         nan |
| v31    | S8_s55_1796582356 | app>onprem | continuity | other   |       4 |       4 | False      | False              |         nan |
| v31    | S8_s55_1796582356 | app>onprem | waypoint   | hold    |     298 |       4 | False      | False              |         nan |
| v32    | S8_s51_1796566593 | app>db     | continuity | apply   |       1 |       5 | False      | False              |         nan |
| v32    | S8_s51_1796566593 | app>db     | continuity | revert  |     107 |       6 | True       | True               |         136 |
| v32    | S8_s51_1796566593 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v32    | S8_s51_1796566593 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v32    | S8_s51_1796566593 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v32    | S8_s51_1796566593 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v32    | S8_s51_1796566593 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v32    | S8_s51_1796566593 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v32    | S8_s51_1796566593 | app>db     | waypoint   | hold    |     301 |       6 | True       | True               |         197 |
| v32    | S8_s51_1796566593 | app>onprem | continuity | apply   |       3 |       4 | False      | False              |         nan |
| v32    | S8_s51_1796566593 | app>onprem | continuity | revert  |     116 |       4 | False      | False              |         nan |
| v32    | S8_s51_1796566593 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v32    | S8_s51_1796566593 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v32    | S8_s51_1796566593 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v32    | S8_s51_1796566593 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v32    | S8_s51_1796566593 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v32    | S8_s51_1796566593 | app>onprem | waypoint   | hold    |     301 |       4 | True       | True               |         195 |
| v32    | S8_s52_1796571741 | app>db     | continuity | revert  |     106 |       6 | True       | True               |         130 |
| v32    | S8_s52_1796571741 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v32    | S8_s52_1796571741 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v32    | S8_s52_1796571741 | app>db     | waypoint   | hold    |     348 |       6 | True       | True               |         237 |
| v32    | S8_s52_1796571741 | app>onprem | continuity | apply   |       2 |       4 | False      | False              |         nan |
| v32    | S8_s52_1796571741 | app>onprem | continuity | revert  |     115 |       4 | False      | False              |         nan |
| v32    | S8_s52_1796571741 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v32    | S8_s52_1796571741 | app>onprem | continuity | other   |       0 |       4 | False      | False              |         nan |
| v32    | S8_s52_1796571741 | app>onprem | waypoint   | hold    |     345 |       4 | True       | True               |         234 |
| v32    | S8_s53_1796577128 | app>db     | continuity | revert  |     105 |       6 | False      | False              |         nan |
| v32    | S8_s53_1796577128 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v32    | S8_s53_1796577128 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v32    | S8_s53_1796577128 | app>db     | waypoint   | hold    |     337 |       6 | True       | True               |         198 |
| v32    | S8_s53_1796577128 | app>onprem | continuity | apply   |       5 |       3 | False      | False              |         nan |
| v32    | S8_s53_1796577128 | app>onprem | continuity | revert  |     118 |       4 | False      | False              |         nan |
| v32    | S8_s53_1796577128 | app>onprem | continuity | other   |       4 |       4 | False      | False              |         nan |
| v32    | S8_s53_1796577128 | app>onprem | continuity | other   |       4 |       4 | False      | False              |         nan |
| v32    | S8_s53_1796577128 | app>onprem | waypoint   | hold    |     338 |       4 | True       | True               |         198 |
| v32    | S8_s54_1796579771 | app>db     | continuity | revert  |     109 |       6 | False      | False              |         nan |
| v32    | S8_s54_1796579771 | app>db     | continuity | other   |       4 |       6 | False      | False              |         nan |
| v32    | S8_s54_1796579771 | app>db     | continuity | other   |       4 |       6 | False      | False              |         nan |
| v32    | S8_s54_1796579771 | app>db     | waypoint   | hold    |     504 |       6 | True       | True               |         242 |
| v32    | S8_s54_1796579771 | app>onprem | continuity | apply   |       2 |       4 | False      | False              |         nan |
| v32    | S8_s54_1796579771 | app>onprem | continuity | revert  |     118 |       4 | False      | False              |         nan |
| v32    | S8_s54_1796579771 | app>onprem | continuity | other   |       4 |       4 | False      | False              |         nan |
| v32    | S8_s54_1796579771 | app>onprem | continuity | other   |       4 |       4 | False      | False              |         nan |
| v32    | S8_s54_1796579771 | app>onprem | waypoint   | hold    |     503 |       4 | True       | True               |         241 |
| v32    | S8_s55_1796582356 | app>db     | continuity | revert  |     108 |       6 | True       | False              |          95 |
| v32    | S8_s55_1796582356 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v32    | S8_s55_1796582356 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v32    | S8_s55_1796582356 | app>db     | continuity | other   |       0 |       5 | False      | False              |         nan |
| v32    | S8_s55_1796582356 | app>db     | waypoint   | hold    |     300 |       6 | True       | True               |         215 |
| v32    | S8_s55_1796582356 | app>onprem | continuity | apply   |       4 |       4 | False      | False              |         nan |
| v32    | S8_s55_1796582356 | app>onprem | continuity | revert  |     117 |       4 | True       | False              |          95 |
| v32    | S8_s55_1796582356 | app>onprem | continuity | other   |       4 |       4 | False      | False              |         nan |
| v32    | S8_s55_1796582356 | app>onprem | continuity | other   |       4 |       4 | False      | False              |         nan |
| v32    | S8_s55_1796582356 | app>onprem | continuity | other   |       4 |       4 | False      | False              |         nan |
| v32    | S8_s55_1796582356 | app>onprem | waypoint   | hold    |     298 |       4 | True       | True               |         211 |
