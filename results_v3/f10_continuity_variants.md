# F10 continuity-rule variants (causal stress replay, 51 scenario runs, 10 seeds)

Each variant keeps v3.1's coverage evidence (W) and replaces the disruption test K by the stated drop threshold (only where continuity evidence is known). C_correct: continuity episodes detected by a continuity alert; FA/h: actionable alerts per benign pair-hour (all causes). Mean over 10 seeds for random conditions.

Note: 1,401 of the 5,100 jobs were computed before the clock-offset sample was made deterministic (2026-12-06); verdicts are unaffected (checked on S8: identical alerts), offsets differ by < 0.4 s.

| condition              | rule          |   C_recall |   C_correct |   W_recall |   FA_per_h |
|:-----------------------|:--------------|-----------:|------------:|-----------:|-----------:|
| none                   | v31           |       0.94 |        0.88 |       0.94 |       0.08 |
| none                   | cov+D>20      |       0.95 |        0.95 |       0.94 |       0.08 |
| none                   | cov+D>50      |       0.94 |        0.94 |       0.94 |       0.08 |
| none                   | cov+D>100     |       0.94 |        0.88 |       0.94 |       0.08 |
| none                   | cov+rate>0.05 |       0.98 |        0.98 |       0.96 |       0.1  |
| fw loss 5%             | v31           |       0.94 |        0.88 |       0.99 |       0.11 |
| fw loss 5%             | cov+D>20      |       0.95 |        0.95 |       0.99 |       0.11 |
| fw loss 5%             | cov+D>50      |       0.94 |        0.94 |       0.99 |       0.11 |
| fw loss 5%             | cov+D>100     |       0.94 |        0.88 |       0.99 |       0.11 |
| fw loss 5%             | cov+rate>0.05 |       0.98 |        0.98 |       0.99 |       0.13 |
| fw loss 20%            | v31           |       0.92 |        0.88 |       0.9  |       0.35 |
| fw loss 20%            | cov+D>20      |       0.95 |        0.95 |       0.94 |       0.35 |
| fw loss 20%            | cov+D>50      |       0.94 |        0.94 |       0.9  |       0.35 |
| fw loss 20%            | cov+D>100     |       0.92 |        0.88 |       0.9  |       0.35 |
| fw loss 20%            | cov+rate>0.05 |       0.98 |        0.98 |       0.96 |       0.37 |
| fw loss 50%            | v31           |       0.91 |        0.88 |       0.89 |       0.16 |
| fw loss 50%            | cov+D>20      |       0.95 |        0.95 |       0.94 |       0.16 |
| fw loss 50%            | cov+D>50      |       0.94 |        0.94 |       0.89 |       0.16 |
| fw loss 50%            | cov+D>100     |       0.91 |        0.88 |       0.89 |       0.16 |
| fw loss 50%            | cov+rate>0.05 |       0.98 |        0.98 |       0.96 |       0.19 |
| burst 2/10 min         | v31           |       0.94 |        0.88 |       0.94 |       0.24 |
| burst 2/10 min         | cov+D>20      |       0.95 |        0.95 |       0.94 |       0.24 |
| burst 2/10 min         | cov+D>50      |       0.94 |        0.94 |       0.94 |       0.24 |
| burst 2/10 min         | cov+D>100     |       0.94 |        0.88 |       0.94 |       0.24 |
| burst 2/10 min         | cov+rate>0.05 |       0.98 |        0.98 |       0.96 |       0.26 |
| flow loss 95%          | v31           |       0.9  |        0.88 |       0.88 |       0.02 |
| flow loss 95%          | cov+D>20      |       0.95 |        0.95 |       0.92 |       0.02 |
| flow loss 95%          | cov+D>50      |       0.94 |        0.94 |       0.9  |       0.02 |
| flow loss 95%          | cov+D>100     |       0.9  |        0.88 |       0.88 |       0.02 |
| flow loss 95%          | cov+rate>0.05 |       0.98 |        0.98 |       0.94 |       0.04 |
| one appliance log lost | v31           |       0.91 |        0.88 |       0.89 |       0.08 |
| one appliance log lost | cov+D>20      |       0.95 |        0.95 |       0.94 |       0.08 |
| one appliance log lost | cov+D>50      |       0.94 |        0.94 |       0.89 |       0.08 |
| one appliance log lost | cov+D>100     |       0.91 |        0.88 |       0.89 |       0.08 |
| one appliance log lost | cov+rate>0.05 |       0.98 |        0.98 |       0.96 |       0.1  |
| offset -20 s           | v31           |       0.91 |        0.88 |       0.89 |       0.08 |
| offset -20 s           | cov+D>20      |       0.95 |        0.95 |       0.94 |       0.08 |
| offset -20 s           | cov+D>50      |       0.94 |        0.94 |       0.89 |       0.08 |
| offset -20 s           | cov+D>100     |       0.91 |        0.88 |       0.89 |       0.08 |
| offset -20 s           | cov+rate>0.05 |       0.98 |        0.98 |       0.96 |       0.1  |
| offset -40 s           | v31           |       0.91 |        0.88 |       0.89 |       0.38 |
| offset -40 s           | cov+D>20      |       0.95 |        0.95 |       0.94 |       0.38 |
| offset -40 s           | cov+D>50      |       0.94 |        0.94 |       0.89 |       0.38 |
| offset -40 s           | cov+D>100     |       0.91 |        0.88 |       0.89 |       0.38 |
| offset -40 s           | cov+rate>0.05 |       0.98 |        0.98 |       0.96 |       0.4  |
| combined               | v31           |       0.91 |        0.88 |       0.94 |       0.66 |
| combined               | cov+D>20      |       0.95 |        0.95 |       0.95 |       0.66 |
| combined               | cov+D>50      |       0.94 |        0.94 |       0.94 |       0.66 |
| combined               | cov+D>100     |       0.91 |        0.88 |       0.94 |       0.66 |
| combined               | cov+rate>0.05 |       0.98 |        0.98 |       0.97 |       0.68 |
