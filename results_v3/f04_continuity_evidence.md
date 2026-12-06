# F04 packet form of continuity violations (51 scenario runs)

synack_without_syn: the dropping appliance never received the SYN of this connection (it cannot have created the state itself; with conntrackd the state was not present at that moment either, since the kernel classified the packet invalid). data_at_non_owner: data of an established connection reached an appliance other than the one that saw its handshake. Every connection also has a kernel IG-INV drop log line for its 5-tuple within 2 s (confirmed).

| scen   |   data_at_non_owner |   synack_without_syn |   confirmed |
|:-------|--------------------:|---------------------:|------------:|
| N1     |                  10 |                 1053 |        1063 |
| S1     |                   0 |                  186 |         186 |
| S2     |                  30 |                17142 |       17172 |
| S3     |                  50 |                 1233 |        1283 |
| S4     |                   0 |                  698 |         698 |
| S5     |                   0 |                  335 |         335 |
| S6p05  |                   0 |                    7 |           7 |
| S6p10  |                   0 |                   36 |          36 |
| S6p25  |                   0 |                   52 |          52 |
| S6p50  |                   0 |                  110 |         110 |
| S7     |                   0 |                  194 |         194 |

Total 21,136: {'synack_without_syn': 21046, 'data_at_non_owner': 90}