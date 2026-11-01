param(
    [Parameter(Mandatory = $true)]
    [string]$OutputDirectory,
    [Parameter(Mandatory = $true)]
    [string]$InstallerPath,
    [Parameter(Mandatory = $true)]
    [ValidatePattern('^[0-9a-fA-F]{64}$')]
    [string]$ExpectedInstallerSha256,
    [Parameter(Mandatory = $true)]
    [ValidatePattern('^[0-9a-fA-F]{64}$')]
    [string]$ExpectedExeSha256,
    [Parameter(Mandatory = $true)]
    [string]$BaselineInstallerPath,
    [Parameter(Mandatory = $true)]
    [ValidatePattern('^[0-9a-fA-F]{64}$')]
    [string]$ExpectedBaselineInstallerSha256,
    [Parameter(Mandatory = $true)]
    [ValidatePattern('^[0-9a-fA-F]{64}$')]
    [string]$ExpectedBaselineExeSha256
)

$ErrorActionPreference = 'Stop'
$root = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$output = [IO.Path]::GetFullPath($OutputDirectory)
$installer = (Resolve-Path -LiteralPath $InstallerPath).Path
if (Test-Path -LiteralPath $output) { throw 'Output directory must be new' }
$sourceHash = (Get-FileHash -LiteralPath $installer -Algorithm SHA256).Hash.ToLowerInvariant()
if ($sourceHash -ne $ExpectedInstallerSha256.ToLowerInvariant()) { throw 'Installer SHA-256 mismatch; ISO build stopped' }
$expectedExeHash = $ExpectedExeSha256.ToLowerInvariant()
$baselineInstaller = (Resolve-Path -LiteralPath $BaselineInstallerPath).Path
$baselineInstallerHash = (Get-FileHash -LiteralPath $baselineInstaller -Algorithm SHA256).Hash.ToLowerInvariant()
if ($baselineInstallerHash -ne $ExpectedBaselineInstallerSha256.ToLowerInvariant()) { throw 'Baseline installer SHA-256 mismatch; ISO build stopped' }
$expectedBaselineExeHash = $ExpectedBaselineExeSha256.ToLowerInvariant()
$baselinePayloadExe = Join-Path (Split-Path -Parent $baselineInstaller) 'payload\PepeLevelTrackerQt.exe'
if (-not (Test-Path -LiteralPath $baselinePayloadExe -PathType Leaf) -or
    (Get-FileHash -LiteralPath $baselinePayloadExe -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expectedBaselineExeHash) {
    throw 'Baseline installer payload EXE SHA-256 mismatch; ISO build stopped'
}
$payloadExe = Join-Path (Split-Path -Parent $installer) 'payload\PepeLevelTrackerQt.exe'
if (-not (Test-Path -LiteralPath $payloadExe -PathType Leaf)) { throw 'Verified installer payload EXE missing; ISO build stopped' }
$payloadExeHash = (Get-FileHash -LiteralPath $payloadExe -Algorithm SHA256).Hash.ToLowerInvariant()
if ($payloadExeHash -ne $expectedExeHash) { throw 'Installer payload EXE SHA-256 mismatch; ISO build stopped' }
$payloadManifestPath = Join-Path (Split-Path -Parent $installer) 'payload\payload-manifest.json'
if (-not (Test-Path -LiteralPath $payloadManifestPath -PathType Leaf)) { throw 'Current payload manifest missing' }
$payloadManifest = Get-Content -LiteralPath $payloadManifestPath -Raw | ConvertFrom-Json
$addonFiles = [ordered]@{}
foreach ($relative in @('addon/GuildLevelTracker/GuildLevelTracker.toc','addon/GuildLevelTracker/Tracker.lua')) {
    $payloadEntry = $payloadManifest.files.PSObject.Properties[$relative]
    if ($null -eq $payloadEntry -or $payloadEntry.Value -notmatch '^[0-9a-f]{64}$') {
        throw "Expected addon payload entry is missing or invalid: $relative"
    }
    $physical = Join-Path (Split-Path -Parent $installer) ('payload\' + $relative.Replace('/','\'))
    if (-not (Test-Path -LiteralPath $physical -PathType Leaf) -or
        (Get-FileHash -LiteralPath $physical -Algorithm SHA256).Hash.ToLowerInvariant() -ne $payloadEntry.Value) {
        throw "Addon payload hash mismatch: $relative"
    }
    $addonFiles[$relative] = $payloadEntry.Value
}
$baselineProductPath = Join-Path (Split-Path -Parent $baselineInstaller) 'payload\product.json'
if (-not (Test-Path -LiteralPath $baselineProductPath -PathType Leaf)) { throw 'Baseline product metadata missing' }
$baselineProduct = Get-Content -LiteralPath $baselineProductPath -Raw | ConvertFrom-Json
if ($baselineProduct.client_type -ne 'Qt' -or $baselineProduct.version -ne '1.1.0') { throw 'Baseline package identity/version is not the expected Qt 1.1.0 Build 7 package' }

$baselineName = 'PepeLevelTrackerQt-1.1.0-Build7Baseline-Setup.exe'
$config = [ordered]@{
    schema=1; product_version='1.1.0'; installer_sha256=$sourceHash; exe_sha256=$expectedExeHash
    baseline_installer_file=$baselineName; baseline_installer_sha256=$baselineInstallerHash
    baseline_exe_sha256=$expectedBaselineExeHash; baseline_product_version=$baselineProduct.version
    addon_files=$addonFiles
}
$sources = [ordered]@{
    'PepeLevelTrackerQt-1.1.0-Setup.exe' = $installer
    'PepeLevelTrackerQt-1.1.0-Build7Baseline-Setup.exe' = $baselineInstaller
    'identity.ps1' = (Join-Path $root 'tools\qt_vm_identity.ps1')
    'checks.ps1' = (Join-Path $root 'tools\qt_vm_acceptance_checks.ps1')
    'installer-diagnostics.ps1' = (Join-Path $root 'tools\qt_vm_installer_diagnostics.ps1')
    'hash-config.ps1' = (Join-Path $root 'tools\qt_vm_hash_config.ps1')
    'acceptance.ps1' = (Join-Path $root 'tools\qt_vm_acceptance.ps1')
    'suite.ps1' = (Join-Path $root 'tools\qt_vm_acceptance_suite.ps1')
    'addon-acceptance.ps1' = (Join-Path $root 'tools\qt_vm_addon_acceptance.ps1')
}
$hashConfigHelper = Join-Path $root 'tools\qt_vm_hash_config.ps1'
. $hashConfigHelper
$hashCheck = Assert-WltAcceptanceHashConsistency `
    -InstallerPath $installer `
    -ExpectedInstallerSha256 $ExpectedInstallerSha256 `
    -Config ([pscustomobject]$config) `
    -SuiteScriptPath $sources['suite.ps1'] `
    -AcceptanceScriptPath $sources['acceptance.ps1'] `
    -AddonScriptPath $sources['addon-acceptance.ps1']
$stage = Join-Path $output 'stage'
New-Item -ItemType Directory -Path $stage | Out-Null
foreach ($entry in $sources.GetEnumerator()) { Copy-Item -LiteralPath $entry.Value -Destination (Join-Path $stage $entry.Key) }
[IO.File]::WriteAllText((Join-Path $stage 'acceptance-config.json'), ($config | ConvertTo-Json -Compress), [Text.Encoding]::ASCII)
$entries = Get-ChildItem -LiteralPath $stage -File | Sort-Object Name | ForEach-Object {
    (Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256).Hash.ToLowerInvariant() + '  ' + $_.Name
}
[IO.File]::WriteAllLines((Join-Path $stage 'SHA256SUMS.txt'), $entries, [Text.Encoding]::ASCII)

$iso = Join-Path $output 'PepeLevelTrackerQt-1.1.0-VM-ACCEPTANCE.iso'
$image = New-Object -ComObject IMAPI2FS.MsftFileSystemImage
$image.ChooseImageDefaultsForMediaType(12)
$image.FileSystemsToCreate = 3
$image.VolumeName = 'PEPE_QT_110_ACC'
$image.Root.AddTree($stage, $false)
$result = $image.CreateResultImage()
if (-not ('AcceptanceIsoStreamWriter' -as [type])) {
    Add-Type -TypeDefinition @'
using System;
using System.IO;
using System.Runtime.InteropServices;
using System.Runtime.InteropServices.ComTypes;
public static class AcceptanceIsoStreamWriter {
    public static void Write(string path, object source, int blockSize, int totalBlocks) {
        IStream stream = (IStream)source;
        byte[] buffer = new byte[blockSize];
        IntPtr count = Marshal.AllocHGlobal(sizeof(int));
        try {
            using (FileStream output = new FileStream(path, FileMode.CreateNew, FileAccess.Write, FileShare.None)) {
                for (int block = 0; block < totalBlocks; block++) {
                    stream.Read(buffer, blockSize, count);
                    int read = Marshal.ReadInt32(count);
                    if (read <= 0) throw new EndOfStreamException("ISO stream ended early");
                    output.Write(buffer, 0, read);
                }
            }
        } finally { Marshal.FreeHGlobal(count); }
    }
}
'@
}
[AcceptanceIsoStreamWriter]::Write($iso, $result.ImageStream, $result.BlockSize, $result.TotalBlocks)

$verify = Join-Path $output 'verified-iso-content'
New-Item -ItemType Directory -Path $verify | Out-Null
& tar.exe -xf $iso -C $verify
if ($LASTEXITCODE -ne 0) { throw 'Generated ISO could not be read' }
$expected = @($sources.Keys) + @('acceptance-config.json','SHA256SUMS.txt') | Sort-Object
$actual = @(Get-ChildItem -LiteralPath $verify -File | ForEach-Object Name | Sort-Object)
if ((Compare-Object $expected $actual).Count -ne 0) { throw 'ISO allowlist mismatch' }
foreach ($name in $expected) {
    $stagedHash = (Get-FileHash -LiteralPath (Join-Path $stage $name) -Algorithm SHA256).Hash.ToLowerInvariant()
    $isoHash = (Get-FileHash -LiteralPath (Join-Path $verify $name) -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($stagedHash -ne $isoHash) { throw "ISO content mismatch: $name" }
}
$manifestEntries = Get-Content -LiteralPath (Join-Path $verify 'SHA256SUMS.txt')
foreach ($name in ($expected | Where-Object { $_ -ne 'SHA256SUMS.txt' })) {
    $actualHash = (Get-FileHash -LiteralPath (Join-Path $verify $name) -Algorithm SHA256).Hash.ToLowerInvariant()
    $manifestLine = $actualHash + '  ' + $name
    if ($manifestEntries -notcontains $manifestLine) { throw "ISO SHA256SUMS mismatch: $name" }
}
$forbidden = @(Get-ChildItem -LiteralPath $verify -File -Recurse | Where-Object {
    $_.Name -match '(?i)(token|credential|profile|\.dpapi$|\.sqlite$|\.db$)'
})
if ($forbidden.Count -gt 0) { throw 'User-data-shaped file found in ISO' }
[ordered]@{
    Schema = 1
    Iso = $iso
    IsoSha256 = (Get-FileHash -LiteralPath $iso -Algorithm SHA256).Hash.ToLowerInvariant()
    IsoBytes = (Get-Item -LiteralPath $iso).Length
    InstallerSource = $installer
    InstallerSha256 = $sourceHash
    BaselineInstallerSha256 = $baselineInstallerHash
    BaselineExeSha256 = $expectedBaselineExeHash
    InstallerPayloadExeSha256 = $payloadExeHash
    ExpectedExeSha256 = $expectedExeHash
    AddonFiles = $addonFiles
    AcceptanceConfigSha256 = (Get-FileHash -LiteralPath (Join-Path $verify 'acceptance-config.json') -Algorithm SHA256).Hash.ToLowerInvariant()
    InstallerHashConfigVerified = $true
    ManifestVerified = $true
    ForbiddenUserDataFiles = 0
    OriginalTransferIsoPreserved = $true
    Files = $entries
} | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath (Join-Path $output 'acceptance-transfer-evidence.json') -Encoding UTF8
Get-Content -LiteralPath (Join-Path $output 'acceptance-transfer-evidence.json')
