# PROTOCOL S8: established-session-only bypass (review F17). FROZEN before the first S8/C8 run.

## 1. Question
Does a bypass that carries only sessions established BEFORE it began (no new session crossing) go undetected by the
frozen rule v3, and does the post-campaign established-session test (rule v3.2) detect it without false alarms?

## 2. Scenarios and runs (OCI testbed of the v3 campaign, unchanged appliances and policy)
- **S8** (5 runs, seeds 51-55): the S4 routes (firewall hop removed on both sides, both pairs), written to the app, db
  and VPN-ingress route tables IN PARALLEL (S4/S7 wrote them sequentially ~12 s apart, which broke the sessions).
  From 45 s before the change until 30 s after the revert the workload is in **hold mode**: no new connection of any
  kind (requests, short sessions, bulk transfers, reconnects); only long-lived sessions continue
  (6 to db, 4 to on-prem, one request per ~1.1 s each, read timeout 10 s).
- **C8** (3 runs, seeds 51-53): identical hold period with healthy routes (control for false alarms).
- Order: C8_51, S8_51, C8_52, S8_52, C8_53, S8_53, S8_54, S8_55. 30-min runs, ground-truth captures on all 5 hosts,
  per-connection accounting sampled every 10 s on both appliances (nf_conntrack_acct=1), protocol v3 otherwise.

## 3. Ground truth (unchanged v3 code)
W-EST connections: >= 2 data segments on port 5432 delivered at an endpoint that no appliance received within +-1 s.
Episodes: >= 3 violating connections per pair, merged across gaps <= 60 s (frozen definition).
**Isolation check** (reported per run; an S8 run "isolates" the case only if both hold):
(a) no W-NEW / W-REPLY connection (new session crossing uninspected) between the route change and the revert;
(b) no persist_break logged by the workload between the route change and the revert.

## 4. Detector
- Rule v3 (frozen code) and v3.1: expected to MISS S8 W-EST episodes (no new sessions -> no coverage evidence).
- Rule v3.2 = v3.1 + E: per pair and 60-s window, using flow-log records ingested by the decision time and accounting
  samples taken by it: an established session is one an appliance tracked (ESTABLISHED, counters) before the record
  started; it is *uninspected* if the record shows >= 3 packets over >= 20 s while the summed appliance packet count
  did not increase over the record's interval. A session whose appliance entry is no longer ESTABLISHED is unknown.
  **E alarm: >= 2 uninspected sessions and >= 50% of the pair's established sessions with traffic.**
  Constants (pipeline/causal.py EST_*) are fixed now, from the workload design (1 request/s per session, 10-s
  sampling); they are not tuned on S8/C8 data.

## 5. Metrics
S8: detection of included W-EST episodes by v3, v3.1, v3.2 (any actionable alert overlapping; property W);
latency. C8 and all S8 windows outside episodes: actionable false alarms, E alarms in particular, per pair-hour.
Isolation check (Sec. 3) per S8 run. Session survival: persist_open / persist_break counts during hold.

## 6. Expectations (written before the runs)
- If isolation holds: v3/v3.1 detect 0 of the S8 W-EST episodes; v3.2 detects most (sessions send ~60 packets per
  minute, all through no appliance).
- C8: 0 E alarms. Revert of S8: the bypassed sessions return to an appliance whose TCP window state is stale; strict
  tracking may drop them (continuity episodes at the revert), which v3 can detect.
- If isolation fails (sessions break or new sessions cross), the run is reported as not isolating, as S7 was.

## 7. Deviations
- **D1 (declared 2026-12-06 14:50, after all eight runs were analysed with the frozen code):** episode extent.
  The frozen ground truth dates each W-EST connection at its first unseen data segment, so the hold of 6+4
  long-lived sessions became ~2-s episodes and every later hold window was labelled benign: under the frozen
  scoring every rule detects 0/10 and v3.2's 33 E alarms inside the holds count as false alarms
  (results_v3/s8.md). D1 lets a connection's violation last from its first to its last unseen segment (same
  per-segment test) and adds continuity episodes from kernel invalid-state drops (clusters split at 60-s gaps);
  windows relabelled with the frozen guard band, frozen matching (pipeline/s8_extent.py, results_v3/s8_extent.md).
  Detector code and constants are unchanged; both scorings are reported.

## 8. Results (summary)
- Isolation: 5/5 S8 runs (no W-NEW/W-REPLY in the hold, no persist_break in the hold); C8 hold windows had
  established sessions tracked in every window.
- v3 and v3.1: no coverage alert in any hold (0/10 property-correct), as expected.
- v3.2 (E): 180/210 established-session observations in full-hold windows marked uninspected; 0/120 in C8 holds.
  Under D1: 10/10 hold episodes detected, property-correct, latency median 213 s, max 242 s; 0 false alarms in
  5.4 benign pair-hours (C8 and S8 outside episodes).
- Revert: all 10 long-lived sessions broke 11-13 s after every revert (stale TCP window state; ~200 IG-INV drops
  per run on nva1). Detected 2/10 revert continuity episodes (all rules): the two windows with 108 drops (D>100); the
  other eight had 41-82, and H/S do not apply without handshakes. Small in-flight drop bursts at the change (6 episodes) and
  periodic retransmission drops of the dead sessions after the revert (29) were not detected and caused no break.

