# InspectGuard evaluation protocol v3 (pre-specified 2026-12-01, before any v3 run)

Written after the Draft 2 co-author review (Draft 3 technical rework specification, 1 Dec 2026). It fixes the detector,
ground truth, run plan, metrics, exclusion rules and expectations for a FRESH validation campaign. The 71 protocol-v2
held-out runs informed these changes, so for v3 they are development data; they are reported as such, never as v3
validation. Deviations go in Sec. 8, with dates.

## 1. Changes from v2.1 and why
| Item | v2.1 | v3 | Review item |
|---|---|---|---|
| Connection counter | appliance-wide `conn_new`; counts retransmitted SYNs | per-pair `cn_<pair>`: an nftables dynamic set of 5-tuples (3-min timeout) counts each new connection once, forwarded or denied | P0-01 |
| Completeness | κ over all pairs | κ_p = L_p / N_p per pair (logged connections of the pair / unique counted connections) | P0-01 |
| Waypoint bound | Wilson(C̃, n) | Wilson(C, n)/κ_p + z·C̃·sqrt((1−κ_p)/(κ_p N_p)) | P0-02 |
| Verdict | alert / no alert (+ degraded flag) | explicit state per window and pair: no_traffic, healthy, violation, degraded | P0-02 |
| Continuity ground truth | ingress without egress | ingress without egress AND a kernel invalid-state drop record (IG-INV) for that connection on that appliance within ±2 s; unconfirmed drops reported separately | P0-03 |
| Waypoint ground truth | SYN / SYN-ACK delivered without any appliance | also: port-5432 data segments delivered to an endpoint that no appliance received within ±1 s (established sessions) | P0-04 |
| Timing evidence | kernel timestamps | collector arrival time recorded for every firewall event; capture drop statistics recorded | P0-05, P0-03 |

Unchanged: 60-s windows, decision time = window end + 90 s (λ = 90 s was fixed from DEVELOPMENT data, draft 1: OCI flow-log
delivery median 51 s, p95 83 s, over 1.24 M records; the v2 held-out runs later confirmed median 51 s, p95 83 s, p99 93 s),
matching tolerance ±30 s, the continuity rule of v2.1, the episode definition (≥3 violating connections, merged across
gaps ≤60 s), and the 0.95 coverage threshold.

## 2. Detector v3 (frozen; `pipeline/causal.py`: `build`, `waypoint_upper_v3`, `rule_v3`)
Per pair p and window w, with telemetry available at decision time t_w:
- n = flow sessions of p starting in w (accepted records only), m = those matched one-to-one to a firewall NEW or deny event.
- C = m/n; L_p = logged forwarded-or-denied NEW events of p in w; N_p = increase of `cn_<p>` over w; κ_p = min(1, L_p/N_p)
  (κ_p = 1 if N_p = 0); C̃ = C/κ_p.
- Waypoint test: n > 0 and UB < 0.95, UB = Wilson_upper(C, n; z = 2.326)/κ_p + 2.326·C̃·sqrt((1−κ_p)/(κ_p·N_p)).
- Continuity test: D > 100, or (H′ > 0.2 and D > 20), or (S > 0.3 and D > 20); the H′ and S terms only when κ_p ≥ 0.5.
- State: **degraded** if `cn_<p>` or the pair drop counter is missing, or κ_p < 0.5; else **violation** if a test fires;
  else **no_traffic** if n = 0 and D = 0; else **healthy**. An alert in a degraded window is shown to the operator as
  "telemetry degraded" and counted neither as a detection nor as a false alarm; degraded exposure is reported.

Scope: IPv4 TCP sessions originated in a policy zone; the waypoint test checks sessions that START in a window. It is not
expected to see an already-established session that is later rerouted while no new sessions start (S7, Sec. 4).

## 3. Ground truth (never a detector input; `pipeline/ground_truth.py`)
Captures (tcpdump): both NVAs record SYN, SYN-ACK, RST and port-5432 PSH segments in both directions; app, db and on-prem record
SYN/SYN-ACK headers with TTL and (new) port-5432 PSH segments. NVAs also log every invalid-state drop of a policy pair to the
kernel log (IG-INV, rate limit 500/s); the detector reads only the drop counters, never this log.
- Waypoint violation: a SYN or SYN-ACK delivered with no appliance having seen it, or ≥2 data segments of a connection
  delivered to an endpoint with no appliance receiving them within ±1 s.
- Continuity violation (confirmed): an appliance received a packet of the connection and did not forward it, AND its kernel
  logged an invalid-state drop of that connection within ±2 s. Received-not-forwarded without that record = unconfirmed,
  reported separately (counts and episodes), not used as ground truth.
- Episode: ≥3 violating connections on a pair, merged across gaps ≤60 s. Episodes outside the observation interval are
  excluded and listed.
- Reported per run: TTL agreement, capture drop statistics, confirmed/unconfirmed counts.

## 4. Fresh validation runs (seeds 31+; order fixed in `oci/queue_v3.ps1`)
| Step | Scenario | Runs |
|---|---|---|
| 1 | Pilot: S2, S1 (seed 31) | 2 |
| 2–3 | S1–S5, seeds 31–35 (S3–S5 seed 31, then all five for 32–35) | 23 (+2 pilot = 25) |
| 4 | S6 partial bypass 5/10/25/50 %, seeds 31–33 | 12 |
| 5 | S7 established-session bypass (S4 routes while new connections pause), seeds 31–34 | 4 |
| 6 | N1 synchronized failover, N3 VPN outage, seeds 31–33 | 6 |
| 7 | N2 db outage, N4 denies/spike/idle (the idle phase is the healthy persistent-session control), seeds 31–32 | 4 |
| 8 | B0 benign, 12 h | 1 |

Discard and repeat a run if its injection lands >120 s late, a collector or capture is missing, the v3 counters are absent,
or the runner reports an error. Every attempt is listed in the manifest. If time runs out, steps are dropped from the END of
the queue, never selectively, and the omission is reported.

## 5. Metrics (`pipeline/ledger.py --rule v3`, `pipeline/replay3.py`)
- Episode ledger: generic detection (any alert on the pair overlapping the episode) and property-specific detection, with
  exact 95% CIs; attribution confusion matrix; run-level success with exact CIs over runs; latency from onset to decision
  time, detected episodes only, misses listed separately; alerts matching several episodes reported.
- Exposure: total, eligible benign, non-degraded benign, degraded benign and no-traffic pair-hours, and elapsed hours.
  False alarms = alerts in non-degraded eligible benign windows; Poisson 95% upper bound, stating its independence assumption.
- Counter validation: per run and pair, N_p per window against unique SYN 5-tuples seen at NVA ingress in the captures.
- Arrival delay of firewall events (arrival − kernel timestamp) and of flow logs (ingestion − record end).
- Replay on the v3 runs: the v2 stress conditions plus pair-selective loss, and the partial-bypass sensitivity matrix.
  Replay results are labelled as replay.
- Baselines (route checks, coverage-only, v2.1) on identical episodes.

## 6. Expectations stated before the runs (from the development replay; not targets)
- S1–S5: generic episode detection similar to v2.1 on the development runs (144/144 for S1–S5; 170/177 including S6, N1).
- S2: windows should no longer be degraded (development replay with an emulated unique counter: 0 degraded windows).
- Partial bypass, complete logs (replay, share of violating windows alerted; db pair ~250 sessions/min, on-prem ~90):
  5 %: under 5 %; 10 %: about 0.75 (db) and 0.45 (on-prem); 25 % and above: 0.98 or more. Not reliably detected below 10 %.
- Under firewall-log loss the bound widens: 25 % bypass on the db pair is still detected in most windows at 5–20 % loss,
  10 % mostly is not. With half the log lost, about 40–50 % of windows are degraded.
- False alarms: none expected in benign windows (replay: 0 at 0–20 % loss for both pairs and all volumes; at most 3 % of
  windows at 50 % loss and 30 sessions per window).
- S7: expected to be MISSED by the waypoint test (no new sessions); reported as a scope limit.
- N1: continuity episodes expected at failover and failback (as on the development runs).
- N2, N3, N4, B0: no waypoint alerts expected; any alert is reported as a false alarm or explained by ground truth.
- No result is required to be perfect; failures narrow the claims.

## 7. Development replay (before freezing; v2 held-out runs as development data, emulated unique counter)
- Ledger replay of all 71 development runs (`res_ledger_v3replay`): 170/177 episodes, 0 false alarms in 102.3 benign
  pair-hours, 0 degraded windows (v2.1: 108 degraded S2 windows).
- Sensitivity replay on the 6 N2/N4 runs (`res_replay3c/sensitivity.md`): bypass share 0–100 %, volume 100/35/12 %,
  firewall-log loss 0/5/20/50 %. A counter inflated x1.5 (retransmitted SYNs) suppresses detection of 25–50 % bypass
  almost completely, confirming the masking case of review item P0-01; v3's unique counter avoids it.
- Two estimator variants were tried and rejected on this replay before freezing: (a) a delta-method term that treated
  matched and logged counts as independent (far too conservative); (b) a product of per-factor Wilson bounds with each
  factor clipped at 1 (about 2 % false alarms even without loss, because flow-log and firewall time bases differ by up
  to a minute and the clipping removed their mutual compensation). The frozen bound keeps each ratio in its own time base.

## 8. Deviations
- 2026-12-02 13:10, before any v3 run: the OCI Ashburn power incident (Oracle reference fd17d8bc, from 2026-12-01 21:31 UTC)
  stopped VCN flow-log generation for our subnet; at 13:00 on Dec 2 neither the original flow log nor a newly created one
  (`app-flowlogs2`, same subnet, category and capture filter; the original had to be deleted to create it) held any record.
  Because the campaign may have to be shortened, the run ORDER in `oci/queue_v3.ps1` is changed to round-robin (each seed
  round covers S1-S5, S6, S7, N1-N4), so that truncation from the end keeps every scenario. The run SET is unchanged:
  25 S1-S5, 12 S6, 4 S7, 3 N1, 3 N3, 2 N2, 2 N4, one 12-h B0. No v3 run is started until a flow-log check returns records.
- 2026-12-02 19:28: v3 campaign started after the flow-log delivery delay had returned to normal (records of 19:08-19:23:
  median 0.9 min, p95 1.7 min; `oci/check_lag.py`). During recovery the delay had been 98 min (records of 14:00) falling
  to 1 min (records of 18:40). Flow-log source is now `app-flowlogs2` (same subnet, category and capture filter).
  Queue file corrected for a syntax error (duplicate closing bracket) before the first run; content unchanged.

### 8.5 Pilot findings (2026-12-02 21:20 EST; pilot runs S2_s31, S1_s31 only; no other v3 data seen)
1. **Counter validated.** cn_<pair> equals the captured first-handshake SYNs entering the NVAs (set semantics emulated:
   an element expires 3 min after it is added) to within 0.06% per run (S1: 7033 vs 7031 db, 1814 vs 1813 on-prem;
   S2: 7642 vs 7641, 2921 vs 2920); per-window median relative difference 0.5-1.0%. The first version of
   counter_check deduplicated 5-tuples over the whole run and reported a spurious 12% excess: clients reuse
   ephemeral ports within a 30-min run. Corrected before any campaign analysis.
2. **Completeness interval alignment (deviation).** As frozen, L_p counted logged NEW events in [w0, w1) while N_p is
   the increase between the 1-Hz counter samples bracketing the window. At a route-change onset, when only a few
   connections still reach the NVA, a sub-second offset gave kappa_p = 2/5 and one degraded window (S1_s31,
   app>onprem), which hid a 17-s continuity episode. Change: L_p is counted over exactly the sample interval the
   counter increase covers (causal.delta_span). The decision rule, thresholds and estimator are unchanged. Effect on
   the pilot: degraded windows 1 -> 0, benign kappa_p minimum 0.968 -> 0.995, episodes 3/4 -> 4/4. The paper reports
   the frozen-measurement result alongside (ledger with the old alignment is reproducible via git tag v3-frozen).
3. Captures: 0 packets dropped by the kernel on all 10 captures; TTL agreement 1.0; all IG-INV, arrival and gtstats
   files present; 2,916 continuity connections all confirmed by IG-INV log lines.

### 8.6 On-prem capture clock (found 2026-12-03 on batch 1, 22 runs; detector unaffected)
The on-prem VirtualBox VM is not NTP-disciplined: its clock runs 13/12 too fast (fitted rate 0.92308 in every run)
and is stepped between runs, so gt_onprem.log timestamps were 9,000-13,500 s behind app. Ground truth built from
on-prem packets fell outside the observation interval: 31 of 86 episodes in batch 1 were excluded for that reason
(and this is the likely cause of the 20 excluded episodes in the v2 campaign; to be re-checked). Fix
(ground_truth.clock_maps): map each capture host onto the app clock using SYNs seen leaving app and arriving at the
host (rate removed by a robust slope, steps by a running median over +-15 matched SYNs). Residual p95 8-81 ms per
run (PSH matching tolerance is 1 s). OCI hosts agree with app to < 1 ms and are not remapped. The detector never
reads on-prem captures. Batch-1 effect: excluded 31 -> 4 (the 4 are 1-s continuity episodes before t_start),
included 55 -> 57, detected 51/55 -> 53/57. The VM clock is deliberately NOT changed during the campaign.

### 8.7 S7 does not isolate established-session bypass (found on batch 1)
The idle flag pauses only the Poisson request loops. Bulk transfers (port 2222) ignore it, and the S4 route change
breaks the persistent sessions (asymmetric path, invalid-state drops), which then reconnect over the bypass path.
So S7 windows still contain a trickle of NEW bypassing connections, and IG detects S7 from those (7/7 waypoint
episodes) rather than from established-session evidence; only 3 connections per run met the established-session
criterion. S7 is reported as run, with this explanation, and the established-session-only case stays a stated
limitation (it would need a symmetric bypass that keeps sessions alive). The workload is not changed mid-campaign.
All 3 actionable "false alarms" in batch 1 are S7_s31 windows holding bypassed traffic below the episode threshold
(sessions opened inside the episode that kept sending over the bypass path; 1-2 bulk connections per minute);
reported as false alarms under the frozen definition, with this breakdown.

### 8.8 Laptop disk full (2026-12-03 20:28 EST)
C: filled up (run folders held 14 GB) during N3_s33; that run failed writing counters.jsonl, and S1_s34 had just started
when the queue was stopped. Both moved to runs_oci_failed (not analysed). Run data moved to D: (junction kept at
runs_oci). N3_s33 re-run 20:47-21:32 (N3_s33_1796348878); queue resumed at step 10 at 21:32 (S1_s34_1796351571).
The on-prem VM and IPsec tunnel 1 were unaffected (VM up 2 days, tunnel up).

### 8.9 Campaign end (2026-12-04 23:57 EST) and an accidental restart
B0_s31_1796395633 (12 h benign) completed: 512,798 flow-log records. QUEUE DONE at 23:57. On 2026-12-05 ~07:22 the
restart command was accidentally re-issued; it began a duplicate N3_s33 (N3_s33_1796473355) that was killed within
~2 min, moved to runs_oci_failed and not analysed. All collector/capture/traffic processes were then verified stopped
on all 5 hosts; IPsec tunnel 1 up. Final v3 set: 51 scenario runs + 1 B0 run.

### 8.10 Clock mapping revised for the 12-h B0 run (2026-12-05)
Over 12 h the on-prem VM clock also changed its drift rate (around t+8.5 h), which the single-rate correction of
Sec. 8.6 could not follow: 59 B0 connections that the NVA demonstrably forwarded (fw=nva1, normal TTL) were labelled
established-session waypoint violations because on-prem data segments were mis-timed by > 1 s (2 spurious GT
episodes). The map is now a local robust linear fit (+-20 s, >= 31 matched SYNs, outliers > 0.3 s dropped). B0:
59 -> 0 waypoint connections, residual p95 7 ms. All 51 scenario runs re-labelled with the new map: episode totals
unchanged (132 included, 124 detected). Residuals are now reported over matched SYNs within 1 s, plus the fraction of
mismatched SYN pairs (5-tuple reuse; e.g. N3_s33).

### 8.11 Correction to 8.6
The 20 excluded episodes of the v2 campaign are NOT caused by the on-prem clock: all 20 are 1-s app>db continuity
fragments 2-4 s before t_start in S2/S3 runs (the capture start cuts a connection mid-handshake). The 10 excluded
v3 episodes are the same kind. Exclusion is correct in both campaigns.

### 8.12 Causality defect found by the new truncation test, fixed (2026-12-05)
A truncation test on real v3 runs (tests/test_causal_v3.py: S2_s31, N1_s31, N4_s32; cuts at 40/55/70% of the run)
failed: flow-log sessions were grouped from ALL records, so a record ingested after the decision time could merge
two sessions already reported separately (e.g. 74 -> 70 new sessions in one S2 window). Fix: causal.sessions_at()
groups only the records ingested by the decision time. Re-scoring all 52 v3 runs gives byte-identical ledger
tables (124/132, 3 FA, window P 0.992 / R 0.909): the leak never changed a verdict. Replay studies (drop_fn/pre_fn)
still use the offline session view; their results are relative comparisons and are labelled as replay.

### 8.13 Post-campaign rule v3.1 (2026-12-05; evaluated by replay only, never presented as the frozen rule)
Prompted by co-author review (F01, F06, F10, F11, F14, F15). Explicit verdict + reason per pair-window; coverage and
continuity health judged independently; per-appliance log heartbeat; clock-offset check (|offset| > 15 s with
majority support -> coverage unknown); one-sided Clopper-Pearson in place of Wilson in Eq. 1 (Monte Carlo: bound
under-covers in 0.3% instead of 3.9% of 864 cells). Continuity threshold candidate D_p > 20 set from DEVELOPMENT data
only (max benign pair drops 8 in 6,321 v2 windows). On the 52 v3 runs v3.1 gives 124/132, 115/132, 3 FA.

### 8.14 Draft-4 review changes (2026-12-06; detector changes evaluated by replay)
- Availability (F03): firewall events are used only once received by the collector (recorded arrival time; kernel
  time + 1 s where no arrival exists). Rule v3 on the 52 runs: byte-identical alerts and matches.
- v3.1 (F04): flow evidence missing (n = 0 while the appliance counted >= 5 new connections of the pair) -> coverage
  unknown; low_power reason for 0 < n < 30; counter reset -> missing. On the 52 runs: 35 windows (0.8%) are flow-log
  delivery gaps that v3 treated as "no new sessions"; v3.1 results otherwise unchanged (124/132, 3 FA in 63.2 h).
- F05: the counter counts 97.5% of distinct TCP incarnations (5-tuple + ISN; 702,674 vs 720,408); it is
  time-bounded and retransmission-resistant, not unique.
- F02: the 90 data-packet disruptions are the long-lived sessions present at S2/S3/N1 path changes.
