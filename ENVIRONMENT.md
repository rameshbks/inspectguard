# Test-bed software and sizing (collected 2026-12-03, during the v3 campaign)

| Host | OS | Kernel | nftables | conntrackd | vCPU | RAM |
|---|---|---|---|---|---|---|
| nva1 | Ubuntu 24.04.5 LTS | 7.0.0-1013-oracle | v1.0.9 | v1.4.8 | 2 | 952 MiB |
| nva2 | Ubuntu 24.04.5 LTS | 7.0.0-1013-oracle | v1.0.9 | v1.4.8 | 2 | 952 MiB |
| onprem-cpe (VirtualBox) | TBD | TBD | - | - | - | - |

OCI shapes: TBD (2 vCPU / 1 GB is consistent with VM.Standard.E2.1.Micro, Always Free; to be confirmed in console).
On-prem VM clock: not NTP-disciplined; runs 13/12 fast; corrected offline (PROTOCOL_v3.md Sec. 8.6).
