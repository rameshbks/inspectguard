# F08 run-level detection and cluster bootstrap; F19 deadline recall

## Runs with every episode detected (exact Clopper-Pearson, runs independent)

| set                        |   runs |   fully_detected | exact95     |
|:---------------------------|-------:|-----------------:|:------------|
| S1-S5                      |     25 |               25 | 0.863-1.000 |
| all runs with >= 1 episode |     44 |               38 | 0.726-0.948 |

## Episode recall with run-cluster bootstrap (stratified by scenario, B = 10000, seed 20261206)

- generic recall 0.939: episode-level exact 95% CI 0.884-0.973; run-cluster bootstrap 95% CI (0.919, 0.962)
- property-specific recall 0.871: bootstrap 95% CI (0.835, 0.904)

## Deadline recall over ALL included episodes (missed episodes never count)

|   deadline_s |   detected_by_deadline |   of_all |   share_all |   share_S1_S5 |
|-------------:|-----------------------:|---------:|------------:|--------------:|
|           60 |                      0 |      132 |       0     |         0     |
|           90 |                      0 |      132 |       0     |         0     |
|          120 |                     49 |      132 |       0.371 |         0.347 |
|          150 |                    113 |      132 |       0.856 |         0.931 |
|          180 |                    122 |      132 |       0.924 |         1     |
|          240 |                    123 |      132 |       0.932 |         1     |
|          300 |                    124 |      132 |       0.939 |         1     |

Latency of detected episodes (n = 124): median 125 s, p90 147 s, p95 154 s, max 247 s. Latency = decision time (window end + 90 s) minus first violating packet; decisions are computed in causal replay of recorded telemetry, not emitted by a live service.