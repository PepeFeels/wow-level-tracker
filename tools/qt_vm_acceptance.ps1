param(
    [Parameter(Mandatory = $true)]
    [ValidateSet('AccountCheck','I01','I02','I03','I05','I06','I08','I09','I10','I13')]
    [string]$Scenario,
    [Parameter(Mandatory = $true)]
    [string]$InstallerSha256,
    [Parameter(Mandatory = $true)]
    [string]$ExpectedExeSha256,
    [switch]$ApproveTestMutations,
    [switch]$ApproveRegistryChanges,
    [switch]$ApproveProcessTermination,
    [switch]$ApproveUninstall
)

$ErrorActionPreference = 'Stop'
$hashPattern = '^[0-9a-fA-F]{64}$'
if ($InstallerSha256 -notmatch $hashPattern -or $ExpectedExeSha256 -notmatch $hashPattern) {
    throw 'Acceptance hash configuration is missing or invalid; no installation was started.'
}
$configPath = Join-Path $PSScriptRoot 'acceptance-config.json'
if (-not (Test-Path -LiteralPath $configPath -PathType Leaf)) {
    throw 'Acceptance configuration file is missing; no installation was started.'
}
try { $config = Get-Content -LiteralPath $configPath -Raw | ConvertFrom-Json }
catch { throw 'Acceptance configuration file is invalid; no installation was started.' }
if ($config.schema -ne 1 -or $config.product_version -ne '1.1.0' -or
    $config.installer_sha256 -notmatch $hashPattern -or $config.exe_sha256 -notmatch $hashPattern -or
    $config.installer_sha256.ToLowerInvariant() -ne $InstallerSha256.ToLowerInvariant() -or
    $config.exe_sha256.ToLowerInvariant() -ne $ExpectedExeSha256.ToLowerInvariant()) {
    throw 'Acceptance configuration does not match the supplied hashes; no installation was started.'
}
$installerHash = $InstallerSha256.ToLowerInvariant()
$expectedExeHash = $ExpectedExeSha256.ToLowerInvariant()
$installer = Join-Path $PSScriptRoot 'PepeLevelTrackerQt-1.1.0-Setup.exe'
$runKey = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Run'
$runName = 'WoWForeverLevelTracker'
$build7Name = 'WoWForeverLevelTrackerBuild7'
$install = Join-Path $env:LOCALAPPDATA 'Programs\PepeLevelTrackerQt'
$exe = Join-Path $install 'PepeLevelTrackerQt.exe'
$legacyExe = Join-Path $env:LOCALAPPDATA 'Programs\WoWForeverLevelTracker\WoWForeverLevelTracker.exe'
$profile = Join-Path $env:LOCALAPPDATA 'WoWForeverLevelTracker'
$legacyProfile = Join-Path $env:LOCALAPPDATA 'WoWLevelTracker'
$evidence = Join-Path $env:LOCALAPPDATA 'WLT-AcceptanceEvidence'
$identityVerifier = Join-Path $PSScriptRoot 'identity.ps1'
if (-not (Test-Path -LiteralPath $identityVerifier -PathType Leaf)) {
    throw 'Identity verifier is missing; no installation was started.'
}
. $identityVerifier
$acceptanceChecks = Join-Path $PSScriptRoot 'checks.ps1'
if (-not (Test-Path -LiteralPath $acceptanceChecks -PathType Leaf)) {
    throw 'Acceptance checks module is missing; no installation was started.'
}
. $acceptanceChecks
$installerDiagnosticsPath = Join-Path $PSScriptRoot 'installer-diagnostics.ps1'
if (-not (Test-Path -LiteralPath $installerDiagnosticsPath -PathType Leaf)) {
    throw 'Installer diagnostics module is missing; no installation was started.'
}
. $installerDiagnosticsPath

function Assert([bool]$Condition, [string]$Message) {
    if (-not $Condition) { throw $Message }
}

function Get-Run([string]$Name) {
    try { return (Get-ItemPropertyValue -LiteralPath $runKey -Name $Name -ErrorAction Stop) }
    catch [System.Management.Automation.ItemNotFoundException] { return $null }
    catch [System.Management.Automation.PSArgumentException] { return $null }
}

function Set-Run([string]$Name, [string]$Value) {
    New-Item -Path $runKey -Force | Out-Null
    New-ItemProperty -LiteralPath $runKey -Name $Name -Value $Value -PropertyType String -Force | Out-Null
}

function Remove-Run([string]$Name) {
    Remove-ItemProperty -LiteralPath $runKey -Name $Name -ErrorAction SilentlyContinue
}

function Hash-Tree([string]$Root) {
    if (-not (Test-Path -LiteralPath $Root)) { return @{} }
    $result = [ordered]@{}
    Get-ChildItem -LiteralPath $Root -File -Recurse -Force | Sort-Object FullName | ForEach-Object {
        $relative = $_.FullName.Substring($Root.Length).TrimStart('\')
        $result[$relative] = (Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256).Hash.ToLowerInvariant()
    }
    return $result
}

function Assert-No-Reparse([string]$Root) {
    if (-not (Test-Path -LiteralPath $Root)) { return }
    $items = @(Get-Item -LiteralPath $Root -Force) + @(Get-ChildItem -LiteralPath $Root -Recurse -Force)
    Assert (-not ($items | Where-Object { $_.Attributes -band [IO.FileAttributes]::ReparsePoint })) "Reparse point found under $Root"
}

function Assert-CleanProductBaseline([string]$ScenarioName) {
    Assert (-not (Test-Path -LiteralPath $install)) "$ScenarioName requires an empty Qt install directory; no files were changed."
    Assert (-not (Test-Path -LiteralPath $profile)) "$ScenarioName requires no existing Qt profile; no profile was changed."
    Assert (-not (Test-Path -LiteralPath $legacyProfile)) "$ScenarioName requires no legacy profile; no profile was changed."
    Assert ($null -eq (Get-Run $runName)) "$ScenarioName refuses an existing shared Qt/legacy Run value."
    Assert ($null -eq (Get-Run $build7Name)) "$ScenarioName refuses an existing Build 7 Run value."
    $uninstallRoot = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall'
    $matches = @()
    if (Test-Path -LiteralPath $uninstallRoot) {
        $matches = @(Get-ChildItem -LiteralPath $uninstallRoot -ErrorAction SilentlyContinue | ForEach-Object {
            $p = Get-ItemProperty -LiteralPath $_.PSPath -ErrorAction SilentlyContinue
            if ($_.PSChildName -eq 'PepeFeels.WoWForeverLevelTracker.Qt_is1' -or
                ($p.DisplayName -is [string] -and $p.DisplayName -like "Pepe's Level Tracker*")) { $_ }
        })
    }
    Assert ($matches.Count -eq 0) "$ScenarioName found an existing Qt uninstall record; no installation was started."
}

function Assert-CurrentQtInstall {
    Assert (Test-Path -LiteralPath $exe -PathType Leaf) 'Current verified Qt installation is required.'
    Assert ((Get-FileHash -LiteralPath $exe -Algorithm SHA256).Hash.ToLowerInvariant() -eq $expectedExeHash) 'Existing Qt EXE is not the verified candidate.'
    Assert ((Get-Content -LiteralPath (Join-Path $install 'installation-owner.txt') -Raw) -eq 'PepeFeels.WoWForeverLevelTracker.Qt') 'Existing Qt owner marker mismatch.'
    Assert-No-Reparse $install
}

function Invoke-Setup([string[]]$Extra = @()) {
    $log = Join-Path $evidence ("setup-$Scenario-" + [guid]::NewGuid().ToString('N') + '.log')
    $arguments = @('/VERYSILENT','/SUPPRESSMSGBOXES','/NORESTART',("/LOG=" + $log)) + $Extra
    $argumentLine = ConvertTo-WltWindowsArgumentLine -Arguments $arguments
    $process = Start-Process -FilePath $installer -ArgumentList $argumentLine -Wait -PassThru
    $diagnostics = Get-WltInnoLogDiagnostics -LogPath $log -ExitCode $process.ExitCode
    if ($process.ExitCode -ne 0) {
        $detail = $diagnostics.DiagnosticLines -join ' | '
        throw "Setup exit code $($process.ExitCode); Inno log: $log; $detail"
    }
    return $log
}

function Invoke-Uninstall {
    $uninstaller = Get-ChildItem -LiteralPath $install -Filter 'unins*.exe' -File | Select-Object -First 1
    Assert ($null -ne $uninstaller) 'Uninstaller missing'
    $log = Join-Path $evidence ("uninstall-$Scenario-" + [guid]::NewGuid().ToString('N') + '.log')
    $arguments = ConvertTo-WltWindowsArgumentLine -Arguments @('/VERYSILENT','/SUPPRESSMSGBOXES','/NORESTART',("/LOG=" + $log))
    $process = Start-Process -FilePath $uninstaller.FullName -ArgumentList $arguments -Wait -PassThru
    $diagnostics = Get-WltInnoLogDiagnostics -LogPath $log -ExitCode $process.ExitCode
    if ($process.ExitCode -ne 0) {
        $detail = $diagnostics.DiagnosticLines -join ' | '
        throw "Uninstall exit code $($process.ExitCode); Inno log: $log; $detail"
    }
    return $log
}

function Install-Assertions([bool]$StartupExpected) {
    Assert (Test-Path -LiteralPath $exe -PathType Leaf) 'Installed executable missing'
    Assert-No-Reparse $install
    Assert ((Get-Content -LiteralPath (Join-Path $install 'installation-owner.txt') -Raw) -eq 'PepeFeels.WoWForeverLevelTracker.Qt') 'Owner marker mismatch'
    Assert ((Get-FileHash -LiteralPath $exe -Algorithm SHA256).Hash.ToLowerInvariant() -eq $expectedExeHash) 'Installed EXE hash mismatch'
    $version = (& $exe --version | Out-String).Trim()
    Assert ($LASTEXITCODE -eq 0 -and $version -eq '1.1.0') 'Installed version check failed'
    $expectedRun = '"' + $exe + '" --background'
    if ($StartupExpected) { Assert ((Get-Run $runName) -eq $expectedRun) 'Expected Qt startup value missing' }
    else { Assert ($null -eq (Get-Run $runName)) 'Startup value should be absent' }
    $uninstallRoot = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall'
    $uninstallRecords = @(Get-ChildItem -LiteralPath $uninstallRoot -ErrorAction SilentlyContinue | ForEach-Object {
        $properties = Get-ItemProperty -LiteralPath $_.PSPath -ErrorAction SilentlyContinue
        [pscustomobject]@{
            KeyName = $_.PSChildName
            DisplayName = $properties.DisplayName
            DisplayVersion = $properties.DisplayVersion
            InstallLocation = $properties.InstallLocation
            UninstallString = $properties.UninstallString
        }
    })
    $expectedUninstallString = '"' + (Join-Path $install 'unins000.exe') + '"'
    Assert-WltUninstallRecord `
        -Entries $uninstallRecords `
        -ExpectedProductId 'PepeFeels.WoWForeverLevelTracker.Qt_is1' `
        -ExpectedDisplayName "Pepe's Level Tracker version 1.1.0" `
        -ExpectedDisplayVersion '1.1.0' `
        -ExpectedInstallLocation $install `
        -ExpectedUninstallString $expectedUninstallString
    $shortcut = Join-Path $env:APPDATA "Microsoft\Windows\Start Menu\Programs\Pepe's Level Tracker\Pepe's Level Tracker.lnk"
    Assert (Test-Path -LiteralPath $shortcut -PathType Leaf) 'Start menu shortcut missing'
}

function Account-Assertions {
    $identity = [Security.Principal.WindowsIdentity]::GetCurrent()
    $identitySid = $identity.User.Value
    $expectedSid = 'S-1-5-21-3273324624-4230633670-2407124824-1002'
    $hkuPath = "Registry::HKEY_USERS\$identitySid"
    $profileListKey = "HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion\ProfileList\$identitySid"
    $profileList = Get-ItemProperty -LiteralPath $profileListKey -Name ProfileImagePath -ErrorAction SilentlyContinue
    $canonicalHkcuName = [WltCurrentUserRegistry]::GetCanonicalCurrentUserKeyName()
    Assert-WltInteractiveIdentity `
        -ExpectedUsername 'WLTInstallerTest' `
        -ExpectedSid $expectedSid `
        -CurrentUsername $env:USERNAME `
        -CurrentSid $identitySid `
        -UserHiveLoaded (Test-Path -LiteralPath $hkuPath) `
        -CurrentHkcuCanonicalName $canonicalHkcuName `
        -UserProfile $env:USERPROFILE `
        -ProfileListImagePath ([Environment]::ExpandEnvironmentVariables([string]$profileList.ProfileImagePath)) `
        -ExpectedProfile 'C:\Users\WLTInstallerTest'
    $principal = [Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()
    Assert (-not $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) 'Test process is elevated or administrative'
    Assert ((Get-CimInstance Win32_Process -Filter "ProcessId=$PID").SessionId -ne 0) 'Acceptance is not running in an interactive session'
    $adminSid = New-Object Security.Principal.SecurityIdentifier('S-1-5-32-544')
    $admin = $adminSid.Translate([Security.Principal.NTAccount]).Value.Split('\')[-1]
    $members = @(net.exe localgroup $admin)
    Assert (-not ($members -match '^WLTInstallerTest$')) 'Test account belongs to Administrators'
    Assert ((Get-NetAdapter -ErrorAction SilentlyContinue | Where-Object Status -eq 'Up').Count -eq 0) 'Guest network adapter is up'
    Assert (-not (Get-CimInstance Win32_Process | Where-Object { $_.ExecutablePath -ieq $legacyExe })) 'Legacy Tk process is running in WLTInstallerTest'
}

$result = [ordered]@{ Scenario=$Scenario; Status='PASS'; Account=$env:USERNAME; Checks=@() }
try {
    Account-Assertions
    Assert ((Get-FileHash -LiteralPath $installer -Algorithm SHA256).Hash.ToLowerInvariant() -eq $installerHash) 'Installer hash mismatch in guest'
    if ($Scenario -ne 'AccountCheck' -and -not $ApproveTestMutations) {
        $result.Status = 'BLOCKED'
        $result.Error = 'Explicit -ApproveTestMutations is required; no scenario changes were made.'
    } elseif ($Scenario -in @('I05','I10') -and -not $ApproveProcessTermination) {
        $result.Status = 'BLOCKED'
        $result.Error = 'Explicit -ApproveProcessTermination is required; no process was started or stopped.'
    } elseif ($Scenario -in @('I03','I06','I08') -and -not $ApproveRegistryChanges) {
        $result.Status = 'BLOCKED'
        $result.Error = 'Explicit -ApproveRegistryChanges is required; no Run value was written or removed.'
    } elseif ($Scenario -eq 'I13' -and -not $ApproveUninstall) {
        $result.Status = 'BLOCKED'
        $result.Error = 'Explicit -ApproveUninstall is required; no uninstall was started.'
    } elseif ($Scenario -eq 'I09') {
        $result.Status = 'BLOCKED'
        $result.Error = 'The legacy I09 branch is disabled. Use suite.ps1, which verifies the prior package, runs I09, and restores the current candidate.'
    }
    if ($result.Status -eq 'BLOCKED') {
        $result | ConvertTo-Json -Depth 6 -Compress
        exit 3
    }
    New-Item -ItemType Directory -Path $evidence -Force | Out-Null
    $result.Checks += 'standard-account;non-elevated;offline;installer-hash'

    switch ($Scenario) {
        'AccountCheck' { $result.Checks += 'account-ready' }
        'I01' {
            Assert (-not (Test-Path -LiteralPath $install)) 'Install directory is not clean'
            Assert (-not (Test-Path -LiteralPath $profile)) 'Qt profile is not clean'
            Assert (-not (Test-Path -LiteralPath $legacyProfile)) 'Legacy profile exists; clean test precondition failed'
            Assert (-not (Get-CimInstance Win32_Process | Where-Object { $_.ExecutablePath -ieq $legacyExe })) 'Legacy Tk instance is running in the test account'
            $sentinel = Join-Path $env:USERPROFILE 'Documents\SyntheticGame\Interface\AddOns\ForeignAddon\sentinel.txt'
            New-Item -ItemType Directory -Path (Split-Path $sentinel) -Force | Out-Null
            [IO.File]::WriteAllText($sentinel, 'foreign-sentinel', [Text.Encoding]::ASCII)
            $before = (Get-FileHash -LiteralPath $sentinel -Algorithm SHA256).Hash
            Invoke-Setup | Out-Null
            Install-Assertions $true
            Assert (-not (Test-Path -LiteralPath $profile)) 'Fresh Qt profile was created before the app first start'
            $preferencePath = Join-Path $profile 'gui_preferences.json'
            Assert (-not (Test-Path -LiteralPath $preferencePath)) 'Fresh profile already had preferences before first app start'
            $application = Start-Process -FilePath $exe -WorkingDirectory $install -PassThru
            $deadline = [DateTime]::UtcNow.AddSeconds(30)
            while (-not (Test-Path -LiteralPath $preferencePath -PathType Leaf) -and [DateTime]::UtcNow -lt $deadline) {
                Start-Sleep -Milliseconds 250
            }
            Assert (Test-Path -LiteralPath $preferencePath -PathType Leaf) 'Normal app startup did not initialize fresh-profile preferences'
            Assert-WltAutoSyncPreference -PreferencePath $preferencePath -ExpectedValue $true
            $preferences = Get-Content -LiteralPath $preferencePath -Raw | ConvertFrom-Json
            Assert ([string]::IsNullOrEmpty($preferences.saved_file)) 'Fresh test profile unexpectedly has a SavedVariables file configured'
            $appProcesses = @(Get-CimInstance Win32_Process | Where-Object { $_.ExecutablePath -ieq $exe })
            Assert ($appProcesses.Count -gt 0) 'Installed Qt app did not remain running after normal launch'
            Assert (-not (Get-CimInstance Win32_Process | Where-Object { $_.ExecutablePath -ieq $legacyExe })) 'Legacy Tk instance is running after Qt launch'
            $capture = Join-Path $evidence 'I01-ui.png'
            $ui = Start-Process -FilePath $exe -ArgumentList @('--capture-ui', $capture) -Wait -PassThru
            Assert ($ui.ExitCode -eq 0 -and (Test-Path -LiteralPath $capture)) 'Frozen UI capture smoke failed'
            Assert-WltAutoSyncPreference -PreferencePath $preferencePath -ExpectedValue $true
            Assert ((Get-FileHash -LiteralPath $sentinel -Algorithm SHA256).Hash -eq $before) 'Foreign game sentinel changed'
            $result.OsProcessCount = $appProcesses.Count
            $result.Checks += 'fresh-install;per-user-path;owner;startup-default-on;autosync-default-on-after-normal-first-start;exact-uninstall-record;shortcut;foreign-sentinel;ui-capture;no-legacy-process'
        }
        'I02' {
            Assert-CleanProductBaseline $Scenario
            Invoke-Setup @('/MERGETASKS=!autostart') | Out-Null
            Install-Assertions $false
            Assert (-not (Test-Path -LiteralPath $profile)) 'Silent setup created a profile'
            $result.Checks += 'fresh-install-startup-off;no-duplicate;no-profile'
        }
        'I03' {
            Assert-CleanProductBaseline $Scenario
            $foreign = 'C:\SyntheticForeign\foreign.exe --background'
            Set-Run $runName $foreign
            Invoke-Setup | Out-Null
            Assert ((Get-Run $runName) -eq $foreign) 'Foreign startup value changed'
            Assert (Test-Path -LiteralPath $exe) 'Qt was not installed beside preserved foreign entry'
            $result.Checks += 'foreign-run-preserved;qt-installed;autostart-not-claimed'
        }
        'I05' {
            Assert-CurrentQtInstall
            $expectedRun = '"' + $exe + '" --background'
            Assert ((Get-Run $runName) -eq $expectedRun) 'I05 requires the verified Qt background Run value; no installer was started.'
            Assert (@(Get-CimInstance Win32_Process | Where-Object { $_.ExecutablePath -ieq $exe }).Count -eq 0) 'Close Qt normally before I05; no process was terminated.'
            $first = Start-Process -FilePath $exe -ArgumentList '--background' -PassThru
            Start-Sleep -Seconds 5
            $second = Start-Process -FilePath $exe -ArgumentList '--background' -Wait -PassThru
            Start-Sleep -Seconds 3
            $processes = @(Get-CimInstance Win32_Process | Where-Object { $_.ExecutablePath -eq $exe })
            $ids = @($processes.ProcessId)
            $roots = @($processes | Where-Object { $ids -notcontains $_.ParentProcessId })
            Assert ($roots.Count -eq 1) "Expected one logical Qt process tree, found $($roots.Count)"
            Assert ($second.ExitCode -eq 0) 'Repeated start did not exit cleanly'
            $tk = @(Get-CimInstance Win32_Process | Where-Object { $_.Name -eq 'WoWForeverLevelTracker.exe' })
            Assert ($tk.Count -eq 0) 'Tk process exists in standard-account scenario'
            foreach ($process in $processes) {
                Stop-Process -Id $process.ProcessId -Force -ErrorAction Stop
            }
            Start-Sleep -Seconds 2
            Assert (@(Get-CimInstance Win32_Process | Where-Object { $_.ExecutablePath -ieq $exe }).Count -eq 0) 'Qt process tree did not exit after approved cleanup'
            $result.OsProcessCount = $processes.Count
            $result.LogicalRootCount = $roots.Count
            $result.Checks += 'existing-verified-install;autostart-on;no-repair-run;background-start;single-logical-instance;repeat-start;no-tk'
        }
        'I06' {
            Assert-CurrentQtInstall
            Assert (@(Get-CimInstance Win32_Process | Where-Object { $_.ExecutablePath -ieq $exe }).Count -eq 0) 'Close Qt normally before I06; no process was terminated.'
            $originalRun = Get-Run $runName
            $expectedQtRun = '"' + $exe + '" --background'
            Assert ($originalRun -eq $expectedQtRun) 'I06 requires startup ON at entry; no repair was started.'
            try {
                Invoke-Setup | Out-Null
                Install-Assertions $true
                Invoke-Setup | Out-Null
                Install-Assertions $true
                Remove-Run $runName
                Invoke-Setup | Out-Null
                Install-Assertions $false
            } finally {
                $currentRun = Get-Run $runName
                if ($null -eq $currentRun -or $currentRun -eq $expectedQtRun) {
                    Set-Run $runName $originalRun
                } else {
                    throw 'Startup changed to an unrecognized value; it was preserved and I06 stopped.'
                }
            }
            Install-Assertions $true
            $result.Checks += 'repair-preserves-on;repair-preserves-off;original-startup-restored'
        }
        'I08' {
            Assert-CleanProductBaseline $Scenario
            Set-Run $build7Name 'C:\SyntheticBuild7\WoWForeverLevelTracker.exe --background'
            Invoke-Setup | Out-Null
            Assert ($null -eq (Get-Run $runName)) 'Qt startup created beside Build 7'
            Assert ((Get-Run $build7Name) -like 'C:\SyntheticBuild7*') 'Build 7 entry changed'
            $result.Checks += 'build7-preserved;dual-autostart-prevented'
        }
        'I09' {
            New-Item -ItemType Directory -Path $profile -Force | Out-Null
            [IO.File]::WriteAllText((Join-Path $profile '.wlt-profile-owner'),'WoWForeverLevelTracker.Product',[Text.Encoding]::ASCII)
            [IO.File]::WriteAllText((Join-Path $profile 'gui_preferences.json'),'{"saved_file":"C:\\Synthetic\\GuildLevelTracker.lua","auto_sync":false}',[Text.Encoding]::UTF8)
            [IO.File]::WriteAllBytes((Join-Path $profile 'synthetic.dpapi'),[byte[]](1,2,3,4,5,6,7,8))
            $before = Hash-Tree $profile
            Invoke-Setup @('/MERGETASKS=!autostart') | Out-Null
            Invoke-Setup | Out-Null
            $after = Hash-Tree $profile
            Assert ((ConvertTo-Json $before -Compress) -eq (ConvertTo-Json $after -Compress)) 'Qt profile or synthetic secret fixture changed'
            Assert ($null -eq (Get-Run $runName)) 'Explicit startup OFF was not preserved'
            $result.Checks += 'profile-hash-preserved;synthetic-secret-hash-preserved;autosync-off-bytes-preserved;startup-off-preserved'
        }
        'I10' {
            Assert-CleanProductBaseline $Scenario
            New-Item -ItemType Directory -Path $legacyProfile -Force | Out-Null
            $saved = Join-Path $env:USERPROFILE 'Documents\SyntheticLegacy\GuildLevelTracker.lua'
            New-Item -ItemType Directory -Path (Split-Path $saved) -Force | Out-Null
            [IO.File]::WriteAllText($saved,'GuildLevelTrackerDB = {}',[Text.Encoding]::UTF8)
            $prefs = @{saved_file=$saved;auto_sync=$false} | ConvertTo-Json -Compress
            [IO.File]::WriteAllText((Join-Path $legacyProfile 'gui_preferences.json'),$prefs,[Text.Encoding]::UTF8)
            [IO.File]::WriteAllBytes((Join-Path $legacyProfile 'synthetic-credential.dpapi'),[byte[]](9,8,7,6))
            $before = Hash-Tree $legacyProfile
            Invoke-Setup @('/MERGETASKS=!autostart') | Out-Null
            $app = Start-Process -FilePath $exe -PassThru
            Start-Sleep -Seconds 5
            foreach ($process in @(Get-CimInstance Win32_Process | Where-Object { $_.ExecutablePath -ieq $exe })) {
                Stop-Process -Id $process.ProcessId -Force -ErrorAction Stop
            }
            Assert (@(Get-CimInstance Win32_Process | Where-Object { $_.ExecutablePath -ieq $exe }).Count -eq 0) 'Qt process tree did not exit after approved cleanup'
            $after = Hash-Tree $legacyProfile
            Assert ((ConvertTo-Json $before -Compress) -eq (ConvertTo-Json $after -Compress)) 'Legacy profile changed'
            $qtPrefs = Get-Content -LiteralPath (Join-Path $profile 'gui_preferences.json') -Raw | ConvertFrom-Json
            Assert ($qtPrefs.saved_file -eq $saved -and $qtPrefs.auto_sync -eq $false) 'Non-secret legacy preferences were not read correctly'
            Assert (-not (Test-Path -LiteralPath (Join-Path $profile 'synthetic-credential.dpapi'))) 'Synthetic credential fixture was imported'
            $result.Checks += 'legacy-profile-byte-identical;non-secret-fallback;credential-file-not-imported'
        }
        'I13' {
            Assert-CurrentQtInstall
            Assert (@(Get-CimInstance Win32_Process | Where-Object { $_.ExecutablePath -ieq $exe }).Count -eq 0) 'Close Qt normally before I13; no process was terminated.'
            Assert-No-Reparse $profile
            Assert ((Get-Content -LiteralPath (Join-Path $profile '.wlt-profile-owner') -Raw) -eq 'WoWForeverLevelTracker.Profile.v2') 'I13 requires a correctly owned Qt profile; no profile was changed.'
            $profileBefore = Hash-Tree $profile
            $runBefore = Get-Run $runName
            $expectedRun = '"' + $exe + '" --background'
            Assert ($null -eq $runBefore -or $runBefore -eq $expectedRun) 'I13 refuses an unrecognized Run value.'
            Invoke-Setup | Out-Null
            Install-Assertions ($runBefore -eq $expectedRun)
            $gameRoot = Join-Path $env:USERPROFILE ('Documents\SyntheticGame-I13-' + [guid]::NewGuid().ToString('N'))
            $game = Join-Path $gameRoot 'WTF\Account\Synthetic\SavedVariables\sentinel.lua'
            New-Item -ItemType Directory -Path (Split-Path $game) -Force | Out-Null
            [IO.File]::WriteAllText($game,'saved-variables-sentinel',[Text.Encoding]::ASCII)
            $gameBefore = (Get-FileHash -LiteralPath $game -Algorithm SHA256).Hash
            Invoke-Uninstall | Out-Null
            Assert (-not (Test-Path -LiteralPath $exe)) 'Product executable remained after uninstall'
            Assert ($null -eq (Get-Run $runName)) 'Owned Qt startup remained after uninstall'
            Assert ((ConvertTo-Json $profileBefore -Compress) -eq (ConvertTo-Json (Hash-Tree $profile) -Compress)) 'Profile changed during default uninstall'
            Assert ((Get-FileHash -LiteralPath $game -Algorithm SHA256).Hash -eq $gameBefore) 'SavedVariables sentinel changed'
            $result.Checks += 'default-uninstall;profile-preserved;savedvariables-preserved;owned-run-removed'
        }
    }
} catch {
    $result.Status = 'FAIL'
    $result.Error = $_.Exception.Message
}
$result | ConvertTo-Json -Depth 6 -Compress
if ($result.Status -ne 'PASS') { exit 1 }
