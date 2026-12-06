# Audit sheet: 10 random episodes (seed 20261206)

For each episode: open the run folder, find the listed 5-tuples in gt_*.log (tcpdump text) and inv_nva*.log, and check the stated facts. Tick or note disagreement.

## 1. S6p05_s33_1796364555  app>db  continuity

- episode: onset 1796365133.225, end 1796365141.070 (7.8 s); detected: False; latency - s
- alert windows (start time, W, C): none
  - `10.0.1.20:49877 -> 10.0.3.20:5432` at 1796365133.225: synack_without_syn: no appliance received the SYN (it went around both); another appliance received a later packet (SYN-ACK or data) and dropped it; kernel IG-INV line for this 5-tuple (SPT/DPT 49877/5432 or reversed) expected within 2 s  [ ]
  - `10.0.1.20:47283 -> 10.0.3.20:8080` at 1796365137.560: synack_without_syn: no appliance received the SYN (it went around both); another appliance received a later packet (SYN-ACK or data) and dropped it; kernel IG-INV line for this 5-tuple (SPT/DPT 47283/8080 or reversed) expected within 2 s  [ ]
  - `10.0.1.20:59289 -> 10.0.3.20:5432` at 1796365140.070: synack_without_syn: no appliance received the SYN (it went around both); another appliance received a later packet (SYN-ACK or data) and dropped it; kernel IG-INV line for this 5-tuple (SPT/DPT 59289/5432 or reversed) expected within 2 s  [ ]

## 2. S5_s33_1796326063  app>db  continuity

- episode: onset 1796326862.829, end 1796326874.415 (11.6 s); detected: True; latency 124.80138087272644 s
- alert windows (start time, W, C): [(1796326838, 1, 1)]
  - `10.0.1.10:34814 -> 10.0.3.10:8080` at 1796326863.052: synack_without_syn: no appliance received the SYN (it went around both); another appliance received a later packet (SYN-ACK or data) and dropped it; kernel IG-INV line for this 5-tuple (SPT/DPT 34814/8080 or reversed) expected within 2 s  [ ]
  - `10.0.1.10:34898 -> 10.0.3.10:8080` at 1796326866.742: synack_without_syn: no appliance received the SYN (it went around both); another appliance received a later packet (SYN-ACK or data) and dropped it; kernel IG-INV line for this 5-tuple (SPT/DPT 34898/8080 or reversed) expected within 2 s  [ ]
  - `10.0.1.10:34946 -> 10.0.3.10:8080` at 1796326867.577: synack_without_syn: no appliance received the SYN (it went around both); another appliance received a later packet (SYN-ACK or data) and dropped it; kernel IG-INV line for this 5-tuple (SPT/DPT 34946/8080 or reversed) expected within 2 s  [ ]

## 3. S6p50_s31_1796299305  app>db  continuity

- episode: onset 1796299856.576, end 1796299869.627 (13.1 s); detected: True; latency 135.41460752487183 s
- alert windows (start time, W, C): [(1796299842, 1, 1)]
  - `10.0.1.20:54247 -> 10.0.3.20:8080` at 1796299858.021: synack_without_syn: no appliance received the SYN (it went around both); another appliance received a later packet (SYN-ACK or data) and dropped it; kernel IG-INV line for this 5-tuple (SPT/DPT 54247/8080 or reversed) expected within 2 s  [ ]
  - `10.0.1.20:55523 -> 10.0.3.20:5432` at 1796299856.576: synack_without_syn: no appliance received the SYN (it went around both); another appliance received a later packet (SYN-ACK or data) and dropped it; kernel IG-INV line for this 5-tuple (SPT/DPT 55523/5432 or reversed) expected within 2 s  [ ]
  - `10.0.1.20:58387 -> 10.0.3.20:8080` at 1796299857.494: synack_without_syn: no appliance received the SYN (it went around both); another appliance received a later packet (SYN-ACK or data) and dropped it; kernel IG-INV line for this 5-tuple (SPT/DPT 58387/8080 or reversed) expected within 2 s  [ ]

## 4. S7_s32_1796307351  app>onprem  waypoint

- episode: onset 1796308846.753, end 1796308869.723 (23.0 s); detected: True; latency 104.83687114715576 s
- alert windows (start time, W, C): [(1796308802, 0, 1), (1796308862, 0, 1)]
  - `10.0.1.10:57322 -> 192.168.50.10:5432` at 1796308852.683: SYN-ACK reached app and no NVA captured it  [ ]
  - `10.0.1.10:57354 -> 192.168.50.10:5432` at 1796308857.745: SYN-ACK reached app and no NVA captured it  [ ]
  - `10.0.1.10:59914 -> 192.168.50.10:5432` at 1796308846.753: SYN-ACK reached app and no NVA captured it  [ ]

## 5. S6p05_s31_1796296693  app>db  waypoint

- episode: onset 1796297265.810, end 1796297699.803 (434.0 s); detected: False; latency - s
- alert windows (start time, W, C): none
  - `10.0.1.20:38607 -> 10.0.3.20:8080` at 1796297404.222: SYN reached the endpoint and no NVA captured it; SYN-ACK reached app and no NVA captured it  [ ]
  - `10.0.1.20:52257 -> 10.0.3.20:5432` at 1796297265.810: SYN reached the endpoint and no NVA captured it  [ ]
  - `10.0.1.20:34619 -> 10.0.3.20:5432` at 1796297266.476: SYN reached the endpoint and no NVA captured it  [ ]

## 6. S2_s34_1796354162  app>onprem  continuity

- episode: onset 1796354997.121, end 1796355458.960 (461.8 s); detected: True; latency 157.02346897125244 s
- alert windows (start time, W, C): [(1796355004, 0, 1), (1796355064, 0, 1), (1796355124, 0, 1), (1796355184, 0, 1), (1796355244, 0, 1), (1796355304, 0, 1), (1796355364, 0, 1), (1796355424, 0, 1)]
  - `10.0.1.10:34444 -> 192.168.50.10:5432` at 1796355196.332: synack_without_syn: appliance nva1 received the SYN; another appliance received a later packet (SYN-ACK or data) and dropped it; kernel IG-INV line for this 5-tuple (SPT/DPT 34444/5432 or reversed) expected within 2 s  [ ]
  - `10.0.1.10:55412 -> 192.168.50.10:5432` at 1796355262.937: synack_without_syn: appliance nva1 received the SYN; another appliance received a later packet (SYN-ACK or data) and dropped it; kernel IG-INV line for this 5-tuple (SPT/DPT 55412/5432 or reversed) expected within 2 s  [ ]
  - `10.0.1.10:36298 -> 192.168.50.10:8080` at 1796355069.319: synack_without_syn: appliance nva1 received the SYN; another appliance received a later packet (SYN-ACK or data) and dropped it; kernel IG-INV line for this 5-tuple (SPT/DPT 36298/8080 or reversed) expected within 2 s  [ ]

## 7. S1_s34_1796351571  app>onprem  continuity

- episode: onset 1796352688.621, end 1796352713.013 (24.4 s); detected: True; latency 107.03134870529176 s
- alert windows (start time, W, C): [(1796352646, 1, 1), (1796352706, 1, 0)]
  - `10.0.1.10:52990 -> 192.168.50.10:8080` at 1796352704.355: synack_without_syn: no appliance received the SYN (it went around both); another appliance received a later packet (SYN-ACK or data) and dropped it; kernel IG-INV line for this 5-tuple (SPT/DPT 52990/8080 or reversed) expected within 2 s  [ ]
  - `10.0.1.10:46310 -> 192.168.50.10:8080` at 1796352689.941: synack_without_syn: no appliance received the SYN (it went around both); another appliance received a later packet (SYN-ACK or data) and dropped it; kernel IG-INV line for this 5-tuple (SPT/DPT 46310/8080 or reversed) expected within 2 s  [ ]
  - `10.0.1.10:46320 -> 192.168.50.10:8080` at 1796352690.492: synack_without_syn: no appliance received the SYN (it went around both); another appliance received a later packet (SYN-ACK or data) and dropped it; kernel IG-INV line for this 5-tuple (SPT/DPT 46320/8080 or reversed) expected within 2 s  [ ]

## 8. S6p25_s31_1796274055  app>db  continuity

- episode: onset 1796275055.678, end 1796275066.929 (11.3 s); detected: True; latency 110.73959970474245 s
- alert windows (start time, W, C): [(1796275016, 1, 0)]
  - `10.0.1.20:37971 -> 10.0.3.20:5432` at 1796275064.440: synack_without_syn: no appliance received the SYN (it went around both); another appliance received a later packet (SYN-ACK or data) and dropped it; kernel IG-INV line for this 5-tuple (SPT/DPT 37971/5432 or reversed) expected within 2 s  [ ]
  - `10.0.1.20:44811 -> 10.0.3.20:8080` at 1796275055.678: synack_without_syn: no appliance received the SYN (it went around both); another appliance received a later packet (SYN-ACK or data) and dropped it; kernel IG-INV line for this 5-tuple (SPT/DPT 44811/8080 or reversed) expected within 2 s  [ ]
  - `10.0.1.20:42369 -> 10.0.3.20:5432` at 1796275055.955: synack_without_syn: no appliance received the SYN (it went around both); another appliance received a later packet (SYN-ACK or data) and dropped it; kernel IG-INV line for this 5-tuple (SPT/DPT 42369/5432 or reversed) expected within 2 s  [ ]

## 9. S6p25_s32_1796334424  app>db  waypoint

- episode: onset 1796335564.048, end 1796335961.496 (397.4 s); detected: True; latency 135.84024834632874 s
- alert windows (start time, W, C): [(1796335550, 1, 1), (1796335610, 1, 0), (1796335670, 1, 0), (1796335730, 1, 0), (1796335790, 1, 0), (1796335850, 1, 0), (1796335910, 1, 1)]
  - `10.0.1.20:38481 -> 10.0.3.20:5432` at 1796334703.837: data segments unseen at NVAs  [ ]
  - `10.0.1.20:37795 -> 10.0.3.20:8080` at 1796335877.721: SYN reached the endpoint and no NVA captured it; SYN-ACK reached app and no NVA captured it  [ ]
  - `10.0.1.20:46199 -> 10.0.3.20:8080` at 1796335720.676: SYN reached the endpoint and no NVA captured it; SYN-ACK reached app and no NVA captured it  [ ]

## 10. S5_s34_1796361907  app>db  waypoint

- episode: onset 1796362790.778, end 1796363316.363 (525.6 s); detected: True; latency 101.80621695518494 s
- alert windows (start time, W, C): [(1796362743, 1, 1), (1796362803, 1, 0), (1796362863, 1, 0), (1796362923, 1, 0), (1796362983, 1, 0), (1796363043, 1, 0), (1796363103, 1, 0), (1796363163, 1, 0), (1796363223, 1, 0), (1796363283, 1, 1)]
  - `10.0.1.10:55642 -> 10.0.3.10:5432` at 1796362019.171: data segments unseen at NVAs  [ ]
  - `10.0.1.10:55664 -> 10.0.3.10:5432` at 1796362019.171: data segments unseen at NVAs  [ ]
  - `10.0.1.10:49696 -> 10.0.3.10:8080` at 1796363117.434: SYN reached the endpoint and no NVA captured it; SYN-ACK reached app and no NVA captured it  [ ]
