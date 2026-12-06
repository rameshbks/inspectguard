# Headline metrics by implementation version (52-run v3 campaign, same ground truth)

| version | code | detected | property-correct | S1-S5 detected | S1-S5 runs fully detected | false alarms | degraded windows | median / max latency (s) |
|---|---|---|---|---|---|---|---|---|
| v3 as frozen | tag v3-frozen (cf011fa) | 123/132 | 114/132 | 71/72 | 24/25 | 3 | 1 | 125 / 247 |
| v3 pilot-aligned | 2c562a2 + causal grouping 3e93ce9 | 124/132 | 115/132 | 72/72 | 25/25 | 3 | 0 | 125 / 247 |
| v3.1 (replay) | 0c98409 and later | 124/132 | 115/132 | 72/72 | 25/25 | 3 | 0 | 125 / 247 |

Frozen-code misses: S1 app>onprem continuity (the pilot onset window, degraded), N1 app>db continuity (2 s), S6p05 3 W + 2 C, S6p10 2 C.
The pilot alignment (Sec. 8.5) was decided on the two pilot runs only; the S1 episode it recovers is in that pilot run (S1_s31).
