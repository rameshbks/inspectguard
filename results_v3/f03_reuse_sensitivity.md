# Draft-5 review F03: sensitivity to 5-tuple reuse within the 3-min counter timeout (rule v3, 52 runs)

The per-pair counter N_p counts a 5-tuple once per 3 min, so a share r of new connections that reuse a 5-tuple within
3 min is missing from N_p (measured in the campaign: counter = 97.5% of TCP incarnations, i.e. r ~ 2.5%). Flow sessions
(n), matched sessions (m) and logged events (L_p) count every incarnation, so reuse only lowers N_p and raises
kappa_p = L_p / N_p (clipped at 1): the completeness correction shrinks and U falls, i.e. reuse moves the rule toward
alarming. Replay: N_p scaled by (1 - r) in every window, verdicts recomputed with the frozen rule, frozen episode
matching. r = 0 reproduces the published ledger.

| reuse_share   | detected   |   property_correct |   false_alarms |   window_verdict_changes |   median_kappa |
|:--------------|:-----------|-------------------:|---------------:|-------------------------:|---------------:|
| 0%            | 124/132    |                115 |              3 |                        0 |              1 |
| 2.5%          | 124/132    |                115 |              3 |                        0 |              1 |
| 5%            | 124/132    |                115 |              3 |                        0 |              1 |
| 10%           | 124/132    |                115 |              3 |                        0 |              1 |
| 20%           | 124/132    |                115 |              3 |                        0 |              1 |

Limits: this models uniform reuse. Reuse concentrated in windows with real log loss would hide that loss from kappa_p
(kappa_p would read high while lines are missing), the same direction as selective loss of unmatched events, which can
hide bypass (paper Sec. RQ3). Denied retries and cross-appliance duplication enter the same population checks: the
counter counts denied retries once per 5-tuple (as the deny log does), and each appliance's counter is reconciled with
its own log (v3.1 appliance_log_missing).

Why nothing changes: in 4151 windows with sessions and a positive counter, L_p >= N_p in 4111 (99.0%)
(the conntrack log records every incarnation, the counter one per 5-tuple per 3 min), so kappa_p is already clipped at
1 and a smaller N_p cannot change it; kappa_p < 0.8 in 0 windows. The completeness correction is
therefore inactive in this campaign except under injected log loss (stress replay), where it matters (paper Table V).
