# Retry creating the two Always Free Arm VMs (app, db) until Oracle has capacity.
# Windows PowerShell, after the OCI CLI is installed and `oci setup config` works.
#
#   powershell -ExecutionPolicy Bypass -File retry_a1.ps1 -PubKey "C:\path\ssh-key-2026-11-22.key.pub"
#
# Each launch is tried once (--no-retry); rounds are 5 min apart; Oracle rate limits (429) pause it 10 min.
# It looks up everything else itself (tenancy, ADs, subnets, newest Ubuntu 24.04 Arm image),
# tries every AD for each missing VM, waits, and repeats. It stops when both VMs exist, or on any
# error other than "out of capacity" (for example a limit error), so it can never create extras.
param(
  [Parameter(Mandatory = $true)][string]$PubKey,
  [int]$WaitSeconds = 300
)
# Windows PowerShell 5.1 turns any stderr line of a native command into an error record;
# "Continue" keeps the loop alive so a capacity error is read and retried instead of ending the script.
$ErrorActionPreference = "Continue"
$cfg = Get-Content "$HOME\.oci\config"
$T = (($cfg | Select-String '^tenancy=') -split '=', 2)[1].Trim()
Write-Host "tenancy: $T"

$ads = (oci iam availability-domain list --compartment-id $T | ConvertFrom-Json).data.name
$subs = (oci network subnet list --compartment-id $T --all | ConvertFrom-Json).data
$img = (oci compute image list --compartment-id $T --operating-system "Canonical Ubuntu" --operating-system-version "24.04" `
        --shape "VM.Standard.A1.Flex" --sort-by TIMECREATED --sort-order DESC --limit 1 2>$null | ConvertFrom-Json).data[0]
Write-Host "image: $($img.'display-name')"
'{"ocpus": 1, "memoryInGBs": 6}' | Set-Content -Encoding ascii "$env:TEMP\a1shape.json"

$vms = @(
  @{ name = "app"; subnet = "app"; ip = "10.0.1.10" },
  @{ name = "db";  subnet = "db";  ip = "10.0.3.10" }
)

function Exists($name) {
  $all = (oci compute instance list --compartment-id $T --all | ConvertFrom-Json).data
  return [bool]($all | Where-Object { $_.'display-name' -eq $name -and $_.'lifecycle-state' -notin @('TERMINATED', 'TERMINATING') })
}

$attempt = 0
while ($true) {
  $pending = $vms | Where-Object { -not (Exists $_.name) }
  if (-not $pending) { Write-Host "Both VMs exist. Done."; break }
  $attempt++
  foreach ($vm in $pending) {
    $sid = ($subs | Where-Object { $_.'display-name' -eq $vm.subnet }).id
    foreach ($ad in $ads) {
      $stamp = Get-Date -Format "HH:mm:ss"
      $out = cmd /c oci compute instance launch --availability-domain $ad --compartment-id $T `
               --shape "VM.Standard.A1.Flex" --shape-config "file://$env:TEMP\a1shape.json" `
               --image-id $img.id --subnet-id $sid --private-ip $vm.ip --assign-public-ip true `
               --display-name $vm.name --ssh-authorized-keys-file "$PubKey" --no-retry "2>&1" | Out-String
      if ($LASTEXITCODE -eq 0) { Write-Host "$stamp  CREATED $($vm.name) in $ad"; break }
      elseif ($out -match "Out of host capacity|Out of capacity|InternalError") { Write-Host "$stamp  $($vm.name) $ad : no capacity" }
      elseif ($out -match "TooManyRequests|429") { Write-Host "$stamp  rate-limited by Oracle; pausing 10 min"; Start-Sleep -Seconds 600 }
      else { Write-Host "$stamp  $($vm.name) $ad : unexpected error, stopping:`n$out"; exit 1 }
    }
  }
  Write-Host "round $attempt finished; waiting $WaitSeconds s (Ctrl+C to stop)"
  Start-Sleep -Seconds $WaitSeconds
}
