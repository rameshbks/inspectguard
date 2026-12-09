# InspectGuard

Passive verification of firewall **inspection coverage** and **stateful continuity** in hybrid clouds,
from tenant telemetry alone: VCN flow logs, firewall (NVA) conntrack events, per-pair nftables counters
and declared inspection intent (OPA/Rego).

Code, protocols and results for the ICAIC 2027 paper
*InspectGuard: Passive Verification of Firewall Inspection Coverage and Stateful Continuity in Hybrid Clouds from Tenant Telemetry*
(R. Subramani, A. K. Mahamed, S. P. K. Mandapaka, New York University).

Sanitized evaluation data (52 protocol-v3 runs, the diagnostic failover/overhead session, the S8 and S8b/C8 runs,
the per-connection accounting overhead runs):
**Zenodo DOI: [10.5281/zenodo.24903122](https://doi.org/10.5281/zenodo.24903122)** (see "Data" below).

## What is here

| path | contents |
|---|---|
| `PROTOCOL_v3.md` | frozen evaluation protocol (rule v3, ground truth, run plan, metrics, expectations) and every dated post-freeze change (Sec. 8.5-8.14) |
| `PROTOCOL_S8.md` | frozen protocol for the established-session experiment (S8/C8) |
| `MANIFEST.md` | dated commits, tags, run list with status, development vs evaluation data |
| `ENVIRONMENT.md` | OS, kernel, package versions, VM shapes |
| `pipeline/` | detector (`causal.py`: causal reconciliation, rules v3 / v3.1 / v3.2), ground truth from packet captures and kernel logs (`ground_truth.py`), ledgers, stress replay, Monte Carlo calibration, figures |
| `oci/` | Tier A testbed on Oracle Cloud: firewall setup, collectors and samplers, route-table injector, run driver, home IPsec CPE templates |
| `policy/` | inspection intent (`intent_oci.json`, `intent.rego`) |
| `workload/` | seeded traffic generator and on-prem services |
| `tests/` | unit tests for the detector, rules, availability and ground truth |
| `results_v3/` | episode and alert ledgers, audit sheet, all result tables of the paper (`f*.md`, `stress4*`, `calib/`) |
| `paper_v6/` | submitted paper (source and PDF); `paper_v4/` earlier draft |
| `lab/`, `injector/`, `collector/` | earlier Tier B emulated lab (namespaces); not used for the paper's results |

Tags: `v3-frozen` (detector and ledger code as run on the campaign), `s8-frozen` (code and protocol before the S8/C8 runs).

## Requirements

Python 3.11+ with `numpy pandas scipy matplotlib pytest` (versions used: `ENVIRONMENT.md`).
OPA is only needed to re-derive intent (`policy/`); the evaluation reads the compiled intent.

```
pip install numpy pandas scipy matplotlib pytest
python3 -m pytest tests/
```

## Reproduce the paper's tables from the data

1. Download the run archives from Zenodo and unpack them into `runs_oci/` (keep the batch folders:
   `runs_oci/v3b0/ ... runs_oci/v3b3/`, `runs_oci/live/`, `runs_oci/s8/`). Scripts read this location;
   set `IG_DATA=<path>` to use another one.
2. Ground truth (packet captures + kernel logs -> `gt_connections.csv`, episodes). The archives already
   contain the derived ground truth, so this step is optional:
   ```
   python3 -m pipeline.ground_truth runs_oci/v3b*/*_1796*[0-9]
   ```
3. Ledgers for the frozen rule and the replay-evaluated variant (to reproduce the frozen-code row exactly,
   check out tag `v3-frozen` first):
   ```
   python3 -m pipeline.ledger --rule v3  --runs 'runs_oci/v3b*/*_1796*[0-9]' --out res_v3_52
   python3 -m pipeline.ledger --rule v31 --runs 'runs_oci/v3b*/*_1796*[0-9]' --out res_v31_52
   ```
   Compare with `results_v3/episodes_ledger.csv` and `results_v3/alerts_ledger.csv`.
4. Analyses (outputs correspond to the files in `results_v3/`):
   ```
   python3 -m pipeline.runlevel_stats res_v3_52 out_runlevel.md
   python3 -m pipeline.episode_sensitivity res_v3_52 out_episode_sensitivity.md
   python3 -m pipeline.threshold_sweep res_v3_52 out_threshold_sweep.md
   python3 -m pipeline.stress4 --runs 'runs_oci/v3b*/*_1796*[0-9]' --seeds 30 --out res_stress4
   python3 -m pipeline.calib_mc --out out_calib
   python3 -m pipeline.s8_analysis runs_oci/s8 out_s8.md
   ```
   Unit tests that need recorded runs are skipped when `runs_oci/` is absent.

See REPRODUCE.md for a one-hour independent reproduction.

## Data

The Zenodo record holds one archive per batch. Each run directory contains flow logs, firewall
conntrack event logs with arrival times, counter and accounting samples, route-change logs, workload logs,
packet captures from five hosts, kernel logs and `meta.json` (scenario, seed, injection times).

Sanitization: public IPv4 addresses (home router, Oracle VPN endpoints, instance public IPs) are replaced
by documentation addresses (RFC 5737: 192.0.2.0/24, 198.51.100.0/24, 203.0.113.0/24) with a consistent
mapping; OCI resource identifiers (OCIDs) are replaced by stable pseudonyms; no keys, pre-shared keys or
credentials are included. Private (RFC 1918) addresses are unchanged, since the detector and the intent
depend on them. The same redaction was applied to this repository's history; commit dates are unchanged,
and `docs/commit-map.txt` maps the commit IDs cited in `MANIFEST.md` to the IDs in this repository.

## Testbed (Tier A)

Oracle Cloud Always Free: one VCN with app, db and firewall subnets, two firewall VMs (nftables +
conntrack + conntrackd), app and db VMs, a DRG with IPsec VPN (two tunnels, BGP) to an on-premises Ubuntu
VM. `oci/env.example` lists the variables to fill in; `oci/home_cpe/` has the Libreswan templates.
Never commit your filled-in env file or keys.

## License

Code: MIT (`LICENSE`). Data on Zenodo: CC BY 4.0.

## Citation

If you use this code or data, please cite the paper (ICAIC 2027) and the Zenodo dataset (https://doi.org/10.5281/zenodo.24903122).

## AI-assistance disclosure

Parts of this code and text were written with the help of an AI assistant (Claude, Anthropic). All
experiments were run, checked and reported by the authors.
