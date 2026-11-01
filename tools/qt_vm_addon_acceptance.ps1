param(
    [switch]$ApproveAddonInstall
)

$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'identity.ps1')
$result = [ordered]@{ Scenario='I11'; Status='BLOCKED'; Checks=@(); Evidence=$null }

function Assert([bool]$Condition, [string]$Message) { if (-not $Condition) { throw $Message } }
function Get-TreeHashes([string]$Root) {
    $map = [ordered]@{}
    Get-ChildItem -LiteralPath $Root -File -Recurse -Force | Sort-Object FullName | ForEach-Object {
        $relative = $_.FullName.Substring($Root.Length).TrimStart('\')
        $map[$relative] = (Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256).Hash.ToLowerInvariant()
    }
    return $map
}
function Get-QtProcesses([string]$Path) {
    @(Get-CimInstance Win32_Process | Where-Object { $_.ExecutablePath -ieq $Path })
}

try {
    if (-not $ApproveAddonInstall) { throw 'BLOCKED: pass -ApproveAddonInstall to allow writes only inside the synthetic WoW fixture.' }
    $configPath = Join-Path $PSScriptRoot 'acceptance-config.json'
    $config = Get-Content -LiteralPath $configPath -Raw | ConvertFrom-Json
    Assert ($config.schema -eq 1 -and $config.product_version -eq '1.1.0') 'Acceptance config identity mismatch.'
    Assert ((Get-FileHash -LiteralPath (Join-Path $PSScriptRoot 'PepeLevelTrackerQt-1.1.0-Setup.exe') -Algorithm SHA256).Hash.ToLowerInvariant() -eq $config.installer_sha256) 'Current installer hash mismatch.'

    $install = Join-Path $env:LOCALAPPDATA 'Programs\PepeLevelTrackerQt'
    $exe = Join-Path $install 'PepeLevelTrackerQt.exe'
    Assert ((Get-FileHash -LiteralPath $exe -Algorithm SHA256).Hash.ToLowerInvariant() -eq $config.exe_sha256) 'Installed Qt EXE is not the verified candidate.'
    Assert ((Get-Content -LiteralPath (Join-Path $install 'installation-owner.txt') -Raw) -eq 'PepeFeels.WoWForeverLevelTracker.Qt') 'Qt installation owner marker mismatch.'

    $identity = [Security.Principal.WindowsIdentity]::GetCurrent()
    $principal = [Security.Principal.WindowsPrincipal]$identity
    Assert ($env:USERNAME -ieq 'WLTInstallerTest') 'Wrong Windows test account.'
    $localTestUser = Get-LocalUser -Name 'WLTInstallerTest' -ErrorAction Stop
    Assert ($identity.User.Value -eq $localTestUser.SID.Value) 'Process SID does not match the local WLTInstallerTest account.'
    Assert (-not $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) 'Elevated/admin session refused.'
    $adminGroup = Get-LocalGroup | Where-Object { $_.SID.Value -eq 'S-1-5-32-544' } | Select-Object -First 1
    Assert ($null -ne $adminGroup) 'Administrators group SID could not be resolved.'
    $adminMembers = @(Get-LocalGroupMember -Group $adminGroup.Name -ErrorAction Stop)
    Assert (-not ($adminMembers | Where-Object { $_.SID.Value -eq $identity.User.Value })) 'WLTInstallerTest belongs to Administrators.'
    Assert ((Get-CimInstance Win32_Process -Filter "ProcessId=$PID").SessionId -ne 0) 'Interactive desktop session required.'
    Assert (Test-Path -LiteralPath (Join-Path 'Registry::HKEY_USERS' $identity.User.Value)) 'Current user hive is not loaded.'
    $profileList = Get-ItemProperty -LiteralPath ("HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion\ProfileList\" + $identity.User.Value) -Name ProfileImagePath -ErrorAction Stop
    Assert ([Environment]::ExpandEnvironmentVariables($profileList.ProfileImagePath) -ieq $env:USERPROFILE) 'ProfileList does not point to the current test profile.'
    Assert ([WltCurrentUserRegistry]::GetCanonicalCurrentUserKeyName() -ieq ("\REGISTRY\USER\" + $identity.User.Value)) 'HKCU is not bound to the current user SID.'
    Assert (@(Get-NetAdapter -ErrorAction SilentlyContinue | Where-Object Status -eq 'Up').Count -eq 0) 'Network adapter is up.'

    $prefsPath = Join-Path $env:LOCALAPPDATA 'WoWForeverLevelTracker\gui_preferences.json'
    $ownerPath = Join-Path $env:LOCALAPPDATA 'WoWForeverLevelTracker\.wlt-profile-owner'
    Assert (Test-Path -LiteralPath $ownerPath -PathType Leaf) 'Owned Qt profile is required.'
    Assert ([Text.Encoding]::ASCII.GetString([IO.File]::ReadAllBytes($ownerPath)) -eq 'WoWForeverLevelTracker.Profile.v2') 'Qt profile owner marker mismatch.'
    Assert (Test-Path -LiteralPath $prefsPath -PathType Leaf) 'Qt preferences are missing.'
    $prefsItem = Get-Item -LiteralPath $prefsPath -Force
    Assert (-not ($prefsItem.Attributes -band [IO.FileAttributes]::ReparsePoint)) 'Preferences path is redirected.'
    $originalPrefsBytes = [IO.File]::ReadAllBytes($prefsPath)
    $prefs = [Text.Encoding]::UTF8.GetString($originalPrefsBytes) | ConvertFrom-Json
    foreach ($pathValue in @([string]$prefs.saved_file, [string]$prefs.wow_root)) {
        if ($pathValue -and $pathValue -notmatch '(?i)Synthetic') { throw 'Profile contains a non-synthetic game path; I11 stopped without changing it.' }
    }

    $running = @(Get-QtProcesses $exe)
    Assert ($running.Count -eq 0) 'Close the Qt app normally before I11; no process was stopped.'

    $docs = Join-Path $env:USERPROFILE 'Documents'
    $syntheticRoot = Join-Path $docs ('WLT-Synthetic-WoW-I11-' + [guid]::NewGuid().ToString('N'))
    $target = Join-Path $syntheticRoot 'Interface\AddOns\GuildLevelTracker'
    $foreignAddon = Join-Path $syntheticRoot 'Interface\AddOns\UnrelatedSyntheticAddon\sentinel.txt'
    $savedVariables = Join-Path $syntheticRoot 'WTF\Account\Synthetic\SavedVariables\GuildLevelTracker.lua'
    $evidenceRoot = Join-Path $env:LOCALAPPDATA ('WLT-AcceptanceEvidence\I11-' + [guid]::NewGuid().ToString('N'))
    New-Item -ItemType Directory -Path (Join-Path $syntheticRoot 'Data'), (Split-Path $foreignAddon), (Split-Path $savedVariables), $evidenceRoot -Force | Out-Null
    [IO.File]::WriteAllBytes((Join-Path $syntheticRoot 'Wow.exe'), [byte[]](0x4d,0x5a,0x90,0x00))
    [IO.File]::WriteAllText($foreignAddon, 'unrelated-synthetic-addon', [Text.Encoding]::ASCII)
    [IO.File]::WriteAllText($savedVariables, 'GuildLevelTrackerDB = { synthetic = true }', [Text.Encoding]::ASCII)
    $treeBefore = Get-TreeHashes $syntheticRoot
    $backupPrefs = Join-Path $evidenceRoot 'gui_preferences.original.bin'
    [IO.File]::WriteAllBytes($backupPrefs, $originalPrefsBytes)

    try {
        $prefs | Add-Member -NotePropertyName wow_root -NotePropertyValue $syntheticRoot -Force
        [IO.File]::WriteAllText($prefsPath, ($prefs | ConvertTo-Json -Compress), (New-Object System.Text.UTF8Encoding($false)))
        $app = Start-Process -FilePath $exe -WorkingDirectory $install -PassThru
        Write-Host 'I11 is ready. In the Qt app: open Settings > Setup, click Install addon, verify the displayed path is the synthetic I11 GuildLevelTracker folder, and confirm. Wait for the success message, then use the tray menu > Exit to close normally. Return here and press Enter.'
        while ($true) {
            [void](Read-Host 'After closing the Qt app normally, press Enter to verify I11')
            if ((Get-QtProcesses $exe).Count -eq 0) { break }
            Write-Host 'Qt is still running. Close it normally; the test will not terminate it.'
        }

        $expectedAddon = $config.addon_files
        Assert ($null -ne $expectedAddon) 'ISO lacks verified addon hashes.'
        foreach ($relative in @('addon/GuildLevelTracker/GuildLevelTracker.toc','addon/GuildLevelTracker/Tracker.lua')) {
            $leaf = Split-Path $relative -Leaf
            $actual = (Get-FileHash -LiteralPath (Join-Path $target $leaf) -Algorithm SHA256).Hash.ToLowerInvariant()
            $expectedHash = [string]$expectedAddon.PSObject.Properties[$relative].Value
            Assert ($actual -eq $expectedHash) "Installed addon payload hash mismatch: $leaf"
        }
        $expectedNames = @('.wlt-owner.json','GuildLevelTracker.toc','Tracker.lua') | Sort-Object
        $actualNames = @(Get-ChildItem -LiteralPath $target -File -Force | ForEach-Object Name | Sort-Object)
        Assert ((Compare-Object $expectedNames $actualNames).Count -eq 0) 'Addon target contains unexpected files.'
        $owner = Get-Content -LiteralPath (Join-Path $target '.wlt-owner.json') -Raw | ConvertFrom-Json
        Assert ($owner.product -eq 'GuildLevelTracker') 'Addon owner marker product mismatch.'
        Assert ((Get-FileHash -LiteralPath $foreignAddon -Algorithm SHA256).Hash.ToLowerInvariant() -eq $treeBefore['Interface\AddOns\UnrelatedSyntheticAddon\sentinel.txt']) 'Unrelated addon changed.'
        Assert ((Get-FileHash -LiteralPath $savedVariables -Algorithm SHA256).Hash.ToLowerInvariant() -eq $treeBefore['WTF\Account\Synthetic\SavedVariables\GuildLevelTracker.lua']) 'SavedVariables changed.'
        $treeAfter = Get-TreeHashes $syntheticRoot
        $added = @($treeAfter.Keys | Where-Object { -not $treeBefore.Contains($_) } | Sort-Object)
        $removed = @($treeBefore.Keys | Where-Object { -not $treeAfter.Contains($_) } | Sort-Object)
        $changed = @($treeBefore.Keys | Where-Object {
            $treeAfter.Contains($_) -and $treeAfter[$_] -ne $treeBefore[$_]
        } | Sort-Object)
        $expectedAdded = @('Interface\AddOns\GuildLevelTracker\.wlt-owner.json','Interface\AddOns\GuildLevelTracker\GuildLevelTracker.toc','Interface\AddOns\GuildLevelTracker\Tracker.lua') | Sort-Object
        Assert ((Compare-Object $expectedAdded $added).Count -eq 0) 'Unexpected synthetic game files were added or changed.'
        Assert ($removed.Count -eq 0 -and $changed.Count -eq 0) 'A pre-existing synthetic game file was removed or modified.'
        $result.Status = 'PASS'
        $result.Checks = @('interactive-standard-account','offline','verified-installed-exe','synthetic-wow-tree','exact-addon-payload','unrelated-addon-preserved','savedvariables-preserved')
        $result.Evidence = [ordered]@{ SyntheticRoot=$syntheticRoot; AddonTarget=$target; EvidenceRoot=$evidenceRoot; AddonFiles=$expectedAddon }
    } finally {
        if ((Get-QtProcesses $exe).Count -eq 0) {
            [IO.File]::WriteAllBytes($prefsPath, $originalPrefsBytes)
            Assert ((Get-FileHash -LiteralPath $prefsPath -Algorithm SHA256).Hash.ToLowerInvariant() -eq (Get-FileHash -LiteralPath $backupPrefs -Algorithm SHA256).Hash.ToLowerInvariant()) 'Preferences restoration failed.'
        } else {
            throw 'Qt remains open; preferences were not restored while the process was active. Close it normally and rerun the I11 restore-only step.'
        }
    }
} catch {
    if ($_.Exception.Message.StartsWith('BLOCKED:')) { $result.Status='BLOCKED' } else { $result.Status='FAIL' }
    $result.Error = $_.Exception.Message
}

$result | ConvertTo-Json -Depth 7 -Compress
if ($result.Status -eq 'FAIL') { exit 1 }
if ($result.Status -eq 'BLOCKED') { exit 3 }
