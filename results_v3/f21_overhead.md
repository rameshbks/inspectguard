# F21 appliance overhead (live session OVH_20261206_072517, 2 vCPU / 1 GB E2.1.Micro appliances)

Phases of 300 s at k parallel copies of the standard workload; "on" = per-pair unique-counter set rules + collectors (conntrack -E, sidecar, counter sampler); "off" = set rules removed and collectors stopped. A per-second state sampler ran in every phase (same cost on and off). cpu_busy_pct is over both vCPUs.

| nva   | mode   |   k |   cpu_busy_pct |   softirq_pct |   collector_core_pct |   mem_avail_mb |   conntrack_max |   set_db_max |   set_onprem_max |   client_ops_per_s |
|:------|:-------|----:|---------------:|--------------:|---------------------:|---------------:|----------------:|-------------:|-----------------:|-------------------:|
| nva1  | on     |   1 |          11.75 |          0.17 |                 0.62 |            683 |             745 |          750 |              255 |                5.4 |
| nva1  | on     |   2 |          14.69 |          0.31 |                 1.12 |            681 |            1376 |         1389 |              532 |               10.7 |
| nva1  | on     |   4 |          19.06 |          0.65 |                 2.01 |            673 |            2735 |         2683 |             1107 |               21.7 |
| nva1  | on     |   8 |          22.84 |          1.09 |                 2.76 |            672 |            4047 |         4166 |             1654 |               43.6 |
| nva1  | off    |   1 |           7.71 |          0.1  |                 0    |            691 |            1407 |         1789 |              763 |                5.4 |
| nva1  | off    |   4 |           9.42 |          0.33 |                 0    |            692 |            2756 |            0 |                0 |               21.7 |
| nva1  | off    |   8 |          11.09 |          0.45 |                 0    |            691 |            3911 |            0 |                0 |               43.6 |
| nva2  | on     |   1 |          10.2  |          0.2  |                 0.09 |            682 |              49 |            0 |                0 |                5.4 |
| nva2  | on     |   2 |          10.19 |          0.18 |                 0.09 |            684 |              49 |            0 |                0 |               10.7 |
| nva2  | on     |   4 |          10.29 |          0.19 |                 0.09 |            683 |              43 |            0 |                0 |               21.7 |
| nva2  | on     |   8 |          10.69 |          0.21 |                 0.09 |            683 |              45 |            0 |                0 |               43.6 |
| nva2  | off    |   1 |           6.88 |          0.1  |                 0    |            690 |              83 |            0 |                0 |                5.4 |
| nva2  | off    |   4 |           6.85 |          0.15 |                 0    |            691 |              40 |            0 |                0 |               21.7 |
| nva2  | off    |   8 |           6.87 |          0.15 |                 0    |            691 |              47 |            0 |                0 |               43.6 |