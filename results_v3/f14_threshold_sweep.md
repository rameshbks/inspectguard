# F14/F15 continuity threshold sweep (52 v3 runs, report only; thresholds frozen from development data)

| rule                                        | detected   | continuity_detected   |   false_alarms |   continuity_false_alarms |
|:--------------------------------------------|:-----------|:----------------------|---------------:|--------------------------:|
| D>10                                        | 130/132    | 84/85                 |              3 |                         0 |
| D>10 | (D>20 & (H>.2 | S>.3))  [v3 if 100]  | 130/132    | 84/85                 |              3 |                         0 |
| D>20                                        | 125/132    | 81/85                 |              3 |                         0 |
| D>20 | (D>20 & (H>.2 | S>.3))  [v3 if 100]  | 125/132    | 81/85                 |              3 |                         0 |
| D>50                                        | 124/132    | 80/85                 |              3 |                         0 |
| D>50 | (D>20 & (H>.2 | S>.3))  [v3 if 100]  | 124/132    | 80/85                 |              3 |                         0 |
| D>100                                       | 124/132    | 75/85                 |              3 |                         0 |
| D>100 | (D>20 & (H>.2 | S>.3))  [v3 if 100] | 124/132    | 75/85                 |              3 |                         0 |
| D>200                                       | 114/132    | 46/85                 |              3 |                         0 |
| D>200 | (D>20 & (H>.2 | S>.3))  [v3 if 100] | 124/132    | 54/85                 |              3 |                         0 |
| D/N_p>0.01 & D>5                            | 130/132    | 84/85                 |              9 |                         6 |
| D/N_p>0.05 & D>5                            | 128/132    | 83/85                 |              4 |                         1 |
| D/N_p>0.1 & D>5                             | 125/132    | 81/85                 |              3 |                         0 |
| D/N_p>0.2 & D>5                             | 124/132    | 80/85                 |              3 |                         0 |
| D/N_p>0.5 & D>5                             | 124/132    | 78/85                 |              3 |                         0 |

Pair drops in benign non-degraded windows: quantiles {0.5: 0.0, 0.99: 4.0, 0.999: 6.0, 1.0: 8.0}. Benign windows include policy denies, 4x load spikes, idle periods, a database outage and VPN outages.