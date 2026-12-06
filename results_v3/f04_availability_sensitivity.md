# F04 causal-availability sensitivity (rule v3, pilot-aligned code, 52 runs)

Arrival timestamps: all 5,648,860 firewall events of the 52 runs have a recorded collector arrival time; the
kernel-time + 1 s fallback (AVAIL_BOUND) was never used. Recorded delays: max 0.85 s (f05_arrival.md).

Replay with an extra delay d added to EVERY firewall event's availability and to every counter sample (usable only
d seconds after it was taken; IG_FW_EXTRA_DELAY = IG_CTR_DELAY = d), decision still at window end + 90 s:

| delay_s      | detected   |   property_correct |   latency_median |   latency_max |   false_alarms |   degraded_windows |
|:-------------|:-----------|-------------------:|-----------------:|--------------:|---------------:|-------------------:|
| 0 (reported) | 124/132    |                115 |              125 |           247 |              3 |                  0 |
| 1            | 124/132    |                115 |              125 |           247 |              3 |                  0 |
| 2            | 124/132    |                115 |              125 |           247 |              3 |                  0 |
| 5            | 124/132    |                115 |              125 |           247 |              3 |                  0 |
| 10           | 124/132    |                115 |              125 |           247 |              3 |                  0 |

Window-level alert verdicts changed: 0 of 4,396 pair-windows at every delay (1, 2, 5, 10 s).

Why: a window's verdict needs firewall events up to window end + 30 s (the matching tolerance) and counter samples
up to window end, while the decision is taken at window end + 90 s. Any extra delay below about 60 s for events and
90 s for counter samples therefore changes no verdict; the causal claim does not rest on the 1-s fallback, which was
never used. Flow-log records are gated by their recorded ingestion time (median delay 52 s, p99 94 s; 1.55% later
than 90 s, f05_flowlog_lateness.txt).
