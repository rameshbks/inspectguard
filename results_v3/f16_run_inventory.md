# Draft-5 review F16: run inventory (every distinct run, its purpose and where it is reported)

| campaign | protocol / code | dates (EST) | runs | purpose | in reported metrics |
|---|---|---|---|---|---|
| development | protocol v2 (PROTOCOL_v2.md) | Nov 27 - Dec 1 | 75 | rule design, thresholds, lambda, D>20 threshold (max benign pair drops 8) | no (only the thresholds derived from it) |
| primary evaluation | PROTOCOL_v3, rule v3 frozen (tag v3-frozen) | Dec 2 - Dec 5 | 52 = 51 scenario runs + B0 (12 h) | recall, latency, false alarms, stress replay, ablations | yes (Tables III-V, RQ1-RQ4) |
| diagnostic | none (not scored) | Dec 6 06:42-08:06 | 2 = N1_s41 (failover with kernel-state snapshots) + OVH (overhead ramp) | mechanism of N1, instrumentation overhead | Fig. 2 mechanism text, overhead numbers only |
| S8 exploratory | PROTOCOL_S8 (tag s8-frozen), scoring changed after results (deviation D1) | Dec 6 08:34-14:25 | 8 = 5 S8 + 3 C8, seeds 51-55 | first test of established-session bypass | labelled exploratory |
| S8b confirmation | PROTOCOL_S8b (tag s8b-frozen, pushed 16:30 before the runs) | Dec 6 21:08 - Dec 7 02:45 | 8 = 5 S8 + 3 C8, seeds 61-65 | confirmation of E and drop-only disruption tests | yes (S8 paragraph) |
| accounting overhead | none (not scored) | Dec 7 09:46-10:37 | 1 = OVHACCT (12 phases) | F14: cost of per-connection accounting | overhead sentence only |
| **total distinct runs** | | | **146** | | |

Attempts not counted as runs (MANIFEST.md): N3_s33_1796346078 failed (disk full) and was repeated with the same seed;
S1_s34_1796348147 aborted at start (disk full) and re-run in queue order; N3_s33_1796473355 accidental duplicate start,
killed within 2 min and discarded. No S8 or S8b run was repeated or excluded. Directories heldS / heldST / heldV3 hold
replay copies of the runs above, not additional runs.
