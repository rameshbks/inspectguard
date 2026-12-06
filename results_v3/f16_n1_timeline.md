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
## Live session N1_s41 (2026-12-06) with per-second appliance state snapshots

Failover (route updates at +0.0 s app, +11.3 s db, +22.9 s VPN ingress):
- Before the switch the standby (nva2) held a full replica in its conntrackd **external cache** (~680 entries, tracking the
  active's internal cache), and the commit 2 s before the switch loaded 493 app<->db entries into nva2's **kernel** table.
- All ~395 invalid-state drops in the following 30 s were on the **old** appliance (nva1), from the first route update to
  ~4 s after the last one; nva2 dropped nothing.
- From +4 s, connections created on nva2 are replicated into nva1's external cache (0 -> 20 -> 55 -> ... entries), but the
  external cache is injected into the kernel only by an explicit commit. SYN-ACKs of those connections still reached nva1
  through not-yet-updated route tables and were dropped as invalid.
Failback shows the same pattern with drops on both appliances (the db and ingress tables lag the app table).

Mechanism: synchronization worked; the state of new connections existed on the receiving appliance only in conntrackd's
external cache, not in the kernel table, while non-atomic route updates sent their return packets there. The breakage is
therefore a property of active-backup conntrackd with external cache combined with sequential route-table updates, not of
lost synchronization.
