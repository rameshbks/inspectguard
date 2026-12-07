# Final review F06: prefix-replay causality check (pipeline/prefix_replay.py)

Every detector input stream of a run is cut at time T by its availability time (flow logs: OCI ingestion time;
firewall events: recorded collector arrival; counters and accounting: sample time; deny log: kernel time + 1 s;
flow_spoke: kernel time), the detector is re-run on the cut copy, and every window with decision time <= T is compared
with the full replay (alert, property flags, state, reasons, n, m, N_p, L_p, D_p, established-session counts).
Cut points 600 / 1100 / 1500 s after run start.

| run               | rule   |   T_offset_s | flow_records_kept   |   windows_decided |   windows_differing | identical   |
|:------------------|:-------|-------------:|:--------------------|------------------:|--------------------:|:------------|
| S8_s61_1796611935 | v32    |          600 | 5521/15544          |                16 |                   0 | True        |
| S8_s61_1796611935 | v32    |         1100 | 6237/15544          |                32 |                   0 | True        |
| S8_s61_1796611935 | v32    |         1500 | 10813/15544         |                46 |                   0 | True        |
| C8_s61_1796609291 | v32    |          600 | 6475/16900          |                16 |                   0 | True        |
| C8_s61_1796609291 | v32    |         1100 | 9926/16900          |                32 |                   0 | True        |
| C8_s61_1796609291 | v32    |         1500 | 12201/16900         |                46 |                   0 | True        |
| S1_s31_1796260825 | v31    |          600 | 4123/17398          |                16 |                   0 | True        |
| S1_s31_1796260825 | v31    |         1100 | 9902/17398          |                32 |                   0 | True        |
| S1_s31_1796260825 | v31    |         1500 | 12797/17398         |                46 |                   0 | True        |
| N1_s31_1796279031 | v3     |          600 | 5018/17165          |                16 |                   0 | True        |
| N1_s31_1796279031 | v3     |         1100 | 10012/17165         |                32 |                   0 | True        |
| N1_s31_1796279031 | v3     |         1500 | 13551/17165         |                46 |                   0 | True        |

376 decided windows compared, 0 differ: no verdict uses data that was unavailable at its
decision time. Counter and accounting samples are admitted at their sampling time (receipt not recorded; delay
sensitivity in f04_availability_sensitivity.md and f05_e_delay.md).
