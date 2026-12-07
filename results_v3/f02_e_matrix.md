# F02 regression matrix of the established-session evidence (synthetic; tests/test_e_matrix.py)

Outcome = (sessions with known evidence, of them uninspected, E alarm). Accounting sampled every 10 s; window [120, 180) s, decision at 270 s, records 125-175 s unless stated.

| case                                                             |   sessions | expected       | actual         | ok   | note                                                                                |
|:-----------------------------------------------------------------|-----------:|:---------------|:---------------|:-----|:------------------------------------------------------------------------------------|
| all inspected                                                    |          6 | (6, 0, False)  | (6, 0, False)  | True | healthy                                                                             |
| full bypass, 6 sessions                                          |          6 | (6, 6, True)   | (6, 6, True)   | True | S8 case                                                                             |
| full bypass, 1 session                                           |          1 | (1, 1, False)  | (1, 1, False)  | True | detection floor: >= 2 sessions needed                                               |
| bypass of 2 of 6 sessions                                        |          6 | (6, 2, False)  | (6, 2, False)  | True | floor: >= 50% of active established sessions                                        |
| bypass of 3 of 6 sessions                                        |          6 | (6, 3, True)   | (6, 3, True)   | True |                                                                                     |
| directional bypass (one direction still inspected)               |          6 | (6, 0, False)  | (6, 0, False)  | True | not detected: orig+reply packets still increase (out of scope of E)                 |
| session closed / expired during record                           |          6 | (0, 0, False)  | (0, 0, False)  | True | unknown, never uninspected                                                          |
| idle session (2 packets)                                         |          6 | (0, 0, False)  | (0, 0, False)  | True | skipped: < 3 packets                                                                |
| short record (15 s)                                              |          6 | (0, 0, False)  | (0, 0, False)  | True | skipped: < 20 s                                                                     |
| record ingested after decision                                   |          6 | (0, 0, False)  | (0, 0, False)  | True | causal: not yet available                                                           |
| accounting samples not yet taken                                 |          6 | (0, 0, False)  | (0, 0, False)  | True | no sample after record end by T: unknown                                            |
| duplicate flow records                                           |          3 | (3, 3, True)   | (3, 3, True)   | True | counted once                                                                        |
| reverse-direction records only                                   |          6 | (0, 0, False)  | (0, 0, False)  | True | only the originating direction is matched to accounting                             |
| never tracked by an appliance                                    |          6 | (0, 0, False)  | (0, 0, False)  | True | no prior state: E cannot apply                                                      |
| counter reset (new incarnation)                                  |          6 | (6, 0, False)  | (6, 0, False)  | True | negative increase counted as inspected (no alarm; conservative)                     |
| migration: old frozen, new appliance creates entry mid-record    |          6 | (6, 6, True)   | (6, 6, True)   | True | LIMITATION: false E possible when sessions move to an appliance without prior entry |
| intermittent bypass (inspected again within the record)          |          6 | (6, 0, False)  | (6, 0, False)  | True | not detected: any appliance increase over the record counts as inspected            |
| affected share 1/10                                              |         10 | (10, 1, False) | (10, 1, False) | True | F09 sweep: alarm iff >= 2 sessions and >= 50% of established sessions               |
| affected share 2/10                                              |         10 | (10, 2, False) | (10, 2, False) | True | F09 sweep: alarm iff >= 2 sessions and >= 50% of established sessions               |
| affected share 3/10                                              |         10 | (10, 3, False) | (10, 3, False) | True | F09 sweep: alarm iff >= 2 sessions and >= 50% of established sessions               |
| affected share 5/10                                              |         10 | (10, 5, True)  | (10, 5, True)  | True | F09 sweep: alarm iff >= 2 sessions and >= 50% of established sessions               |
| affected share 7/10                                              |         10 | (10, 7, True)  | (10, 7, True)  | True | F09 sweep: alarm iff >= 2 sessions and >= 50% of established sessions               |
| affected share 10/10                                             |         10 | (10, 10, True) | (10, 10, True) | True | F09 sweep: alarm iff >= 2 sessions and >= 50% of established sessions               |
| migration: both appliances tracked before record, new one counts |          6 | (6, 0, False)  | (6, 0, False)  | True | sum over appliances                                                                 |

Detection floor of E: an alarm needs >= 2 established sessions on the pair that (i) an appliance tracked before their flow record started, (ii) show >= 3 packets over >= 20 s in the record, and (iii) show no orig+reply packet increase on any appliance over the record; and they must be >= 50% of the pair's established sessions with such evidence. Directional or partial-session bypass, single-session pairs and idle sessions are not detected by E. Migration to an appliance without a prior entry can mark sessions uninspected.
