# MANIFEST: protocol v3 campaign (F20)

## Dated commits

| when (EST) | commit | what |
|---|---|---|
| 2026-12-01 16:49 | 89b1385 | PROTOCOL_v3.md frozen: rule v3, ground truth v3, run plan, metrics, expectations (before any v3 run) |
| 2026-12-02 13:08 | 1e5c367 | Run order made round-robin after the OCI incident (before any v3 run) |
| 2026-12-02 19:28 | - | First v3 run (pilot S2_s31) |
| 2026-12-02 19:41 | cf011fa | tag v3-frozen = detector/ledger code as run on the campaign |
| 2026-12-02 21:19 | 2c562a2 | Pilot change: completeness numerator aligned to counter-sample interval (Sec. 8.5) |
| 2026-12-03 11:44 | c4d8e07 | Ground truth: on-prem capture clock mapping (Sec. 8.6); S7 finding (8.7) |
| 2026-12-03 21:38 | 97f3ede | Disk-full incident; N3_s33 repeated (8.8) |
| 2026-12-05 07:25 | de715cd | Campaign end; accidental duplicate start discarded (8.9) |
| 2026-12-05 07:38 | 72c4ae3 | Ground truth: local linear clock fit for the 12-h run (8.10) |
| 2026-12-05 17:36 | 3e93ce9 | Causal session grouping fix found by truncation test (8.12) |
| 2026-12-05 20:39 | 0c98409 | Rule v3.1 (post-campaign, replay-evaluated, labelled as such) |
| 2026-12-06 08:34-14:25 | - | S8/C8 runs under PROTOCOL_S8 (frozen, tag s8-frozen); results and deviation D1 in PROTOCOL_S8.md Sec. 7-8 |
| 2026-12-06 16:30 | a976477 (tag s8b-frozen) | PROTOCOL_S8b frozen and pushed to GitHub before any S8b run |
| 2026-12-06 21:08 - 12-07 02:45 | - | S8b runs (8, seeds 61-65 / 61-63); results PROTOCOL_S8b.md Sec. 8 |
| 2026-12-06 15:10 | (this commit) | v3.1 clock-offset diagnostic: sample of up to 60 sessions taken in a deterministic order (was set order, so offsets varied by < 0.4 s between executions); no verdict changed on S8 re-scoring; the 15-s tolerance is unaffected |

## Impact of each post-freeze change on the 52-run results

| implementation | detected | property-correct | false alarms | degraded windows |
|---|---|---|---|---|
| frozen code (tag v3-frozen), current ground truth | 123/132 | 114/132 | 3 | 1 |
| + pilot completeness alignment (8.5) | 124/132 | 115/132 | 3 | 0 |
| + causal session grouping (8.12) | 124/132 | 115/132 | 3 | 0 (identical tables) |
| rule v3.1 (replay) | 124/132 | 115/132 | 3 | 0 |

Ground-truth changes (8.6, 8.10) do not touch the detector. On batch 1 (22 runs) the clock mapping reduced episodes excluded as "outside the observation interval" from 31 to 4 (misplaced on-prem timestamps; most were artifacts that vanish once aligned) and raised included episodes from 55 to 57; on B0 it removed 2 spurious episodes (59 connections).

## Development vs evaluation data

- Development (rule design, thresholds, lambda): protocol-v2 campaign, 75 runs (directories heldA-heldE, B2), Nov 27-Dec 1.
- Evaluation (this paper): 52 protocol-v3 runs below, collected after the freeze. No threshold of v3 was set on them; v3.1 thresholds come from development data (Sec. 8.13).

## Runs

| run | scenario | seed | duration (s) | status |
|---|---|---|---|---|
| B0_s31_1796395633 | B0 | 31 | 43200 | included |
| N1_s31_1796279031 | N1 | 31 | 1800 | included |
| N1_s32_1796309953 | N1 | 32 | 1800 | included |
| N2_s31_1796301897 | N2 | 31 | 1800 | included |
| N3_s31_1796281568 | N3 | 31 | 1800 | included |
| N3_s32_1796312663 | N3 | 32 | 1800 | included |
| N4_s31_1796304713 | N4 | 31 | 1800 | included |
| S1_s31_1796260825 | S1 | 31 | 1800 | included |
| S1_s32_1796284089 | S1 | 32 | 1800 | included |
| S2_s31_1796257733 | S2 | 31 | 1800 | included |
| S2_s32_1796286617 | S2 | 32 | 1800 | included |
| S3_s31_1796263520 | S3 | 31 | 1800 | included |
| S3_s32_1796289141 | S3 | 32 | 1800 | included |
| S4_s31_1796266208 | S4 | 31 | 1800 | included |
| S4_s32_1796291627 | S4 | 32 | 1800 | included |
| S5_s31_1796268934 | S5 | 31 | 1800 | included |
| S5_s32_1796294148 | S5 | 32 | 1800 | included |
| S6p05_s31_1796296693 | S6p05 | 31 | 1800 | included |
| S6p10_s31_1796271514 | S6p10 | 31 | 1800 | included |
| S6p25_s31_1796274055 | S6p25 | 31 | 1800 | included |
| S6p50_s31_1796299305 | S6p50 | 31 | 1800 | included |
| S7_s31_1796276567 | S7 | 31 | 1800 | included |
| S7_s32_1796307351 | S7 | 32 | 1800 | included |
| N1_s33_1796343313 | N1 | 33 | 1800 | included |
| N2_s32_1796374934 | N2 | 32 | 1800 | included |
| N3_s33_1796348878 | N3 | 33 | 1800 | included |
| N4_s32_1796377614 | N4 | 32 | 1800 | included |
| S1_s33_1796315371 | S1 | 33 | 1800 | included |
| S1_s34_1796351571 | S1 | 34 | 1800 | included |
| S1_s35_1796382719 | S1 | 35 | 1800 | included |
| S2_s33_1796317981 | S2 | 33 | 1800 | included |
| S2_s34_1796354162 | S2 | 34 | 1800 | included |
| S3_s33_1796320826 | S3 | 33 | 1800 | included |
| S3_s34_1796356734 | S3 | 34 | 1800 | included |
| S4_s33_1796323479 | S4 | 33 | 1800 | included |
| S4_s34_1796359317 | S4 | 34 | 1800 | included |
| S5_s33_1796326063 | S5 | 33 | 1800 | included |
| S5_s34_1796361907 | S5 | 34 | 1800 | included |
| S6p05_s32_1796328650 | S6p05 | 32 | 1800 | included |
| S6p05_s33_1796364555 | S6p05 | 33 | 1800 | included |
| S6p10_s32_1796331252 | S6p10 | 32 | 1800 | included |
| S6p10_s33_1796367144 | S6p10 | 33 | 1800 | included |
| S6p25_s32_1796334424 | S6p25 | 32 | 1800 | included |
| S6p25_s33_1796369758 | S6p25 | 33 | 1800 | included |
| S6p50_s32_1796337502 | S6p50 | 32 | 1800 | included |
| S6p50_s33_1796372344 | S6p50 | 33 | 1800 | included |
| S7_s33_1796340469 | S7 | 33 | 1800 | included |
| S7_s34_1796380229 | S7 | 34 | 1800 | included |
| S2_s35_1796385292 | S2 | 35 | 1800 | included |
| S3_s35_1796387880 | S3 | 35 | 1800 | included |
| S4_s35_1796390467 | S4 | 35 | 1800 | included |
| S5_s35_1796393044 | S5 | 35 | 1800 | included |
| N3_s33_1796346078 | N3 | 33 | - | failed (disk full), repeated as N3_s33_1796348878 |
| S1_s34_1796348147 | S1 | 34 | - | aborted at start (disk full), re-run in queue order |
| N3_s33_1796473355 | N3 | 33 | - | accidental duplicate start, killed within 2 min, discarded |
| pilot S2_s31, S1_s31 | | | | included (pilot runs are part of the plan; rule unchanged by them) |
