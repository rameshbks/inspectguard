# Closure of the final technical review (2026-12-07, "Final Findings and Recommendations")

The review assessed the PDF only. Items already implemented in the repository are listed with their evidence; items
found in the PDF itself were corrected. Tests: `python3 -m pytest tests` (all pass).

| ID | Pri | Status | Action | Evidence |
|---|---|---|---|---|
| F01 | P0 | closed | Paper defines the rate variant exactly: drops per new connection D_p/max(N_p,1) > 0.05 with D_p > 5 (reduces to D_p > 5 when N_p = 0); D_p > 20 presented first. Tests for zero, positive, missing and reset/unknown denominators. Frozen detector unchanged. | tests/test_review5.py; s8b_extent.md |
| F02 | P0 | closed | Algorithm 1 now lists the v3.1 branch L_p >= 5 and N_p = 0 -> unknown (contradictory counts); ambiguous annotation removed; Eq. 1 text gives the piecewise N_p = 0 case. Missing/reset counters unknown; valid zero with flows uses U from C alone. Branch never occurs in 68 runs: no verdict changes. | causal.rule_v31; tests/test_edge_semantics.py |
| F03 | P0 | closed | Stale "not measured" sentence replaced in RQ4 by the measurement (OCI, same appliances, v3 on, two interleaved 180-s phases per load, CPU points of total 2-vCPU capacity, available memory); limitations point to RQ4. | f14_acct_overhead.md; raw data inspectguard_ovhacct.zip |
| F04 | P0 | closed | v3.1 returns separate coverage / continuity flags, states and reasons; H and S used only when coverage evidence is known (now shown in Algorithm 1); absolute drop count alerts independently; "no new sessions" (v3.2, established sessions active) distinguished from "no traffic". | tests/test_rule_v31.py (18-row table), tests/test_review5.py |
| F11 | P0 | deferred (authors) | Independent execution by a colleague deferred to camera-ready (co-authors unavailable). Clean-environment reproduction from public code + Zenodo archives: all verdicts identical, including S8 and S8b; tag s8b-frozen pushed before the confirmation runs. | f14_reproduction.md; REPRODUCE.md; SHA256SUMS.txt |
| F05 | P1 | closed | Session identity, direction, interval, deduplication and cross-appliance sum specified; reset -> inspected (no alarm), missing / late / expired -> unknown; 50% denominator = sessions with usable evidence (now stated in the paper); affected-share sweep 1-10/10. | f02_e_matrix.md (24 cases) |
| F06 | P1 | closed | Prefix replay: every input stream cut at T by its availability time; 376 decided windows on 4 runs (v3, v3.1, v3.2) identical to the full replay. Accounting/counter receipt not recorded: admitted at sample time, +1..10 s delay changes no verdict. | f06_prefix_replay.md; f05_e_delay.md; tests/test_prefix_replay.py |
| F07 | P1 | closed | Generic detection can credit one alert window to coincident W and C episodes (46 of 438 alert windows); property-correct detection never relies on a shared window. Stated in Metrics. | episodes_ledger.csv, alerts_ledger.csv |
| F08 | P1 | closed | Poisson assumption stated for both bounds; false alarms clustered in 1 of 52 runs (95% CI 0.0005-0.10), stated in RQ2; S8 run-level interval kept as the conservative measure. | paper RQ2 / S8 |
| F09 | P1 | closed (new result) | Combined undercount + log loss replay (4 paired levels, 5 seeds): undercount masks loss and raises false alarms (10% loss + 5% undercount: 0.6 -> 4.1/h; measured 2.5% + 5%: 0.18 -> 0.38/h); recall not reduced. Reported in the paper. | f09_undercount_plus_loss.md |
| F10 | P1 | closed | Validity: snapshots show missing state only in the diagnostic run; missing SYN is consistent with, not proof of, missing state; campaign N1 mechanism inferred. | paper |
| P2 | - | closed | "telemetry a tenant already has" -> tenant-visible telemetry plus firewall instrumentation; v3.1 = per-property abstention; "a an" typo; "implementation is correct" -> agrees with intended counting semantics; missed S1 episode confirmed as disruption; Monte Carlo zero-alert bound per cell at 95%; concurrent route-update requests; conclusion qualified by volume and telemetry; all 21 references checked against publisher records (Batfish SIGCOMM'23 pp. 122-135, CAV'21 LNCS 12760 pp. 851-862, AuditBox authors, AWS page title); single-blind (organizer email), 6 pages, US letter. | paper |

## Final-v2 review (six gaps), 2026-12-07

| ID | Status | Action | Evidence |
|---|---|---|---|
| R01 | closed | Eq. 1 written piecewise (N_p > 0; valid N_p = 0 -> U_W(C, n)); evaluated only with known coverage evidence; missing/reset counters are not valid zeros; contradictory counts unknown in v3.1. | paper; tests/test_edge_semantics.py |
| R02 | closed | Verdict returns {W, K, cov, cont, reasons}; code already outputs coverage_known / continuity_known; tests for cov unknown + cont violation, the reverse, both unknown, both healthy, established-only traffic (reason established_only, not no_traffic). | tests/test_review_v2.py |
| R03 | closed (new finding) | Active / usable / unknown / affected counts and A_E reported; E not applicable with no usable candidate. Finding: the firewall removed bypassed entries ~300 s after the change, after which E abstains; stated in the paper. | r03_e_availability.md; causal.est_active (reporting only) |
| R04 | closed | Prefix replay cuts accounting with every other stream (v3.2 runs identical); accounting admitted at sampling time (receipt not recorded) stated in the paper; +1..10 s delay changes no verdict. | f06_prefix_replay.md, f05_e_delay.md |
| R05 | closed | Ledger: the frozen-code miss is the S1_s31 app>onprem continuity episode; paper now says "a short disruption episode coincident with an S1 bypass"; totals unchanged. | episodes_ledger.csv; f01_versions.md |
| R06 | closed | Abstract: v3.1 "mitigates some of their effects through property-specific abstention"; S8: "one-sided 95% Poisson upper bound"; RQ2: homogeneous Poisson model, limited by clustering. | paper |

## Follow-up gaps G01-G03 (2026-12-07)

| ID | Status | Action |
|---|---|---|
| G01 | closed | A_E reported (r03_e_availability.md: 220 usable of 1,762 candidates in S8b holds); limitations state that E's 50% threshold counts only sessions with usable evidence, so its affected share need not describe all active sessions. |
| G02 | closed | Algorithm 1 computes kappa_p only when coverage evidence is known; a missing or reset counter never becomes a valid zero. Implementation already did this (U undefined with a missing counter; W requires known coverage; D_p > 100 alerts with coverage unknown: tests/test_review_v2.py, tests/test_rule_v31.py). Pseudocode only. |
| G03 | closed | Algorithm 1 returns "no new connections or drops" (not "no traffic"); v3.2: "established only", with E evaluated or unknown without usable evidence; "healthy within the evaluated scope". |
