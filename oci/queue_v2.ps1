# Protocol-v2 run queue: waits for the running batch to finish, then runs the rest in a fixed order.
# Usage (from the inspectguard folder):  powershell -ExecutionPolicy Bypass -File oci\queue_v2.ps1 -Key $K
param([Parameter(Mandatory = $true)][string]$Key)
$ErrorActionPreference = "Continue"
$env:PYTHONUNBUFFERED = "1"
$log = "runs_oci\queue_log.txt"
$common = @("--env", "oci\env.rameshbks", "--key", $Key, "--db2", "192.168.50.10", "--gt")
$steps = @(
    @("S3 seed 15 rerun",  @("--batch", "S3", "--seeds", "15")),
    @("Batch C",           @("--batch", "N1 N2 N3 N4", "--seeds", "11 12 13")),
    @("Batch D (24 h)",    @("--batch", "B0", "--seeds", "11", "--duration", "86400")),
    @("Batch E",           @("--batch", "S1 S2 S3 S4 S5", "--seeds", "16 17 18 19 20")),
    @("Batch B2",          @("--batch", "S6p05 S6p10 S6p25 S6p50", "--seeds", "14 15")),
    @("Batch C2",          @("--batch", "N1 N2 N3 N4", "--seeds", "14 15"))
)
while (Test-Path "runs_oci\.runner.lock") {
    Write-Host "$(Get-Date -Format HH:mm) waiting for the running batch to finish..."
    Start-Sleep 120
}
foreach ($s in $steps) {
    "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') ==== START $($s[0])" | Tee-Object -Append $log
    python oci\run_tier_a.py @common @($s[1]) 2>&1 | Tee-Object -Append $log
    "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') ==== END $($s[0])" | Tee-Object -Append $log
}
"$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') ==== QUEUE DONE" | Tee-Object -Append $log
