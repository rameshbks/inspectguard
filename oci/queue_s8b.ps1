# S8b confirmation campaign (PROTOCOL_S8b.md, frozen): 8 runs, about 6 hours. From the inspectguard folder:
#   powershell -ExecutionPolicy Bypass -File oci\queue_s8b.ps1 -Key C:\Users\rames\.ssh\ssh-key-2026-11-22.key
param([Parameter(Mandatory=$true)][string]$Key)
$ErrorActionPreference = "Continue"
$Log = "D:\ig\queue_s8b_log.txt"
function Say($m) { $l = "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') $m"; Write-Host $l; try { Add-Content $Log $l } catch {} }
if (-not (Test-Path $Key)) { Say "key not found: $Key"; exit 1 }
if (Get-Process python -ErrorAction SilentlyContinue) { Say "a python process is already running; stop it first"; exit 1 }
$t = ssh -p 2222 -i $Key ramesh@127.0.0.1 "sudo ipsec trafficstatus | head -1"
Say "VPN: $t"
if ($t -notmatch "oracle-tunnel") { Say "VPN tunnel not up: start onprem-cpe in VirtualBox and wait 2 minutes"; exit 1 }
$common = @("oci\run_tier_a.py", "--env", "oci\env.rameshbks", "--key", $Key, "--db2", "192.168.50.10", "--gt", "--protocol", "v3", "--acct")
Say "==== START S8b part 1: C8/S8 seeds 61 62 63"
python -u @common --batch "C8 S8" --seeds "61 62 63" 2>&1 | ForEach-Object { Say $_ }
Say "==== START S8b part 2: S8 seeds 64 65"
python -u @common --batch "S8" --seeds "64 65" 2>&1 | ForEach-Object { Say $_ }
Say "==== S8b QUEUE DONE"
Say "zip:  Compress-Archive -Path runs_oci\C8_s6*, runs_oci\S8_s6* -DestinationPath D:\ig\s8b_runs.zip -Force"
