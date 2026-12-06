# F07 unique-counter edge cases (52 v3 runs, 481,109 inspected connections from packet captures)

- 5-tuple reused for a NEW connection on the same appliance within the 3-min set lifetime: 11152 (2.32e-02 of connections; such a reuse is counted once: undercount, makes kappa_p slightly larger)
- SYN retransmission after set expiry: impossible with default Linux SYN retries (last retry ~127 s < 180 s)
- peak live set size per pair and appliance: 2251 elements (capacity 262,144; 0.86%)
- long-lived sessions: only the first SYN is counted; later packets are ESTABLISHED and never reach the set rule
- connections reaching both appliances (state moved by failover/asymmetry): counted once per appliance; the pair counter is the sum, so they are counted twice. Upper bound: continuity-violating connections = 21,136 over all runs (these windows are flagged by the continuity test anyway)
- counter reset/rollover: a negative counter delta makes N_p missing -> coverage unknown (degraded); none occurred
- capture-based reference uses the same 3-min semantics; total agreement 702,674 vs 702,604 first SYNs (ratio 1.0001)
