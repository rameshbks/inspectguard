# Test-bed software and sizing (collected 2026-12-03, during the v3 campaign)

| Host | OS | Kernel | nftables | conntrackd | vCPU | RAM |
|---|---|---|---|---|---|---|
| nva1 | Ubuntu 24.04.5 LTS | 7.0.0-1013-oracle | v1.0.9 | v1.4.8 | 2 | 952 MiB |
| nva2 | Ubuntu 24.04.5 LTS | 7.0.0-1013-oracle | v1.0.9 | v1.4.8 | 2 | 952 MiB |
| onprem-cpe (VirtualBox on Windows laptop) | Ubuntu 26.04.1 LTS | 7.0.0-44-generic | - (Libreswan 5.2 IKEv2) | - | - | - |

OCI shapes (console, 2026-12-03):
- nva1, nva2: VM.Standard.E2.1.Micro (Always Free), 1 OCPU, 1 GB, 0.48 Gbps.
- app, db: VM.Standard.E5.Flex, 1 OCPU, 2 GB, 1 Gbps.
On-prem VM clock: not NTP-disciplined; runs 13/12 fast; corrected offline (PROTOCOL_v3.md Sec. 8.6).
OCI free trial: $300 credit, $17.64 used as of 2026-12-06, expires 2026-12-21 (Billing > Cost Management overview).
