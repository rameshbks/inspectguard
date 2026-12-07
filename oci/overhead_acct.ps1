# Review of Draft 5, F14: overhead of per-connection accounting (about 55 min). Run from the inspectguard folder:
#   powershell -ExecutionPolicy Bypass -File oci\overhead_acct.ps1 -Key C:\Users\rames\.ssh\ssh-key-2026-11-22.key
param([Parameter(Mandatory=$true)][string]$Key)
$ErrorActionPreference = "Continue"
$Log = "D:\ig\overhead_acct_log.txt"
function Say($m) { $l = "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') $m"; Write-Host $l; try { Add-Content $Log $l } catch {} }
if (-not (Test-Path $Key)) { Say "key not found: $Key"; exit 1 }
if (Get-Process python -ErrorAction SilentlyContinue) { Say "a python process is already running; stop it first"; exit 1 }
Say "health check: on-prem VM and VPN tunnel"
$t = ssh -p 2222 -i $Key ramesh@127.0.0.1 "sudo ipsec trafficstatus | head -1"
Say "  $t"
if ($t -notmatch "oracle-tunnel") { Say "VPN tunnel not up: start onprem-cpe in VirtualBox and wait 2 minutes"; exit 1 }
Say "==== F14 accounting overhead: 12 phases (off/on x 1x/4x/8x x 2 repetitions)"
python -u oci\overhead_acct.py --env oci\env.rameshbks --key $Key --db2 192.168.50.10 2>&1 | ForEach-Object { Say $_ }
Say "==== F14 DONE"
Say "zip:  Compress-Archive -Path runs_oci\OVHACCT_* -DestinationPath D:\ig\overhead_acct.zip -Force"
