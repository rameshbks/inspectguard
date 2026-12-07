# PROTOCOL S8b: confirmation of the established-session results (review of Draft 4b, F01/F03/F08)

FROZEN before the first S8b run (git tag `s8b-frozen`). The first S8 campaign (seeds 51-55, PROTOCOL_S8.md) is
exploratory for every claim below: its scoring (deviation D1) and the secondary variants were chosen after its
results were seen. S8b results are reported separately and are NOT pooled with S8.

## 1. Questions
Q1 (primary). Does test E of rule v3.2 detect established-session-only bypass (W-EST hold episodes) with the right
property, without false alarms in controls, when scored with the episode-extent ground truth fixed below?
Q2 (secondary). Do drop-only disruption tests detect the session breakage after the route revert (stale TCP state)?
Q3 (descriptive). Do v3 and v3.1 stay silent on hold episodes (no coverage evidence without new sessions)?

## 2. Runs (unchanged testbed, appliances, policy and workload; procedure of PROTOCOL_S8 Sec. 2)
- S8: 5 runs, seeds 61-65. C8: 3 runs, seeds 61-63.
- Order: C8_61, S8_61, C8_62, S8_62, C8_63, S8_63, S8_64, S8_65 (oci/queue_s8b.ps1). 30-min runs, captures on all
  five hosts, per-connection accounting sampled every 10 s, hold mode from 45 s before the change to 30 s after revert.
- Isolation check per S8 run as PROTOCOL_S8 Sec. 3. A non-isolating run is reported and excluded from Q1 denominators.
- A run that fails technically (collector, capture or VPN failure) is repeated once with the next unused seed
  (66, 67 / 64, 65) and the failure is logged in Sec. 7.

## 3. Ground truth and scoring (code at tag s8b-frozen: pipeline/s8_extent.py, pipeline/ground_truth.py)
- W-EST violation of a connection: from its first to its last data segment delivered at an endpoint that no
  appliance received within +-1 s (per-segment test of PROTOCOL_v3; extent rule D1).
- Continuity violation of a connection: a cluster of kernel invalid-state drops (IG-INV) of its 5-tuple; clusters
  split at gaps > 60 s. Phase: "apply" (onset within 30 s of the route change), "revert" (within 30 s of the
  revert), "other".
- Episodes: >= 3 violating connections per pair and property, merged across gaps <= 60 s (frozen definition).
- Windows relabelled with the frozen guard band; an episode is detected by an actionable alert window on the same
  pair overlapping it; property-correct if the alert names the property.
- The frozen first-unseen-segment scoring (pipeline/s8_analysis.py) is reported alongside, unchanged.

## 4. Detector (code at tag s8b-frozen; no constant changes)
- v3, v3.1, v3.2 (E: EST_MIN_PACKETS=3, EST_MIN_DURATION=20 s, EST_MIN_SESSIONS=2, EST_MIN_SHARE=0.5).
- Secondary disruption variants on v3.1 windows (only where continuity evidence is known):
  `v31+D>20`: D_p > 20 (threshold from the development campaign, max benign 8 pair drops);
  `v31+rate>0.05`: D_p / N_p > 0.05 and D_p > 5.

## 5. Metrics
- Q1: property-correct detection of included hold episodes by v3.2 (episode count, exact 95% CI; runs with every
  hold episode detected, exact 95% CI); latency (median, max); actionable false alarms and E alarms in benign
  windows (C8 and S8 outside episodes) per pair-hour with Poisson one-sided 95% upper bound; E session-level marks
  in full-hold windows (S8) and in C8 hold windows.
- Q2: property-correct detection of revert-phase continuity episodes by v3, v3.1, v3.2, v31+D>20, v31+rate>0.05,
  with the same false-alarm metrics for each variant. Apply-phase and other-phase episodes reported descriptively.
- Q3: hold episodes detected by v3 and v3.1.

## 6. Expectations (written before the runs; from the exploratory S8 campaign)
- Q1: v3.2 detects >= 8 of 10 hold episodes with the right property, median latency 180-260 s; 0 E alarms in C8.
- Q2: v3/v3.1/v3.2 detect a minority of revert episodes; v31+D>20 and v31+rate>0.05 detect >= 8 of 10, with
  0 additional false alarms in C8.
- Q3: v3 and v3.1 detect 0 hold episodes with the right property.
- Success criterion for the paper's claim: Q1 lower bound of the exact episode-level 95% CI reported as is; the claim
  is stated as confirmed if >= 8/10 property-correct and 0 E alarms in C8, otherwise reported as not confirmed.

## 7. Deviations
None. All eight runs completed on 2026-12-06/07 (21:08-02:45 EST) in the frozen order with seeds 61-65 / 61-63; no run
was repeated. The analysis was run with the code checked out at tag s8b-frozen (git worktree), unchanged.

## 8. Results (results_v3/s8b.md: frozen first-segment scoring; results_v3/s8b_extent.md: primary scoring)
- Isolation: 5/5 S8 runs (no W-NEW/W-REPLY and no persist_break in the hold).
- Q1 (primary): v3.2 detected 10/10 hold episodes with the right property (exact 95% CI 0.692-1.000); 5/5 runs
  (0.478-1.000); latency median 215 s, max 242 s. False alarms: 0 in 4.62 benign pair-hours (Poisson 95% upper bound
  0.649/h); E alarms in C8: 0. Session level: 190/220 established-session observations in full-hold windows marked
  uninspected; 0/160 in C8 hold windows. Expectation (>= 8/10, 0 E alarms in C8, latency 180-260 s): MET. The claim is
  stated as confirmed.
- Q2 (secondary): revert-phase continuity episodes 10 (all ten sessions broke 11.3-13.4 s after every revert;
  183-198 IG-INV drops per run). v3 / v3.1: 2/10 (0.025-0.556); v3.2: 2/10 property-correct; v31+D>20: 10/10
  (0.692-1.000); v31+rate>0.05: 10/10 (0.692-1.000); 0 false alarms for every variant. Expectation: MET.
  Apply-phase episodes (7, in-flight drops at the change, no session broke): D>20 4/7, rate 7/7, others 0/7.
  Other-phase episodes (46, retransmission drops of the dead sessions): 0 detected by any rule.
- Q3: v3 and v3.1 detected 0/10 hold episodes with the right property (2 hold episodes overlapped by revert
  continuity alerts, property W not named). Expectation: MET.
- Frozen first-segment scoring (reported alongside): every rule 0/10, v3.2's 35 E alarms inside the holds counted as
  false alarms, as in the exploratory campaign.
