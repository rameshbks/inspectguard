# Final-v2 review R03: availability of established-session evidence (S8b confirmation runs, rule v3.2)

active = established-session candidates of the pair in the window (distinct app-originated 5-tuples whose flow record,
ingested by the decision time, shows >= 3 packets over >= 20 s); usable = candidates with accounting evidence that an
appliance tracked them before the record started and sampled them after it ended (est_known); unknown = active - usable;
affected = usable candidates with no packet increase on any appliance (est_uninspected). A_E = usable / active.
E's 50% threshold applies to the usable population only; E is not applicable when no candidate is usable.
Reporting only: no rule uses these counts (verdicts identical to the frozen analysis).

| windows                 |   n |   active |   usable |   unknown |   affected |   A_E_pooled |   A_E_window_median |   A_E_window_min |   windows_zero_active |   windows_zero_usable |   E_alarms |
|:------------------------|----:|---------:|---------:|----------:|-----------:|-------------:|--------------------:|-----------------:|----------------------:|----------------------:|-----------:|
| S8 full-hold windows    |  62 |     1762 |      220 |      1542 |        190 |        0.125 |               0.133 |            0     |                     0 |                    18 |         38 |
| C8 hold windows         |  32 |      973 |      160 |       813 |          0 |        0.164 |               0.167 |            0.092 |                     0 |                     0 |          0 |
| all other windows (S8b) | 370 |     9099 |     1781 |      7318 |         11 |        0.196 |               0.235 |            0     |                     0 |                    13 |          2 |

Reading. In S8 holds the candidates are the 10 long-lived sessions plus closing short connections (unknown: no prior
entry or no longer ESTABLISHED). The firewall removed the bypassed long-lived sessions' entries 297-301 s after the
route change in the four runs with holds longer than 300 s (last listing in acct_nva1.log; we infer the kernel's 300-s
timeout for unacknowledged data); from then on no candidate is usable and E abstains (18 of 62 full-hold windows).
E therefore detects the onset of established-session bypass, not its full duration.
