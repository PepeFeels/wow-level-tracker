param(
    [ValidateSet('I02','I03','I05','I06','I08','I09','I10','I11','I13')]
    [string[]]$Scenarios = @('I02','I03','I05','I06','I08','I09','I10','I11','I13'),
    [switch]$ApproveTestMutations,
    [switch]$ApproveInstallerChanges,
    [switch]$ApproveRegistryChanges,
    [switch]$ApproveProcessTermination,
    [switch]$ApproveInstallerDowngrade,
    [switch]$ApproveAddonInstall,
    [switch]$ApproveUninstall
)

$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'identity.ps1')
$installerHash = $null
$exeHash = '49b86e28b993b8a2f609a4e4973d159278abfb13b20d5e0e0ac3df946061bc41'
$productId = 'PepeFeels.WoWForeverLevelTracker.Qt_is1'
$install = Join-Path $env:LOCALAPPDATA 'Programs\PepeLevelTrackerQt'
$exe = Join-Path $install 'PepeLevelTrackerQt.exe'
$profile = Join-Path $env:LOCALAPPDATA 'WoWForeverLevelTracker'
$legacyProfile = Join-Path $env:LOCALAPPDATA 'WoWLevelTracker'
$runKey = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Run'
$runName = 'WoWForeverLevelTracker'
$build7Name = 'WoWForeverLevelTrackerBuild7'
$installer = Join-Path $PSScriptRoot 'PepeLevelTrackerQt-1.1.0-Setup.exe'
$baselineInstaller = Join-Path $PSScriptRoot 'PepeLevelTrackerQt-1.1.0-Build7Baseline-Setup.exe'
$acceptance = Join-Path $PSScriptRoot 'acceptance.ps1'
$addonRunner = Join-Path $PSScriptRoot 'addon-acceptance.ps1'
. (Join-Path $PSScriptRoot 'installer-diagnostics.ps1')
$config = Get-Content -LiteralPath (Join-Path $PSScriptRoot 'acceptance-config.json') -Raw | ConvertFrom-Json
$installerHash = [string]$config.installer_sha256
$identity = [Security.Principal.WindowsIdentity]::GetCurrent()
$principal = [Security.Principal.WindowsPrincipal]$identity
if ($env:USERNAME -ine 'WLTInstallerTest') { throw 'Suite must run in the interactive WLTInstallerTest account; no files were written.' }
$localUser = Get-LocalUser -Name 'WLTInstallerTest' -ErrorAction Stop
if ($identity.User.Value -ne $localUser.SID.Value) { throw 'Current process SID is not WLTInstallerTest; no files were written.' }
if ($principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) { throw 'Elevated/admin session refused; no files were written.' }
if ((Get-CimInstance Win32_Process -Filter "ProcessId=$PID").SessionId -eq 0) { throw 'Interactive Windows session required; no files were written.' }
if (-not (Test-Path -LiteralPath (Join-Path 'Registry::HKEY_USERS' $identity.User.Value))) { throw 'WLTInstallerTest registry hive is not loaded; no files were written.' }
$profileListPath = "HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion\ProfileList\$($identity.User.Value)"
$profileList = Get-ItemProperty -LiteralPath $profileListPath -Name ProfileImagePath -ErrorAction Stop
$resolvedProfile = [Environment]::ExpandEnvironmentVariables([string]$profileList.ProfileImagePath)
if ($resolvedProfile -ine $env:USERPROFILE) { throw 'USERPROFILE and ProfileList do not agree; no files were written.' }
if ([WltCurrentUserRegistry]::GetCanonicalCurrentUserKeyName() -ine ("\REGISTRY\USER\" + $identity.User.Value)) { throw 'HKCU is not bound to WLTInstallerTest; no files were written.' }
if (@(Get-NetAdapter -ErrorAction SilentlyContinue | Where-Object Status -eq 'Up').Count -gt 0) { throw 'Network adapter is up; no files were written.' }
$adminGroup = Get-LocalGroup | Where-Object { $_.SID.Value -eq 'S-1-5-32-544' } | Select-Object -First 1
if ($null -eq $adminGroup) { throw 'Administrators group SID could not be resolved; no files were written.' }
$adminMembers = @(Get-LocalGroupMember -Group $adminGroup.Name -ErrorAction Stop)
if ($adminMembers | Where-Object { $_.SID.Value -eq $identity.User.Value }) { throw 'WLTInstallerTest belongs to Administrators; no files were written.' }
if ($config.schema -ne 1 -or $config.product_version -ne '1.1.0' -or
    $config.installer_sha256 -ne $installerHash -or $config.exe_sha256 -ne $exeHash) { throw 'Acceptance configuration is invalid; no files were written.' }
if ((Get-FileHash -LiteralPath $installer -Algorithm SHA256).Hash.ToLowerInvariant() -ne $installerHash) { throw 'Current installer hash mismatch; no files were written.' }
if ((Get-FileHash -LiteralPath $baselineInstaller -Algorithm SHA256).Hash.ToLowerInvariant() -ne $config.baseline_installer_sha256) { throw 'Baseline installer hash mismatch; no files were written.' }
$manifestPath = Join-Path $PSScriptRoot 'SHA256SUMS.txt'
if (-not (Test-Path -LiteralPath $manifestPath -PathType Leaf)) { throw 'ISO content manifest is missing; no files were written.' }
$manifestRows = @{}
foreach ($line in Get-Content -LiteralPath $manifestPath) {
    if ($line -notmatch '^([0-9a-f]{64})  ([^\\/:]+)$') { throw 'ISO content manifest format is invalid; no files were written.' }
    if ($manifestRows.ContainsKey($Matches[2])) { throw 'ISO content manifest contains duplicate names; no files were written.' }
    $manifestRows[$Matches[2]] = $Matches[1]
}
$manifestNames = @($manifestRows.Keys | Sort-Object)
$actualNames = @(Get-ChildItem -LiteralPath $PSScriptRoot -File | Where-Object Name -ne 'SHA256SUMS.txt' | ForEach-Object Name | Sort-Object)
if ((Compare-Object $manifestNames $actualNames).Count -ne 0) { throw 'ISO files differ from SHA256SUMS.txt; no files were written.' }
foreach ($name in $manifestNames) {
    if ((Get-FileHash -LiteralPath (Join-Path $PSScriptRoot $name) -Algorithm SHA256).Hash.ToLowerInvariant() -ne $manifestRows[$name]) {
        throw "ISO file hash mismatch; no files were written: $name"
    }
}
$timestamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$evidenceRoot = Join-Path $env:LOCALAPPDATA "WLT-AcceptanceEvidence\Suite-$timestamp"
New-Item -ItemType Directory -Path $evidenceRoot -Force | Out-Null

function Get-Run([string]$Name) {
    try { Get-ItemPropertyValue -LiteralPath $runKey -Name $Name -ErrorAction Stop }
    catch { $null }
}
function Get-ProductRecord {
    $root = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall'
    if (-not (Test-Path -LiteralPath $root)) { return $null }
    $rows = @(Get-ChildItem -LiteralPath $root -ErrorAction SilentlyContinue | Where-Object PSChildName -eq $productId)
    if ($rows.Count -ne 1) { return $null }
    Get-ItemProperty -LiteralPath $rows[0].PSPath -ErrorAction SilentlyContinue
}
function Assert-ProductRecord([string]$Version) {
    $record = Get-ProductRecord
    if ($null -eq $record) { throw 'Expected exactly one owned Qt uninstall record.' }
    $expectedLocation = [IO.Path]::GetFullPath($install).TrimEnd('\')
    $actualLocation = [IO.Path]::GetFullPath([string]$record.InstallLocation).TrimEnd('\')
    $expectedUninstaller = '"' + (Join-Path $install 'unins000.exe') + '"'
    if ($record.DisplayName -cne "Pepe's Level Tracker version $Version" -or
        $record.DisplayVersion -cne $Version -or $actualLocation -ine $expectedLocation -or
        $record.UninstallString -cne $expectedUninstaller) {
        throw "Qt uninstall metadata mismatch for version $Version."
    }
}
function Get-TreeHashes([string]$Root) {
    $map = [ordered]@{}
    if (-not (Test-Path -LiteralPath $Root)) { return $map }
    $items = @(Get-Item -LiteralPath $Root -Force) + @(Get-ChildItem -LiteralPath $Root -Recurse -Force)
    if ($items | Where-Object { $_.Attributes -band [IO.FileAttributes]::ReparsePoint }) {
        throw 'Refusing to hash a profile containing a reparse point.'
    }
    Get-ChildItem -LiteralPath $Root -File -Recurse -Force | Sort-Object FullName | ForEach-Object {
        $map[$_.FullName.Substring($Root.Length).TrimStart('\')] = (Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256).Hash.ToLowerInvariant()
    }
    return $map
}
function Get-QtProcesses {
    @(Get-CimInstance Win32_Process | Where-Object { $_.ExecutablePath -ieq $exe })
}
function Quote-Argument([string]$Value) { '"' + $Value.Replace('"','\"') + '"' }
function Invoke-Child([string]$Script, [string[]]$Arguments, [string]$Name) {
    $stdout = Join-Path $evidenceRoot "$Name.stdout.json"
    $stderr = Join-Path $evidenceRoot "$Name.stderr.txt"
    $argumentLine = (@('-NoProfile','-ExecutionPolicy','Bypass','-File',(Quote-Argument $Script)) +
        @($Arguments | ForEach-Object { Quote-Argument $_ })) -join ' '
    $child = Start-Process -FilePath (Join-Path $PSHOME 'powershell.exe') -ArgumentList $argumentLine -Wait -PassThru `
        -RedirectStandardOutput $stdout -RedirectStandardError $stderr
    $text = if (Test-Path -LiteralPath $stdout) { Get-Content -LiteralPath $stdout -Raw } else { '' }
    $jsonLine = @($text -split "`r?`n" | Where-Object { $_.TrimStart().StartsWith('{') } | Select-Object -Last 1)
    $payload = $null
    if ($jsonLine.Count -gt 0) { try { $payload = $jsonLine[0] | ConvertFrom-Json } catch {} }
    [pscustomobject]@{ ExitCode=$child.ExitCode; Stdout=$stdout; Stderr=$stderr; Payload=$payload; Text=$text }
}
function Add-Result([string]$Scenario, [string]$Status, [string]$Reason, [object]$Evidence = $null) {
    $script:results.Add([pscustomobject]@{ Scenario=$Scenario; Status=$Status; Reason=$Reason; Evidence=$Evidence })
}
function Test-CleanBaseline([string]$Scenario) {
    $record = Get-ProductRecord
    $run = Get-Run $runName
    $build7 = Get-Run $build7Name
    $legacyExe = Join-Path $env:LOCALAPPDATA 'Programs\WoWForeverLevelTracker\WoWForeverLevelTracker.exe'
    if ((Test-Path -LiteralPath $install) -or $record -or (Test-Path -LiteralPath $profile) -or
        (Test-Path -LiteralPath $legacyProfile) -or $run -or $build7 -or
        @(Get-CimInstance Win32_Process | Where-Object { $_.ExecutablePath -ieq $legacyExe }).Count -gt 0) {
        return "${Scenario} needs a clean disposable baseline. Existing files/Run values/processes were preserved; no cleanup was attempted."
    }
    return $null
}
function Assert-CurrentInstall {
    if (-not (Test-Path -LiteralPath $exe -PathType Leaf)) { throw 'Verified Qt 1.1.0 is not installed in WLTInstallerTest.' }
    if ((Get-FileHash -LiteralPath $exe -Algorithm SHA256).Hash.ToLowerInvariant() -ne $exeHash) { throw 'Installed Qt EXE hash differs from the verified candidate.' }
    if ((Get-Content -LiteralPath (Join-Path $install 'installation-owner.txt') -Raw) -ne 'PepeFeels.WoWForeverLevelTracker.Qt') { throw 'Qt installation owner marker mismatch.' }
    Assert-ProductRecord '1.1.0'
}
function Invoke-Installer([string]$Path, [string]$LogPath) {
    $arguments = ConvertTo-WltWindowsArgumentLine -Arguments @('/VERYSILENT','/SUPPRESSMSGBOXES','/NORESTART',("/LOG=" + $LogPath))
    $p = Start-Process -FilePath $Path -ArgumentList $arguments -Wait -PassThru
    $diagnostics = Get-WltInnoLogDiagnostics -LogPath $LogPath -ExitCode $p.ExitCode
    if ($p.ExitCode -ne 0) {
        throw "Installer exit code $($p.ExitCode): $([IO.Path]::GetFileName($Path)); Inno log: $LogPath; $($diagnostics.DiagnosticLines -join ' | ')"
    }
}
function Invoke-I09 {
    if (-not (Test-Path -LiteralPath $baselineInstaller -PathType Leaf)) { throw 'Verified Build 7 baseline installer is missing from the ISO.' }
    if ((Get-FileHash -LiteralPath $baselineInstaller -Algorithm SHA256).Hash.ToLowerInvariant() -ne $config.baseline_installer_sha256) { throw 'Build 7 baseline installer hash mismatch.' }
    $baselineExeHash = [string]$config.baseline_exe_sha256
    if ($baselineExeHash -notmatch '^[0-9a-f]{64}$') { throw 'Baseline EXE hash configuration is invalid.' }
    Assert-CurrentInstall
    if ((Get-QtProcesses).Count -gt 0) { throw 'Close Qt normally before I09; no process was terminated.' }
    if (Get-Run $build7Name) { throw 'I09 refuses to alter a separate Build 7 Run value.' }
    $profileOwner = Join-Path $profile '.wlt-profile-owner'
    $prefsPath = Join-Path $profile 'gui_preferences.json'
    if (-not (Test-Path -LiteralPath $profileOwner -PathType Leaf) -or
        [Text.Encoding]::ASCII.GetString([IO.File]::ReadAllBytes($profileOwner)) -ne 'WoWForeverLevelTracker.Profile.v2') {
        throw 'I09 requires the correctly owned Qt profile; no profile data was changed.'
    }
    if (-not (Test-Path -LiteralPath $prefsPath -PathType Leaf)) { throw 'I09 preferences are missing.' }
    $prefs = Get-Content -LiteralPath $prefsPath -Raw | ConvertFrom-Json
    if ($prefs.auto_sync -isnot [bool]) { throw 'I09 automatic-sync preference is not a boolean.' }
    if ($prefs.saved_file -and ([string]$prefs.saved_file -notmatch '(?i)Synthetic')) { throw 'I09 refuses a non-synthetic SavedVariables path.' }
    if ($prefs.wow_root -and ([string]$prefs.wow_root -notmatch '(?i)Synthetic')) { throw 'I09 refuses a non-synthetic WoW path.' }
    $profileBefore = Get-TreeHashes $profile
    $profileBeforeJson = ConvertTo-Json $profileBefore -Compress
    $runBefore = Get-Run $runName
    $expectedRun = '"' + $exe + '" --background'
    if ($runBefore -and $runBefore -ne $expectedRun) { throw 'I09 refuses to touch an unrecognized startup command.' }
    $evidence = Join-Path $evidenceRoot 'I09'
    New-Item -ItemType Directory -Path $evidence -Force | Out-Null
    $attemptedBaseline = $false
    $baselineObservedHash = $null
    $baselineError = $null
    try {
        $attemptedBaseline = $true
        Invoke-Installer $baselineInstaller (Join-Path $evidence 'build7-baseline-install.log')
        $baselineObservedHash = (Get-FileHash -LiteralPath $exe -Algorithm SHA256).Hash.ToLowerInvariant()
        if ($baselineObservedHash -ne $baselineExeHash) { throw 'Build 7 baseline EXE hash mismatch after install.' }
        Assert-ProductRecord ([string]$config.baseline_product_version)
        if ((Get-Run $runName) -ne $runBefore) { throw "Prior build changed the user's startup choice." }
        Invoke-Installer $installer (Join-Path $evidence 'run8-current-install.log')
        if ((Get-FileHash -LiteralPath $exe -Algorithm SHA256).Hash.ToLowerInvariant() -ne $exeHash) { throw 'Current Qt EXE hash mismatch after update.' }
        if ((Get-Run $runName) -ne $runBefore) { throw "Current installer changed the user's startup choice." }
        if ((ConvertTo-Json (Get-TreeHashes $profile) -Compress) -ne $profileBeforeJson) { throw 'Qt profile or synthetic preferences changed during package update.' }
        Assert-ProductRecord '1.1.0'
    } catch {
        $baselineError = $_.Exception.Message
    } finally {
        if ($attemptedBaseline -and (-not (Test-Path -LiteralPath $exe) -or
            (Get-FileHash -LiteralPath $exe -Algorithm SHA256).Hash.ToLowerInvariant() -ne $exeHash)) {
            try { Invoke-Installer $installer (Join-Path $evidence 'recovery-current-install.log') }
            catch { throw "I09 failed and current candidate recovery failed. Keep VM offline; diagnostic: $($_.Exception.Message)" }
        }
        if ($attemptedBaseline -and (-not (Test-Path -LiteralPath $exe) -or
            (Get-FileHash -LiteralPath $exe -Algorithm SHA256).Hash.ToLowerInvariant() -ne $exeHash)) {
            throw 'I09 did not restore the verified current Qt candidate.'
        }
    }
    if ($baselineError) { throw $baselineError }
    [pscustomobject]@{
        Status='PASS'; Scope='in-place package replacement from prior Build 7 artifact; both product records are 1.1.0';
        BaselineInstallerSha256=$config.baseline_installer_sha256; BaselineExeSha256=$baselineObservedHash;
        CurrentInstallerSha256=$config.installer_sha256; CurrentExeSha256=$exeHash;
        StartupPreserved=($runBefore -eq (Get-Run $runName)); ProfileHashPreserved=$true; Evidence=$evidence
    }
}

$canonicalOrder = @('I02','I03','I05','I11','I06','I08','I09','I10','I13')
$requested = @($Scenarios | Select-Object -Unique)
$orderedScenarios = @($canonicalOrder | Where-Object { $requested -contains $_ })
$results = [System.Collections.Generic.List[object]]::new()
$stopReason = $null

foreach ($scenario in $orderedScenarios) {
    $preflightArgs = @('-Scenario','AccountCheck','-InstallerSha256',$installerHash,'-ExpectedExeSha256',$exeHash)
    $preflight = Invoke-Child $acceptance $preflightArgs ("$scenario-account")
    if ($preflight.ExitCode -ne 0 -or -not $preflight.Payload -or $preflight.Payload.Status -ne 'PASS') {
        Add-Result $scenario 'BLOCKED' 'Account/session/hash/offline preflight failed. No scenario was started.' @{ stdout=$preflight.Stdout; stderr=$preflight.Stderr }
        $stopReason = 'Per-scenario AccountCheck failed.'
        break
    }

    $missingApproval = @()
    if (-not $ApproveTestMutations) { $missingApproval += '-ApproveTestMutations' }
    if ($scenario -in @('I02','I03','I06','I08','I09','I10','I13') -and -not $ApproveInstallerChanges) { $missingApproval += '-ApproveInstallerChanges' }
    if ($scenario -in @('I03','I06','I08','I13') -and -not $ApproveRegistryChanges) { $missingApproval += '-ApproveRegistryChanges' }
    if ($scenario -in @('I05','I10') -and -not $ApproveProcessTermination) { $missingApproval += '-ApproveProcessTermination' }
    if ($scenario -eq 'I09' -and -not $ApproveInstallerDowngrade) { $missingApproval += '-ApproveInstallerDowngrade' }
    if ($scenario -eq 'I11' -and -not $ApproveAddonInstall) { $missingApproval += '-ApproveAddonInstall' }
    if ($scenario -eq 'I13' -and -not $ApproveUninstall) { $missingApproval += '-ApproveUninstall' }
    if ($missingApproval.Count -gt 0) {
        Add-Result $scenario 'BLOCKED' ('Required explicit approval switch(es) missing: ' + ($missingApproval -join ', '))
        continue
    }

    if ($scenario -in @('I02','I03','I08','I10')) {
        $cleanError = Test-CleanBaseline $scenario
        if ($cleanError) { Add-Result $scenario 'BLOCKED' $cleanError; continue }
    } elseif ($scenario -in @('I05','I06','I09','I11','I13')) {
        try { Assert-CurrentInstall }
        catch { Add-Result $scenario 'BLOCKED' $_.Exception.Message; continue }
    }

    if ($scenario -in @('I05','I06','I09','I13') -and (Get-QtProcesses).Count -gt 0) {
        Add-Result $scenario 'BLOCKED' 'Close the Qt app normally before installer/process scenario; no process was terminated.'
        continue
    }
    if ($scenario -eq 'I06') {
        $requiredOn = '"' + $exe + '" --background'
        if ((Get-Run $runName) -ne $requiredOn) { Add-Result $scenario 'BLOCKED' 'I06 ON-preservation case requires the current Qt startup value to be ON.'; continue }
    }

    try {
        if ($scenario -eq 'I09') {
            $evidence = Invoke-I09
            Add-Result $scenario $evidence.Status $evidence.Scope $evidence
            continue
        }
        if ($scenario -eq 'I11') {
            $child = Invoke-Child $addonRunner @('-ApproveAddonInstall') 'I11-addon-install'
        } else {
            $childArgs = @('-Scenario',$scenario,'-InstallerSha256',$installerHash,'-ExpectedExeSha256',$exeHash)
            if ($ApproveTestMutations) { $childArgs += '-ApproveTestMutations' }
            if ($ApproveRegistryChanges) { $childArgs += '-ApproveRegistryChanges' }
            if ($ApproveProcessTermination) { $childArgs += '-ApproveProcessTermination' }
            if ($ApproveUninstall) { $childArgs += '-ApproveUninstall' }
            $child = Invoke-Child $acceptance $childArgs $scenario
        }
        if ($child.Payload -and $child.Payload.Status -eq 'BLOCKED') {
            Add-Result $scenario 'BLOCKED' $child.Payload.Error @{ stdout=$child.Stdout; stderr=$child.Stderr }
            continue
        }
        if ($child.ExitCode -ne 0 -or -not $child.Payload -or $child.Payload.Status -ne 'PASS') {
            Add-Result $scenario 'FAIL' ($(if ($child.Payload.Error) { $child.Payload.Error } else { 'Scenario failed or returned no valid JSON result.' })) @{ stdout=$child.Stdout; stderr=$child.Stderr }
            if ($scenario -in @('I06','I09')) {
                try {
                    Assert-CurrentInstall
                    $expectedRun = '"' + $exe + '" --background'
                    $currentRun = Get-Run $runName
                    if ($currentRun -ne $expectedRun -and $null -ne $currentRun) { throw 'Unrecognized Qt Run value remains.' }
                    if ((Get-QtProcesses).Count -gt 0) { throw 'Qt process remains active after failed installer scenario.' }
                    Add-Result ($scenario + '-continuation-check') 'PASS' 'Failure retained in report; verified current install, recognized Run state and no running Qt process allow independent scenarios.'
                    continue
                } catch {
                    $stopReason = "Unexpected failure in $scenario left an unverified environment: $($_.Exception.Message)"
                    break
                }
            }
            $stopReason = "Unexpected failure in $scenario; later scenarios were not run."
            break
        }
        Add-Result $scenario 'PASS' 'Scenario returned PASS.' $child.Payload
    } catch {
        Add-Result $scenario 'FAIL' $_.Exception.Message
        $stopReason = "Unexpected failure in $scenario; later scenarios were not run."
        break
    }
}

if ($stopReason) {
    foreach ($scenario in $orderedScenarios) {
        if (-not ($results | Where-Object Scenario -eq $scenario)) { Add-Result $scenario 'BLOCKED' $stopReason }
    }
}
$failCount = @($results | Where-Object Status -eq 'FAIL').Count
$blockedCount = @($results | Where-Object Status -eq 'BLOCKED').Count
$overall = if ($failCount) { 'FAIL' } elseif ($blockedCount) { 'BLOCKED' } else { 'PASS' }
$summary = [ordered]@{
    Schema=1; CreatedUtc=[DateTime]::UtcNow.ToString('o'); Overall=$overall
    Account=$env:USERNAME; EvidenceRoot=$evidenceRoot; InstallerSha256=$config.installer_sha256
    ExeSha256=$config.exe_sha256; BaselineInstallerSha256=$config.baseline_installer_sha256
    StopReason=$stopReason; Results=@($results)
}
$summaryPath = Join-Path $evidenceRoot 'suite-summary.json'
$summary | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $summaryPath -Encoding UTF8
$summary | ConvertTo-Json -Depth 8
Write-Host "Evidence: $summaryPath"
if ($overall -eq 'FAIL') { exit 1 }
if ($overall -eq 'BLOCKED') { exit 3 }
