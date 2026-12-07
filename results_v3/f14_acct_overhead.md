# F14 overhead of per-connection accounting (OVHACCT_20261207_094623; 2 vCPU / 1 GB E2.1.Micro appliances)

Overhead of per-connection accounting (OVHACCT_* session; oci/overhead_acct.py).

v3 instrumentation on in every phase; accounting toggled (sysctl + 10-s sampler). Two interleaved repetitions per load level; cpu_busy_pct over both vCPUs, mean (min, max) of the repetitions.

## Per phase

| nva   | acct   |   k |   rep |   cpu_busy_pct |   softirq_pct |   mem_avail_mb |   conntrack_max |   acct_entries_median |   sample_duration_s |   acct_bytes_per_min |   client_ops_per_s |
|:------|:-------|----:|------:|---------------:|--------------:|---------------:|----------------:|----------------------:|--------------------:|---------------------:|-------------------:|
| nva1  | off    |   1 |     1 |          12.12 |          0.25 |         703.29 |             685 |                     0 |              nan    |                 0    |               5.12 |
| nva1  | on     |   1 |     1 |          12.4  |          0.18 |         699.62 |             680 |                     6 |                0.02 |              1622.68 |               5.13 |
| nva1  | off    |   4 |     1 |          18.12 |          0.86 |         696.67 |            2764 |                     0 |              nan    |                 0    |              21.94 |
| nva1  | on     |   4 |     1 |          19.05 |          0.99 |         693.9  |            2733 |                    24 |                0.11 |              5693.86 |              21.96 |
| nva1  | off    |   8 |     1 |          21.53 |          1.35 |         692.32 |            3778 |                     0 |              nan    |                 0    |              42.77 |
| nva1  | on     |   8 |     1 |          23.2  |          1.23 |         688.93 |            3851 |                    48 |                0.2  |             11065.1  |              42.76 |
| nva1  | off    |   1 |     2 |          13.63 |          0.25 |         695.7  |            1761 |                     0 |              nan    |                 0    |               5.51 |
| nva1  | on     |   1 |     2 |          12.39 |          0.24 |         695.15 |             744 |                     6 |                0.03 |              1602.43 |               5.5  |
| nva1  | off    |   4 |     2 |          17.29 |          0.82 |         692.77 |            2758 |                     0 |              nan    |                 0    |              21.81 |
| nva1  | on     |   4 |     2 |          18.72 |          0.81 |         691.04 |            2799 |                    24 |                0.1  |              5776.03 |              21.83 |
| nva1  | off    |   8 |     2 |          22.69 |          1.15 |         689.74 |            3826 |                     0 |              nan    |                 0    |              42.44 |
| nva1  | on     |   8 |     2 |          24.01 |          1.14 |         688    |            3874 |                    48 |                0.25 |             10961    |              42.41 |
| nva2  | off    |   1 |     1 |           9.24 |          0.03 |         703.72 |              39 |                     0 |              nan    |                 0    |               5.12 |
| nva2  | on     |   1 |     1 |           9.29 |          0.06 |         701.71 |              41 |                     0 |                0.01 |               201.38 |               5.13 |
| nva2  | off    |   4 |     1 |           9.47 |          0.06 |         702.56 |              41 |                     0 |              nan    |                 0    |              21.94 |
| nva2  | on     |   4 |     1 |           9.41 |          0.08 |         699.74 |              39 |                     0 |                0.01 |               199.95 |              21.96 |
| nva2  | off    |   8 |     1 |           9.35 |          0.02 |         700.56 |              44 |                     0 |              nan    |                 0    |              42.77 |
| nva2  | on     |   8 |     1 |           9.73 |          0.06 |         699.17 |              62 |                     0 |                0.01 |               197.69 |              42.76 |
| nva2  | off    |   1 |     2 |           9.75 |          0.04 |         698.47 |              72 |                     0 |              nan    |                 0    |               5.51 |
| nva2  | on     |   1 |     2 |           9.31 |          0.03 |         698.46 |              47 |                     0 |                0.01 |               200.79 |               5.5  |
| nva2  | off    |   4 |     2 |           9.56 |          0.04 |         700.28 |              49 |                     0 |              nan    |                 0    |              21.81 |
| nva2  | on     |   4 |     2 |           9.57 |          0.06 |         699.66 |              36 |                     0 |                0.01 |               199.91 |              21.83 |
| nva2  | off    |   8 |     2 |           9.85 |          0.07 |         701.34 |              44 |                     0 |              nan    |                 0    |              42.44 |
| nva2  | on     |   8 |     2 |           9.48 |          0.05 |         698.94 |              41 |                     0 |                0.01 |               197.66 |              42.41 |

## Mean by load

| nva   |   k | acct   |   cpu_busy_pct |   cpu_min |   cpu_max |   softirq_pct |   mem_avail_mb |   conntrack_max |   acct_entries |   sample_duration_s |   acct_kb_per_min |   client_ops_per_s |
|:------|----:|:-------|---------------:|----------:|----------:|--------------:|---------------:|----------------:|---------------:|--------------------:|------------------:|-------------------:|
| nva1  |   1 | off    |          12.88 |     12.12 |     13.63 |          0.25 |         699.49 |            1761 |              0 |              nan    |              0    |               5.32 |
| nva1  |   1 | on     |          12.4  |     12.39 |     12.4  |          0.21 |         697.38 |             744 |              6 |                0.03 |              1.57 |               5.31 |
| nva1  |   4 | off    |          17.7  |     17.29 |     18.12 |          0.84 |         694.72 |            2764 |              0 |              nan    |              0    |              21.87 |
| nva1  |   4 | on     |          18.88 |     18.72 |     19.05 |          0.9  |         692.47 |            2799 |             24 |                0.1  |              5.6  |              21.89 |
| nva1  |   8 | off    |          22.11 |     21.53 |     22.69 |          1.25 |         691.03 |            3826 |              0 |              nan    |              0    |              42.6  |
| nva1  |   8 | on     |          23.6  |     23.2  |     24.01 |          1.18 |         688.47 |            3874 |             48 |                0.22 |             10.75 |              42.59 |
| nva2  |   1 | off    |           9.5  |      9.24 |      9.75 |          0.03 |         701.09 |              72 |              0 |              nan    |              0    |               5.32 |
| nva2  |   1 | on     |           9.3  |      9.29 |      9.31 |          0.04 |         700.09 |              47 |              0 |                0.01 |              0.2  |               5.31 |
| nva2  |   4 | off    |           9.51 |      9.47 |      9.56 |          0.05 |         701.42 |              49 |              0 |              nan    |              0    |              21.87 |
| nva2  |   4 | on     |           9.49 |      9.41 |      9.57 |          0.07 |         699.7  |              39 |              0 |                0.01 |              0.2  |              21.89 |
| nva2  |   8 | off    |           9.6  |      9.35 |      9.85 |          0.05 |         700.95 |              44 |              0 |              nan    |              0    |              42.6  |
| nva2  |   8 | on     |           9.61 |      9.48 |      9.73 |          0.06 |         699.05 |              62 |              0 |                0.01 |              0.19 |              42.59 |

## Accounting on minus off

| ('nva', '')   |   ('k', '') |   ('cpu_busy_pct', 'off') |   ('cpu_busy_pct', 'on') |   ('mem_avail_mb', 'off') |   ('mem_avail_mb', 'on') |   ('delta_cpu_points', '') |   ('delta_mem_mb', '') |
|:--------------|------------:|--------------------------:|-------------------------:|--------------------------:|-------------------------:|---------------------------:|-----------------------:|
| nva1          |           1 |                     12.88 |                    12.4  |                    699.49 |                   697.38 |                      -0.48 |                    2.1 |
| nva1          |           4 |                     17.7  |                    18.88 |                    694.72 |                   692.47 |                       1.18 |                    2.2 |
| nva1          |           8 |                     22.11 |                    23.6  |                    691.03 |                   688.47 |                       1.49 |                    2.6 |
| nva2          |           1 |                      9.5  |                     9.3  |                    701.09 |                   700.09 |                      -0.2  |                    1   |
| nva2          |           4 |                      9.51 |                     9.49 |                    701.42 |                   699.7  |                      -0.02 |                    1.7 |
| nva2          |           8 |                      9.6  |                     9.61 |                    700.95 |                   699.05 |                       0.01 |                    1.9 |

## Reading
On the active appliance (nva1), enabling per-connection accounting and sampling it every 10 s cost +1.2 and +1.5 CPU
points (of 2 vCPUs) at 22 and 43 client operations/s; at 5 operations/s the difference (-0.5) is within the spread of
the two repetitions (off: 12.1-13.6). Memory: 2-3 MB less available. Each sample lists the whole conntrack table
(up to 3,900 entries at 8x) in at most 0.22 s (2.2% of one core at a 10-s period) and keeps the 6-48 ESTABLISHED
app-originated entries; the accounting log grows by 11 KB/min at 8x. On the idle standby (nva2) the difference is
<= 0.2 points. Detector side: scoring the eight S8b runs takes about 5 s with or without E (v3.2 vs v3.1, within run-to-run
noise). Not measured: tables with many more long-lived sessions than our workload (listing cost scales with table size).
