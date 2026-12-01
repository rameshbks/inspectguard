# Protocol-v3 validation queue (fresh seeds 31+). Waits until no other runner is active, then runs the steps in order.
# Usage (from the inspectguard folder):  powershell -ExecutionPolicy Bypass -File oci\queue_v3.ps1 -Key $K [-From N]
param([Parameter(Mandatory = $true)][string]$Key, [int]$From = 1)
# -From N skips the first N-1 steps (1 = pilot S2/S1, 2 = S3-S5 seed 31, 3 = S1-S5 seeds 32-35, 4 = S6, 5 = S7,
# 6 = N1/N3, 7 = N2/N4, 8 = B0 12 h)
$ErrorActionPreference = "Continue"
if (-not (Test-Path $Key)) { Write-Host "Key file not found: '$Key'. Set `$K to your private key path first."; exit 1 }
$env:PYTHONUNBUFFERED = "1"
$log = "D:\ig\queue_v3_log.txt"
New-Item -ItemType Directory -Force -Path (Split-Path $log) | Out-Null
function Log { process { $_; try { Add-Content -Path $log -Value $_ -ErrorAction Stop } catch { } } }
$common = @("--env", "oci\env.rameshbks", "--key", $Key, "--db2", "192.168.50.10", "--gt", "--protocol", "v3")
$steps = @(
    @("Pilot",            @("--batch", "S2 S1", "--seeds", "31")),
    @("S3-S5 seed 31",    @("--batch", "S3 S4 S5", "--seeds", "31")),
    @("S1-S5 seeds 32-35",@("--batch", "S1 S2 S3 S4 S5", "--seeds", "32 33 34 35")),
    @("S6 partial",       @("--batch", "S6p05 S6p10 S6p25 S6p50", "--seeds", "31 32 33")),
    @("S7 established",   @("--batch", "S7", "--seeds", "31 32 33 34")),
    @("N1 N3",            @("--batch", "N1 N3", "--seeds", "31 32 33")),
    @("N2 N4",            @("--batch", "N2 N4", "--seeds", "31 32")),
    @("B0 12 h",          @("--batch", "B0", "--seeds", "31", "--duration", "43200"))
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
