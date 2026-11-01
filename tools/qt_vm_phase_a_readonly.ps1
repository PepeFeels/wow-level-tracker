param(
    [string]$ExpectedV02Sha256 = '980d024e635ba428eaea698c4c4bfa4e88b7e7956ce5f0dc06cb0c4468873d0a'
)

$ErrorActionPreference = 'Stop'
$localData = [Environment]::GetFolderPath('LocalApplicationData')
$install = Join-Path $localData 'Programs\WoWForeverLevelTracker'
$profile = Join-Path $localData 'WoWForeverLevelTracker'
$exe = Join-Path $install 'WoWForeverLevelTracker.exe'
$sums = Join-Path $install 'SHA256SUMS.txt'
$installOwner = Join-Path $install 'installation-owner.txt'
$preferences = Join-Path $profile 'gui_preferences.json'

function Get-LowerSha256([string]$Path) {
    (Get-FileHash -Algorithm SHA256 -LiteralPath $Path).Hash.ToLowerInvariant()
}

function Get-TextSha256([string]$Text) {
    $sha = [Security.Cryptography.SHA256]::Create()
    try {
        ([BitConverter]::ToString($sha.ComputeHash([Text.Encoding]::UTF8.GetBytes($Text))) -replace '-', '').ToLowerInvariant()
    } finally {
        $sha.Dispose()
    }
}

function Get-ReparseParents([string]$Path) {
    if (-not (Test-Path -LiteralPath $Path)) { return @() }
    $found = @()
    $item = Get-Item -LiteralPath $Path -Force
    while ($null -ne $item) {
        if (($item.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0) {
            $found += $item.FullName
        }
        $item = $item.Parent
    }
    @($found | Sort-Object -Unique)
}

function Get-ExactCredentialTarget([string]$Path) {
    $identity = [IO.Path]::GetFullPath($Path).ToLowerInvariant()
    'WoWForeverLevelTracker/v2/' + (Get-TextSha256 $identity)
}

function Test-CredentialTarget([string]$Target) {
    # cmdkey never returns the credential blob. Restrict the query to one exact,
    # precomputed product target and retain only a Boolean result.
    $lines = @(& cmdkey.exe "/list:$Target" 2>$null)
    (($lines -join "`n") -match [regex]::Escape($Target))
}

foreach ($required in ($install, $profile, $exe, $sums, $installOwner, $preferences)) {
    if (-not (Test-Path -LiteralPath $required)) { throw "Required path is missing: $required" }
}

$actualExeHash = Get-LowerSha256 $exe
$sumLines = @(Get-Content -LiteralPath $sums -Encoding Ascii)
$expectedSumLine = $actualExeHash + '  WoWForeverLevelTracker.exe'
$ownerValue = (Get-Content -Raw -LiteralPath $installOwner -Encoding Ascii).Trim()
$profileOwnerPath = Join-Path $profile '.wlt-profile-owner'
$profileOwnerValue = if (Test-Path -LiteralPath $profileOwnerPath) {
    (Get-Content -Raw -LiteralPath $profileOwnerPath -Encoding Ascii).Trim()
} else { 'MISSING' }

$runKey = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Run'
$runProperties = Get-ItemProperty -LiteralPath $runKey
$runValue = [string]$runProperties.WoWForeverLevelTracker
$quotedLegacy = '"' + $exe + '" --background'
$plainLegacy = $exe + ' --background'
$build7Exists = $null -ne $runProperties.PSObject.Properties['WoWForeverLevelTrackerBuild7']

$preferenceData = Get-Content -Raw -LiteralPath $preferences | ConvertFrom-Json
$preferenceKeys = @($preferenceData.PSObject.Properties.Name | Sort-Object)
$allowedPreferenceKeys = @('auto_sync', 'saved_file', 'wow_root')
$unknownPreferenceKeys = @($preferenceKeys | Where-Object { $_ -notin $allowedPreferenceKeys })
$savedFile = if ($null -eq $preferenceData.saved_file) { '' } else { [string]$preferenceData.saved_file }
$wowRoot = if ($null -eq $preferenceData.wow_root) { '' } else { [string]$preferenceData.wow_root }

$processes = @(Get-CimInstance Win32_Process -Filter "Name='WoWForeverLevelTracker.exe'" |
    Sort-Object CreationDate)
$processIds = @($processes.ProcessId)
$roots = @($processes | Where-Object { $_.ParentProcessId -notin $processIds })
$children = @($processes | Where-Object { $_.ParentProcessId -in $processIds })
$processEvidence = foreach ($process in $processes) {
    $moduleNames = @()
    try { $moduleNames = @((Get-Process -Id $process.ProcessId -ErrorAction Stop).Modules.ModuleName) } catch {}
    [ordered]@{
        ProcessId = [int]$process.ProcessId
        ParentProcessId = [int]$process.ParentProcessId
        CreationDate = [string]$process.CreationDate
        CommandLineMatchesBackground = ([string]$process.CommandLine -ceq ('"' + $exe + '" --background') -or
            [string]$process.CommandLine -ceq ($exe + ' --background'))
        LoadsPythonRuntime = @($moduleNames | Where-Object { $_ -match '^python\d+\.dll$' }).Count -gt 0
        LoadsTkRuntime = @($moduleNames | Where-Object { $_ -in @('_tkinter.pyd', 'tk86t.dll', 'tcl86t.dll') }).Count -gt 0
        TcpConnectionCount = @(Get-NetTCPConnection -OwningProcess $process.ProcessId -ErrorAction SilentlyContinue).Count
    }
}

$credentialNames = @('receiver_settings.dpapi', 'oauth_session.dpapi', 'oauth_characters.dpapi')
$credentialEvidence = foreach ($name in $credentialNames) {
    $target = Get-ExactCredentialTarget (Join-Path $profile $name)
    [ordered]@{ Name = $name; Exists = Test-CredentialTarget $target }
}

$installFiles = @($exe, $sums, $installOwner)
$profileFiles = @($profileOwnerPath, $preferences)
$installationHashes = [ordered]@{}
foreach ($path in $installFiles) { $installationHashes[[IO.Path]::GetFileName($path)] = Get-LowerSha256 $path }
$profileHashes = [ordered]@{}
foreach ($path in $profileFiles) {
    if (Test-Path -LiteralPath $path) { $profileHashes[[IO.Path]::GetFileName($path)] = Get-LowerSha256 $path }
}

$result = [ordered]@{
    Schema = 1
    Computer = $env:COMPUTERNAME
    Account = [Security.Principal.WindowsIdentity]::GetCurrent().Name
    Installation = [ordered]@{
        Path = $install
        AclOwner = (Get-Acl -LiteralPath $install).Owner
        ExeSha256 = $actualExeHash
        RegisteredCandidateMatch = $actualExeHash -eq $ExpectedV02Sha256.ToLowerInvariant()
        Sha256SumsExact = $sumLines.Count -eq 1 -and $sumLines[0] -ceq $expectedSumLine
        OwnerMarkerExact = $ownerValue -ceq 'WoWForeverLevelTracker.Product'
        ReparsePaths = @(($installFiles + $install) | ForEach-Object { Get-ReparseParents $_ } | Sort-Object -Unique)
        FileHashes = $installationHashes
    }
    Profile = [ordered]@{
        Path = $profile
        OwnerMarkerExact = $profileOwnerValue -ceq 'WoWForeverLevelTracker.Profile.v2'
        ReparsePaths = @(($profileFiles + $profile) | ForEach-Object { Get-ReparseParents $_ } | Sort-Object -Unique)
        PreferenceKeys = $preferenceKeys
        UnknownPreferenceKeys = $unknownPreferenceKeys
        AutoSync = if ($null -eq $preferenceData.auto_sync) { $false } else { [bool]$preferenceData.auto_sync }
        SavedFileConfigured = -not [string]::IsNullOrWhiteSpace($savedFile)
        SavedFileName = if ($savedFile) { [IO.Path]::GetFileName($savedFile) } else { '' }
        WowRootConfigured = -not [string]::IsNullOrWhiteSpace($wowRoot)
        FileHashes = $profileHashes
        CredentialTargets = @($credentialEvidence)
    }
    Registry = [ordered]@{
        LegacyRunExact = $runValue -ceq $quotedLegacy -or $runValue -ceq $plainLegacy
        LegacyRunValue = $runValue
        Build7RunExists = $build7Exists
        EvidenceSha256 = Get-TextSha256 ('WoWForeverLevelTracker=' + $runValue + "`nWoWForeverLevelTrackerBuild7=" + $build7Exists)
    }
    Processes = [ordered]@{
        OsProcessCount = $processes.Count
        LogicalRootCount = $roots.Count
        ProductChildCount = $children.Count
        OneFileShape = $processes.Count -eq 2 -and $roots.Count -eq 1 -and $children.Count -eq 1
        Items = @($processEvidence)
    }
}

$result | ConvertTo-Json -Depth 8
