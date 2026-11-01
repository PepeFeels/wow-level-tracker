$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot '..\tools\qt_vm_identity.ps1')

$sid = 'S-1-5-21-100-200-300-1002'
$base = @{
    ExpectedUsername = 'WLTInstallerTest'
    ExpectedSid = $sid
    CurrentUsername = 'WLTInstallerTest'
    CurrentSid = $sid
    UserHiveLoaded = $true
    CurrentHkcuCanonicalName = "\REGISTRY\USER\$sid"
    UserProfile = 'C:\Users\WLTInstallerTest'
    ProfileListImagePath = 'C:\Users\WLTInstallerTest'
    ExpectedProfile = 'C:\Users\WLTInstallerTest'
}

$wrongSid = $base.Clone(); $wrongSid.CurrentSid = 'S-1-5-21-100-200-300-1003'
$unloadedHive = $base.Clone(); $unloadedHive.UserHiveLoaded = $false
$wrongProfile = $base.Clone(); $wrongProfile.ProfileListImagePath = 'C:\Users\OtherProfile'
$wrongHkcu = $base.Clone(); $wrongHkcu.CurrentHkcuCanonicalName = '\REGISTRY\USER\S-1-5-21-100-200-300-1003'
$cases = @(
    @{ Name = 'correct user, SID, loaded hive, and profile'; Evidence = $base; ShouldPass = $true },
    @{ Name = 'wrong process SID'; Evidence = $wrongSid; ShouldPass = $false },
    @{ Name = 'unloaded SID hive'; Evidence = $unloadedHive; ShouldPass = $false },
    @{ Name = 'wrong ProfileList mapping'; Evidence = $wrongProfile; ShouldPass = $false },
    @{ Name = 'HKCU mapped to another SID'; Evidence = $wrongHkcu; ShouldPass = $false }
)

$results = foreach ($case in $cases) {
    $passed = $true
    $message = $null
    try { $evidence = $case.Evidence; Assert-WltInteractiveIdentity @evidence }
    catch { $passed = $false; $message = $_.Exception.Message }
    if ($passed -ne $case.ShouldPass) {
        throw "Regression case '$($case.Name)' had unexpected outcome. $message"
    }
    [pscustomobject]@{ Case = $case.Name; Result = if ($passed) { 'PASS' } else { 'REJECTED' } }
}

$results | ConvertTo-Json -Compress
