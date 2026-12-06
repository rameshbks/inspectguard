# F16 N1 (synchronized failover) timeline: route updates vs invalid-state drops

| run           | switch   |   route_updates |   update_span_s |   drops | drops_on                                       |   synack_share |   first_drop_after_first_update_s |   last_drop_after_last_update_s |   drop_span_s |
|:--------------|:---------|----------------:|----------------:|--------:|:-----------------------------------------------|---------------:|----------------------------------:|--------------------------------:|--------------:|
| N1_s31_179627 | failover |               3 |            24.2 |     447 | {'nva1': np.int64(447)}                        |          0.774 |                               0.7 |                             7.5 |          31.1 |
| N1_s31_179627 | failback |               3 |            25   |     496 | {'nva2': np.int64(396), 'nva1': np.int64(100)} |          0.798 |                               0.9 |                             5.8 |          29.9 |
| N1_s32_179630 | failover |               3 |            31.2 |     558 | {'nva1': np.int64(558)}                        |          0.833 |                               1.2 |                             3.6 |          33.7 |
| N1_s32_179630 | failback |               3 |            31.8 |     561 | {'nva2': np.int64(453), 'nva1': np.int64(108)} |          0.807 |                               0.6 |                             5.7 |          36.9 |
| N1_s33_179634 | failover |               3 |            45.1 |     746 | {'nva1': np.int64(746)}                        |          0.869 |                               1.3 |                             6.5 |          50.2 |
| N1_s33_179634 | failback |               3 |            45.7 |     819 | {'nva2': np.int64(655), 'nva1': np.int64(164)} |          0.8   |                               0.6 |                             7   |          52.2 |

Reading: each switch updates three route tables (app, db, VPN ingress) one at a time through the OCI API, ~12 s apart. While they disagree, a connection's SYN and its SYN-ACK traverse different appliances. Drops are counted from the kernel invalid-state log of each appliance (flags as logged).
Not available in this data: conntrackd replication timing and per-appliance state-table snapshots (collected in the targeted live session).