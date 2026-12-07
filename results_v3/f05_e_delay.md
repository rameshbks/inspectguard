# Draft-5 review F05: causal availability of per-connection accounting (rule v3.2, S8b confirmation runs)

Accounting samples carry the appliance sampling time; collector receipt was not recorded for them, so the replay admits
a sample at its sampling time (assumption). Sensitivity: every accounting sample, counter sample and firewall event is
admitted only d seconds later (IG_CTR_DELAY = IG_FW_EXTRA_DELAY = d); all other inputs are cut at the decision deadline
as in the reported runs.

|   delay_s |   windows |   alert_changes |   E_marks |   E_known |
|----------:|----------:|----------------:|----------:|----------:|
|         0 |       464 |               0 |       201 |      2161 |
|         1 |       464 |               0 |       201 |      2161 |
|         2 |       464 |               0 |       201 |      2161 |
|         5 |       464 |               0 |       201 |      2161 |
|        10 |       464 |               0 |       201 |      2161 |

Accounting is sampled every 10 s and a record needs a sample after its end, before the deadline (window end + 90 s);
the record must itself be ingested by then (median flow-log delay 52 s). Delays up to 10 s therefore change no alert.
