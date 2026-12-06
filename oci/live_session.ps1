# Targeted live session (co-author review F16, F21). About 1.5 hours; run from the inspectguard folder:
#   powershell -ExecutionPolicy Bypass -File oci\live_session.ps1 -Key C:\Users\rames\.ssh\ssh-key-2026-11-22.key
# Part 1 (~45 min): one synchronized failover run (N1, seed 41) with a per-second state sampler on both appliances.
# Part 2 (~45 min): overhead phases at 1x/2x/4x/8x traffic with instrumentation on, 1x/4x/8x with it off.
param([Parameter(Mandatory=$true)][string]$Key)
$ErrorActionPreference = "Continue"
$Log = "D:\ig\live_log.txt"
function Say($m) { $l = "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') $m"; Write-Host $l; try { Add-Content $Log $l } catch {} }
if (-not (Test-Path $Key)) { Say "key not found: $Key"; exit 1 }
if (Get-Process python -ErrorAction SilentlyContinue) { Say "a python process is already running; stop it first"; exit 1 }

Say "health check: on-prem VM and VPN tunnel"
$t = ssh -p 2222 -i $Key ramesh@127.0.0.1 "sudo ipsec trafficstatus | head -1"
Say "  $t"
if ($t -notmatch "oracle-tunnel") { Say "VPN tunnel not up: start onprem-cpe in VirtualBox and wait 2 minutes"; exit 1 }

Say "==== PART 1: N1 failover with state sampler"
python -u oci\run_tier_a.py --env oci\env.rameshbks --key $Key --db2 192.168.50.10 --gt --protocol v3 --scenario N1 --seed 41 --sampler 2>&1 | ForEach-Object { Say $_ }

Say "==== PART 2: overhead phases"
python -u oci\overhead.py --env oci\env.rameshbks --key $Key --db2 192.168.50.10 2>&1 | ForEach-Object { Say $_ }

Say "==== LIVE SESSION DONE"
Say "zip:  Compress-Archive -Path runs_oci\N1_s41_*, runs_oci\OVH_* -DestinationPath D:\ig\live_session.zip -Force"
