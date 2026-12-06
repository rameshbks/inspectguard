# F05 firewall-event availability (all 52 v3 runs, 5,648,862 conntrack events, both appliances)

collector arrival - kernel timestamp: median 0.07 ms, p99 0.9 ms, p99.9 3.3 ms, p99.99 62.7 ms, max 0.85 s; negative values (clock read order) min -0.48 ms.

Events that reached the collector more than 90 s after their kernel time (could have been used before arrival): 0.
Counter samples: taken on the appliance every ~1 s and stamped at sampling; a window uses the last sample <= window end, i.e. 90 s before the decision.
Not measured: shipping delay from the appliances to an analysis host (the testbed copied files after each run).
