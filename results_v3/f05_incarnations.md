# F05 counter vs independent TCP incarnations (104 run-pairs)

Totals: incarnations (5-tuple + ISN, SYNs captured at either appliance) 720,408; counter 702,674; same-semantics reference (3-min set emulation) 702,604.

Counter / incarnations: total 0.9754; per run-pair median 0.9831, min 0.9352, max 0.9933.

Reading: the counter is time-bounded and retransmission-resistant; it counts a 5-tuple reused within 3 min once, so it undercounts distinct TCP incarnations by the reuse rate. Agreement with the set-semantics reference shows the implementation is correct; the gap to incarnations is the semantic limit.
