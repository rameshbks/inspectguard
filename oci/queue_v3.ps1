# Protocol-v3 validation queue (fresh seeds 31+). Waits until no other runner is active, then runs the steps in order.
# Usage (from the inspectguard folder):  powershell -ExecutionPolicy Bypass -File oci\queue_v3.ps1 -Key $K [-From N]
param([Parameter(Mandatory = $true)][string]$Key, [int]$From = 1)
# -From N skips the first N-1 steps (step numbers are in the step names below). Round-robin order: every scenario is
# covered early, so if the campaign must stop early, dropping steps from the end still leaves all scenarios.
$ErrorActionPreference = "Continue"
if (-not (Test-Path $Key)) { Write-Host "Key file not found: '$Key'. Set `$K to your private key path first."; exit 1 }
$env:PYTHONUNBUFFERED = "1"
$log = "D:\ig\queue_v3_log.txt"
New-Item -ItemType Directory -Force -Path (Split-Path $log) | Out-Null
function Log { process { $_; try { Add-Content -Path $log -Value $_ -ErrorAction Stop } catch { } } }
$common = @("--env", "oci\env.rameshbks", "--key", $Key, "--db2", "192.168.50.10", "--gt", "--protocol", "v3")
$steps = @(
    @("1 pilot",                 @("--batch", "S2 S1", "--seeds", "31")),
    @("2 S3-S5 s31",             @("--batch", "S3 S4 S5", "--seeds", "31")),
    @("3 S6p10 S6p25 S7 N1 N3",  @("--batch", "S6p10 S6p25 S7 N1 N3", "--seeds", "31")),
    @("4 S1-S5 s32",             @("--batch", "S1 S2 S3 S4 S5", "--seeds", "32")),
    @("5 S6p05 S6p50 N2 N4",     @("--batch", "S6p05 S6p50 N2 N4", "--seeds", "31")),
    @("6 S7 N1 N3 s32",          @("--batch", "S7 N1 N3", "--seeds", "32")),
    @("7 S1-S5 s33",             @("--batch", "S1 S2 S3 S4 S5", "--seeds", "33")),
    @("8 S6 all s32",            @("--batch", "S6p05 S6p10 S6p25 S6p50", "--seeds", "32")),
    @("9 S7 N1 N3 s33",          @("--batch", "S7 N1 N3", "--seeds", "33")),
    @("10 S1-S5 s34",            @("--batch", "S1 S2 S3 S4 S5", "--seeds", "34")),
    @("11 S6 all s33",           @("--batch", "S6p05 S6p10 S6p25 S6p50", "--seeds", "33")),
    @("12 N2 N4 s32",            @("--batch", "N2 N4", "--seeds", "32")),
    @("13 S7 s34",               @("--batch", "S7", "--seeds", "34")),
    @("14 S1-S5 s35",            @("--batch", "S1 S2 S3 S4 S5", "--seeds", "35")),
    @("15 B0 12 h",              @("--batch", "B0", "--seeds", "31", "--duration", "43200"))
)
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
