# InspectGuard evaluation protocol v2 (pre-specified 2026-11-27, before the held-out runs)

This protocol was written after the technical review of draft 1 and before any run described in Sec. 4.
It fixes the detector, the ground truth, the metrics and the exclusion rules. Later deviations go in Sec. 7, with dates.

## 1. Questions
- **Q1, waypoint integrity:** does traffic of a must-inspect pair traverse an inspection appliance?
- **Q2, stateful continuity:** does inspection keep session state, or do asymmetry or failover break it?
- **Q3:** how fast is a violation detected online, using only telemetry available at decision time?
- **Q4:** how many false alarms occur under benign operational events, and what is the smallest detectable partial bypass?

## 2. Detector (frozen)
Causal processing (`pipeline/causal.py`): 60-s windows; decision time is window end + 90 s; flow-log records are used only once
ingested; firewall events and counters are used only up to the decision time. Flow-log sessions are matched one-to-one to
firewall NEW events within ±30 s. Rejected flows are excluded.

Signals per (window, pair):
- **Coverage** C, corrected for firewall-log completeness κ = logged new forwarded sessions / unique new connections counted by
  the appliance (`conn_new` counter, first packet of each connection). If κ < 0.5 or counters are missing, the window is **degraded**.
- **Reply-bypass fraction** H′: matched sessions whose reply reached the app (flow log) but never the firewall.
- **Pair invalid drops** D: the per-pair `inv_<pair>` counters.
- **Share shift** S: change in the fraction of sessions on the standby appliance.

Rule (`causal.rule_v2`):
- **waypoint alert:** C̃ < 0.95
- **continuity alert:** D > 100 ∨ H′ > 0.2 ∨ (S > 0.3 ∧ D > 20)
- **alert:** waypoint ∨ continuity

A failover without state-loss evidence (S > 0.3, D ≤ 20) is reported as an informational event, not an alert.
The v1 rule (B4) and the coverage-only rule are reported alongside it, unchanged.

## 3. Ground truth (independent of detector inputs)
Packet captures that the detector never reads:
- **Firewalls:** SYN, SYN-ACK and RST headers, plus PSH segments on port 5432, captured on NVA1 and NVA2 with `tcpdump`
  (separate from conntrack) in both directions. These show which appliance received each packet and whether it forwarded it.
- **Endpoints:** SYN and SYN-ACK headers with IP TTL on the app, db and on-prem VMs. Each forwarding appliance decrements TTL
  by one; this is reported as a cross-check.

A connection **violates waypoint** if its SYN or SYN-ACK reaches the endpoint without any appliance having seen it.

A connection **violates continuity** if an appliance receives a packet of it but never forwards it. This covers the SYN-ACK of a
connection whose SYN went through the other appliance, and a mid-session segment of a session that started on the other
appliance. A session that moves to an appliance that keeps forwarding it (synchronized failover) violates neither property.

An **episode** is a maximal interval of violating connections, merging gaps of at most 60 s, with at least 3 violating
connections so that stray retransmissions do not create episodes. Onset is the first violating connection. The OCI audit log is
kept as a secondary, control-plane reference only.

## 4. Held-out runs (OCI, same topology; 30 min each unless noted)
| Batch | Scenario | Runs |
|---|---|---|
| A | S1–S5 with packet-level ground truth | 5 each = 25 |
| B | S6 partial bypass: 5%, 10%, 25%, 50% of db sessions routed around the firewall | 3 each = 12 |
| C | N1 failover with conntrackd state sync; N2 db application outage; N3 VPN outage; N4 policy denies + bursts + idle periods | 3 each = 12 |
| D | Long benign run, 24 h | 1 |

A run is **discarded** if its injection lands more than 120 s late, a collector or capture is missing, or the runner reports an
error. Every attempt, including discarded ones, is listed in `runs_manifest.csv`.

## 5. Metrics
- Episode detection rate, with Clopper-Pearson 95% CI.
- Measured latency, from ground-truth onset to decision time: median and maximum.
- Window-level precision, recall and F1, with run-level bootstrap 95% CI. Also reported without the guard band.
- False alarms per hour on benign runs and benign events, with Poisson 95% CI.
- Minimum detectable partial-bypass fraction.
- Per-property attribution: waypoint vs continuity.
- Signal ablation.
- ML (XGBoost) without route-event features, evaluated leave-one-seed-out and leave-one-scenario-out, as a secondary analysis.

## 6. Pre-stated expectations
- With C̃ < 0.95, partial bypass of 5% or less is not expected to be detected; 10% or more should be.
- N1 (synchronized failover) should produce informational events but no alerts. N2 and N3 should produce no alerts.
- N4 policy denies are counted as inspected via the firewall's deny log; bursts and idle periods should not alert.

## 7. Deviations from the original plan (PASS_CRITERIA.md) and from this protocol
- 2026-11-27, protocol v2.1, before any held-out run was analysed: the development stress test (on the 42 v1 runs) showed two
  weaknesses of the v2 rule. (a) With combined flow-log and firewall-log loss, sampling noise alone pushed corrected coverage
  below the fixed 0.95 threshold, giving 12 false alarms per hour. (b) Lost reply events made sessions look half-open, giving
  32-60 false alarms per hour. Amended rule (`causal.rule_v21`): waypoint alerts when the 99% one-sided Wilson upper bound of
  corrected coverage is below 0.95; reply-bypass and share-shift evidence each need corroboration by pair drops (D > 20).
  Alerts in degraded windows are reported as "telemetry degraded", not as detections or false alarms. v2 and v2.1 are both
  reported.
- 2026-11-27: setup-validation run S6p50 seed 99 (20 min) is excluded from all results. It exposed an analysis bug (a pair with an all-zero per-pair drop counter fell back to the appliance-wide counter), fixed before any held-out run. Also before any held-out run: conntrackd set to `Systemd on`.
- 2026-11-27 (before any held-out run): Sec. 3 refined to separate state loss from synchronized failover and to require at
  least 3 violating connections per episode; firewall captures extended to port-5432 PSH segments.
- 2026-11-27: The original plan called for 180 emulated-lab runs and 60 cloud runs; 42 cloud runs were completed. The lab runs
  served only for development.
- 2026-11-27: The original expectation that ML would beat the rule in at least four of five scenarios was not met. The rule
  matches or beats ML, and ML is reported as secondary.
- 2026-11-27: Draft-1 results were retrospective (whole-run sessions). They are superseded by the causal processing above.
- 2026-11-27: The v1 rule was hardened after a stress test (completeness correction, 30-s match window). Both versions are reported.
- 2026-11-28, first analysis of Batch A (detector and thresholds unchanged):
  (a) Analysis bug fixed: the window guard band was computed from the audit-log violation intervals of v1, while the window
  labels came from the packet ground truth. The guard band now uses the packet ground truth too. This changes window F1 only;
  episode detection and latency are unaffected. Both S3 window F1 versions are uninformative because its episodes (median 17 s)
  are shorter than half a window; S3 is assessed by episode detection.
  (b) Episodes that end before the observation interval starts are not evaluated: no window covers them. This removes
  10 episodes (S2 and S3, pair app>db, 4 connections each, ending 2-3 s before run start).
  (c) S3 seed 15: the runner reported an error after the run (on-prem capture copy timed out). By Sec. 4 the run is discarded
  and will be repeated; its data was recovered and is reported only as a sensitivity check. Its merged counter file was
  rebuilt from the two per-appliance files with the runner's own merge function.
  (d) S1 seed 11, the first Batch A run, was used as an end-to-end check of the ground-truth parser before the rest of the
  batch ran. Nothing was changed as a result.
  (e) Protocol v2.1 strict reading implemented as `V21s`: alerts in degraded windows are not counted as detections. All
  S2 degraded windows (log completeness median 0.49) occur during asymmetric return; both V21 and V21s are reported.
- 2026-11-28, extension declared before any extension run (detector, ground truth and analysis unchanged): to narrow
  per-scenario confidence intervals (5 runs give a 95% lower bound of only 0.48 at 5/5), the held-out set is extended with
  Batch E: S1-S5 seeds 16-20 (25 runs); Batch B2: S6p05, S6p10, S6p25, S6p50 seeds 14-15 (8 runs); Batch C2: N1-N4 seeds 14-15
  (8 runs). Every extension run is reported with the original batches, pooled and separately; none is dropped on its result.
  Run order is fixed in `oci/queue_v2.ps1`.
- 2026-11-28 18:54: operator error. The queue script was started while Batch B was running (its lock check did not see the
  running batch). It started 1.5 min into the setup of Batch B run S6p10 seed 11, but was given a
  wrong key path, so it could not log in to any host; its only action was setting the (already healthy) routes. S6p10 seed 11
  was checked for gaps: its on-prem ground-truth capture stopped 90 s into the run (the queue's cleanup reached that host),
  so the run is discarded and repeated after the queue. The other 11 Batch B runs have complete captures.
  The queue's S3 seed 15 attempt is discarded (listed in the manifest). The queue now waits for any running runner process
  and checks the key file before starting.
- 2026-11-29 02:36: the queue could not write its log file (inside a synced OneDrive folder); each step's runner was
  terminated within a second of starting, leaving six empty run folders (moved to runs_oci_failed, listed in the manifest).
  No route changes or captures took place. The queue was restarted at 06:42 with its log outside OneDrive.
- 2026-11-29: Batch C runs N3 seeds 11-13 failed at revert: the on-prem VPN restart exceeded the runner's 60-s SSH limit,
  before the run's results were written. The limit for that step is now 240 s; the three runs are repeated at the end
  of the queue (after Batch C2, whose N3 runs use the fixed runner). Planned laptop reboot before Batch D.
- 2026-11-29 15:00: after the planned laptop reboot, VPN tunnel 2 (to 198.51.100.12) did not re-establish: the Oracle end
  answers IKE_SA_INIT with NO_PROPOSAL_CHOSEN although both ends are configured for IKEv2. Tunnel 1 is up with BGP
  established (3 prefixes) and on-prem reachability was confirmed (HTTP 200 from app to 192.168.50.10). Runs from Batch D
  onwards use the single tunnel; the detector does not observe the VPN tunnels, only the hub-spoke routing and appliances.
  Packet captures show that all on-prem traffic used tunnel 1 (vti1) in every Batch A-C run as well, so the data path is
  unchanged.
- 2026-11-29, Batch C result against Sec. 6: the expectation "N1 (synchronized failover) should produce no alerts" was not met.
  Packet ground truth shows each N1 failover and failback breaks 34-84 connections per pair for 9-35 s (12 episodes in
  3 runs). State sync worked on the receiving appliance (0 invalid drops there, vs 80-120 in S3); the drops occur on the
  other appliance during route propagation, when part of the traffic still reaches it. v2.1 alerted on all 12 episodes and
  nowhere else. These alerts are reported as detections of packet-confirmed continuity violations, and also listed
  separately as "alerts during a planned failover" against the original expectation.
- 2026-11-30 20:10-21:44: the on-prem VM stopped answering SSH and the laptop slept for about 75 min; Batch E runs S3-S5 seed 16
  and S1-S5 seed 17 failed at setup (no injection, nothing written beyond setup) and are repeated. S1 and S2 seed 16 completed
  normally before the fault.
- 2026-12-01, analysis finding (no change to detector): the conn_new counter (ct state new ct original packets 1) does not
  exclude retransmitted SYNs of connections whose replies never return through the appliance. In S2 it counted 4,870 for
  2,433 logged connections, lowering log completeness to about 0.49 (degraded). In healthy operation completeness stayed
  >= 0.948 over 24 h. Reported as a limitation.
- 2026-12-01, ledger reconciliation (Draft 2 review P0-06): 20 episodes, not 10, ended before the observation interval and
  were excluded: 10 in Batch A and 10 in Batch E, all 1-s bursts on app>db at the start of S2/S3 runs. Draft 2 reported 10.
- 2026-12-01: Oracle reported a datacenter power issue affecting multiple OCI services in US East (Ashburn) from
  21:31 UTC (reference fd17d8bc). Flow-log delivery and the audit API failed from then on. Batch B2 seed 15
  (S6p05, S6p10, S6p25, S6p50), which overlapped the incident, is discarded; seed 14 (4 runs) completed before it.
  Batch C2 and the v2 reruns are cancelled: the protocol-v3 campaign covers N1-N4 and partial bypass on fresh seeds.
