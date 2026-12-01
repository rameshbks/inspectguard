# Protocol-v2 run queue: waits until no other runner is active, then runs the remaining batches in a fixed order.
# Usage (from the inspectguard folder):  powershell -ExecutionPolicy Bypass -File oci\queue_v2.ps1 -Key $K
param([Parameter(Mandatory = $true)][string]$Key, [int]$From = 1)
# -From N skips the first N-1 steps (1 = S3 rerun, 2 = Batch C, 3 = Batch D, 4 = Batch E seed 16 (S3-S5; S1/S2 done),
# 5 = Batch E seeds 17-20, 6 = Batch B2, 7 = Batch C2, 8 = N3 reruns, 9 = S6p10 seed 11 rerun)
$ErrorActionPreference = "Continue"
if (-not (Test-Path $Key)) { Write-Host "Key file not found: '$Key'. Set `$K to your private key path first."; exit 1 }
$env:PYTHONUNBUFFERED = "1"
$log = "D:\ig\queue_log.txt"      # outside OneDrive: a file OneDrive is syncing can be locked
New-Item -ItemType Directory -Force -Path (Split-Path $log) | Out-Null
function Log { process { $_; try { Add-Content -Path $log -Value $_ -ErrorAction Stop } catch { } } }
$common = @("--env", "oci\env.rameshbks", "--key", $Key, "--db2", "192.168.50.10", "--gt")
$steps = @(
    @("S3 seed 15 rerun",  @("--batch", "S3", "--seeds", "15")),
    @("Batch C",           @("--batch", "N1 N2 N3 N4", "--seeds", "11 12 13")),
    @("Batch D (24 h)",    @("--batch", "B0", "--seeds", "11", "--duration", "86400")),
    @("Batch E seed 16",   @("--batch", "S3 S4 S5", "--seeds", "16")),
    @("Batch E 17-20",     @("--batch", "S1 S2 S3 S4 S5", "--seeds", "17 18 19 20")),
    @("Batch B2",          @("--batch", "S6p05 S6p10 S6p25 S6p50", "--seeds", "14 15")),
    @("Batch C2",          @("--batch", "N1 N2 N3 N4", "--seeds", "14 15")),
    @("Reruns N3",         @("--batch", "N3", "--seeds", "11 12 13")),
    @("Rerun S6p10 s11",   @("--batch", "S6p10", "--seeds", "11"))
)
function Other-Runner {
    Get-CimInstance Win32_Process -Filter "Name like 'python%'" |
        Where-Object { $_.CommandLine -match 'run_tier_a\.py' -and $_.CommandLine -notmatch '--fetch' }
}
while (Other-Runner) {
    Write-Host "$(Get-Date -Format HH:mm) another run_tier_a.py is running; waiting..."
    Start-Sleep 120
}
foreach ($s in $steps[($From - 1)..($steps.Count - 1)]) {
    "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') ==== START $($s[0]) $($s[1] -join ' ')" | Log
    python oci\run_tier_a.py @common @($s[1]) 2>&1 | ForEach-Object { "$_" } | Log
    "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') ==== END $($s[0])" | Log
}
"$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') ==== QUEUE DONE" | Log
