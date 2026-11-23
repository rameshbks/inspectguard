# Pass criteria (fixed before the main experiments)

Committed on 2026-11-21, before any Tier A run and before the full Tier B batch. Changing a threshold after
seeing results is not allowed; if a target is missed, the paper reports it and narrows the claim.

## Layer 1 - code
- `python3 -m pytest tests/` passes (parser, matching, labeling, feature hand-calculation, Rego/OPA agreement).
- `opa test policy/intent.rego policy/intent_test.rego` passes.

## Layer 2 - ground truth
- `python3 -m pipeline.verify_ground_truth` passes for every run: >= 95% of labeled violation seconds show a
  changed forwarding path and >= 99% of unlabeled seconds show the healthy path (Tier B).
- Tier A: during the gate run, a manual traceroute during injection confirms the firewall hop is gone.
- Runs that fail are excluded and counted in the paper.

## Layer 3 - experiments
- Tier B: 6 scenarios (S1-S5, B0) x 30 runs; Tier A: 6 scenarios x 10 runs. Every planned cell of the results
  table is filled; no run is dropped silently (failed runs listed in `results/excluded_runs.csv`).
- Splits are by whole run: leave-one-seed-out (RQ1-RQ3) and leave-one-scenario-out (RQ4).
- Windows that partly overlap a violation, and the window right after it ends, are a guard band (label -1),
  excluded from scoring and reported as a count.

## Baselines fixed in advance (added 2026-11-23, before the main Tier A analysis)
- B4 multi-signal rule: coverage < 0.95 OR fw_halfopen_frac > 0.2 OR invalid_drops > 100 per window OR share_shift > 0.3.
  InspectGuard's ML must beat this, not only the single-threshold rule, for the paper to claim value from ML.

## Targets (reported honestly either way)
1. InspectGuard (M2) beats the best baseline on F1 in at least 4 of 5 bypass scenarios, Wilcoxon p < 0.05 on per-run F1.
2. At most 1 false alarm per hour on B0 benign runs in Tier A.
3. Core feature distributions (coverage, fw_halfopen_frac, n_new) do not differ significantly between Tier A
   and Tier B on healthy windows (two-sample KS test, p > 0.05), or the paper reports the difference.

## Layer 4 - claims
- `python3 -m pipeline.evaluate` regenerates every table and figure from raw logs.
- A second person reruns it from README.md on a clean machine and gets the same numbers.
