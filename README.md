# InspectGuard

Detecting silent firewall inspection bypass in hybrid cloud by reconciling flow records, firewall session
logs and declared inspection intent (OPA/Rego), with machine-learning scoring.

Research code for an ICAIC 2027 submission. Two evidence tiers:

| Tier | Where | Status |
|---|---|---|
| B - emulated lab | Linux network namespaces on one Linux host: app, spoke router, 2 firewalls (nftables + conntrack), gateway with FRR BGP, 2 on-prem hosts | Built and tested |
| A - real hybrid cloud | Oracle Cloud Always Free (1 VCN, 4 VMs, VCN flow logs) + home Ubuntu VM over IPsec VPN with BGP | Scripts written, not yet run live |

## Layout
```
lab/topology.sh          build/tear down the Tier B lab (namespaces, bridge, FRR BGP, firewalls)
workload/                on-prem services and the seeded traffic generator
collector/collect.py     flow log, firewall session logs, route events, counters, forwarding ground truth
injector/                run one labeled experiment (S1-S5, B0) or a batch
policy/                  inspection intent: intent.json + intent.rego (+ OPA unit tests); intent_oci.json for Tier A
pipeline/                parse -> reconcile -> features -> models/baselines -> evaluation; OCI flow-log converter
tests/                   pytest unit tests (layer 1)
oci/                     Tier A: firewall setup, collectors, route-table injector, log fetcher, home CPE templates
PASS_CRITERIA.md         thresholds fixed before the main experiments
```

## Reproduce Tier B (Ubuntu 24.04, root, ~1 GB RAM free)
```
sudo apt install iproute2 nftables conntrack frr tcpdump traceroute
pip install numpy pandas scikit-learn xgboost scipy shap tabulate matplotlib pytest
# OPA: https://github.com/open-policy-agent/opa/releases  (opa_linux_amd64_static -> /usr/local/bin/opa)
python3 -m pytest tests/                                   # layer 1
sudo injector/batch.sh "S1 S2 S3 S4 S5 B0" "$(seq 1 30)"    # 180 runs x ~4 min = ~12 h; runs/ is created
python3 -m pipeline.verify_ground_truth --runs 'runs/*'    # layer 2
python3 -m pipeline.evaluate --runs 'runs/*' --window 10 --out results   # layers 3-4: results/report.md
```
Tier B compresses time: 220 s runs, 10 s windows, 60-120 s injections. Tier A uses 30 min runs and 60 s
windows to match OCI's one-minute flow-log records.

## Scenarios
| ID | Class | Tier B injection | Tier A injection |
|---|---|---|---|
| S1 | Route precedence | BGP more-specific /24s beat static route tables | more-specific rule to DRG + return rule removed |
| S2 | Asymmetric return | gateway return route moved to nva2 | ingress/db return rules moved to nva2 |
| S3 | HA failover, no state sync | all routes switch nva1 -> nva2 and back | same, via route tables |
| S4 | Route-table tampering + exfiltration | both route tables skip the firewalls; 40 MB upload | all firewall rules removed |
| S5 | Coverage gap / propagation | on-prem prefix not covered by any route-table entry learned via BGP | db subnet not covered by any firewall rule |
| B0 | Benign change (must not alert) | BGP session reset, unrelated route change, traffic spike | no-op route updates |

## AI-assistance disclosure
Parts of this code were written with the help of an AI assistant (Claude, Anthropic). All experiments are
run, checked and reported by the author.
