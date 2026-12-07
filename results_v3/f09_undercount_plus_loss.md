# Final review F09: counter undercount combined with firewall-log loss (causal stress replay, 51 scenario runs, 5 seeds)

Paired levels (undercount r of the new-connection counter N_p, random loss q of firewall log lines): (2.5%, 5%),
(5%, 10%), (10%, 20%), (20%, 50%), each against the same loss without undercount (r = 0). Undercount scales every
new-connection counter by (1 - r) (IG_COUNTER_SCALE); loss drops firewall events at random per seed. W_correct /
C_correct: property-correct recall; FA_per_h: actionable alerts per benign pair-hour; abstain: share of benign /
violating windows reported degraded.

|   log_loss |   counter_undercount | rule   |   W_recall |   W_correct |   C_correct |   FA_per_h |   benign_abstain |   viol_abstain |
|-----------:|---------------------:|:-------|-----------:|------------:|------------:|-----------:|-----------------:|---------------:|
|       0.05 |                0     | v3     |      0.979 |       0.894 |       0.88  |      0.176 |            0     |          0.001 |
|       0.05 |                0.025 | v3     |      0.987 |       0.902 |       0.88  |      0.377 |            0     |          0.001 |
|       0.1  |                0     | v3     |      0.957 |       0.872 |       0.88  |      0.618 |            0     |          0.001 |
|       0.1  |                0.05  | v3     |      0.996 |       0.911 |       0.88  |      4.09  |            0     |          0.001 |
|       0.2  |                0     | v3     |      0.894 |       0.787 |       0.878 |      0.367 |            0     |          0.002 |
|       0.2  |                0.1   | v3     |      0.996 |       0.911 |       0.878 |      6.035 |            0     |          0.002 |
|       0.5  |                0     | v3     |      0.821 |       0.732 |       0.647 |      0.191 |            0.362 |          0.207 |
|       0.5  |                0.2   | v3     |      0.962 |       0.894 |       0.835 |      3.352 |            0.012 |          0.016 |
|       0.05 |                0     | v31    |      0.983 |       0.894 |       0.882 |      0.111 |            0.013 |          0.005 |
|       0.05 |                0.025 | v31    |      0.991 |       0.902 |       0.882 |      0.171 |            0.013 |          0.005 |
|       0.1  |                0     | v31    |      0.953 |       0.864 |       0.882 |      0.528 |            0.013 |          0.005 |
|       0.1  |                0.05  | v31    |      1     |       0.911 |       0.882 |      3.07  |            0.013 |          0.005 |
|       0.2  |                0     | v31    |      0.898 |       0.787 |       0.882 |      0.347 |            0.013 |          0.006 |
|       0.2  |                0.1   | v31    |      1     |       0.911 |       0.882 |      5.231 |            0.013 |          0.006 |
|       0.5  |                0     | v31    |      0.894 |       0.732 |       0.882 |      0.181 |            0.373 |          0.091 |
|       0.5  |                0.2   | v31    |      0.991 |       0.894 |       0.882 |      2.849 |            0.026 |          0.008 |

Not modelled: loss concentrated on reused 5-tuples or on unmatched events (selective loss, which can hide bypass; paper
RQ3).
