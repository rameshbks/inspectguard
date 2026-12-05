# Idealized route-compliance baselines

| checker                    | waypoint episodes   | continuity episodes   |   median latency s |   max latency s |
|:---------------------------|:--------------------|:----------------------|-------------------:|----------------:|
| route poll 30 s            | 47/47               | 0/85                  |                 36 |              74 |
| route poll 60 s            | 47/47               | 0/85                  |                 55 |              90 |
| route poll 120 s           | 45/47               | 0/85                  |                 77 |             150 |
| route poll 300 s           | 43/47               | 0/85                  |                121 |             314 |
| route change event (ideal) | 47/47               | 0/85                  |                 12 |              51 |
