param(
    [Parameter(Mandatory = $true)]
    [string]$OutputDirectory
)

$ErrorActionPreference = 'Stop'
$root = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$output = [IO.Path]::GetFullPath($OutputDirectory)
$expectedInstaller = '0810dd631f750a8e1bc61d33d2e0270288a33bf09d5a31f482d64a11b795e90d'
$installer = Join-Path $root 'dist\qt-installers\qt-dev-20261101-010350-build7guard\PepeLevelTrackerQt-1.1.0-Setup.exe'
$preflight = Join-Path $root 'tools\qt_vm_phase_a_readonly.ps1'

if (Test-Path -LiteralPath $output) { throw 'Output directory must be new' }
if ((Get-FileHash -Algorithm SHA256 -LiteralPath $installer).Hash.ToLowerInvariant() -ne $expectedInstaller) {
    throw 'Installer SHA-256 mismatch'
}

$stage = Join-Path $output 'stage'
New-Item -ItemType Directory -Path $stage | Out-Null
Copy-Item -LiteralPath $installer -Destination (Join-Path $stage 'PepeLevelTrackerQt-1.1.0-Setup.exe')
Copy-Item -LiteralPath $preflight -Destination (Join-Path $stage 'qt_vm_phase_a_readonly.ps1')

$entries = Get-ChildItem -LiteralPath $stage -File | Sort-Object Name | ForEach-Object {
    (Get-FileHash -Algorithm SHA256 -LiteralPath $_.FullName).Hash.ToLowerInvariant() + '  ' + $_.Name
}
[IO.File]::WriteAllLines((Join-Path $stage 'SHA256SUMS.txt'), $entries, [Text.Encoding]::ASCII)

$iso = Join-Path $output 'PepeLevelTrackerQt-1.1.0-VM-TRANSFER.iso'
$image = New-Object -ComObject IMAPI2FS.MsftFileSystemImage
$image.ChooseImageDefaultsForMediaType(12)
$image.FileSystemsToCreate = 3
$image.VolumeName = 'PEPE_QT_110_TEST'
$image.Root.AddTree($stage, $false)
$result = $image.CreateResultImage()

if (-not ('IsoStreamWriter' -as [type])) {
    Add-Type -TypeDefinition @'
using System;
using System.IO;
using System.Runtime.InteropServices;
using System.Runtime.InteropServices.ComTypes;
public static class IsoStreamWriter {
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
[IsoStreamWriter]::Write($iso, $result.ImageStream, $result.BlockSize, $result.TotalBlocks)

$verify = Join-Path $output 'verified-iso-content'
New-Item -ItemType Directory -Path $verify | Out-Null
& tar.exe -xf $iso -C $verify
if ($LASTEXITCODE -ne 0) { throw 'Host tar could not read the generated ISO' }
$expectedNames = @('PepeLevelTrackerQt-1.1.0-Setup.exe', 'qt_vm_phase_a_readonly.ps1', 'SHA256SUMS.txt')
$actualNames = @(Get-ChildItem -LiteralPath $verify -File | Sort-Object Name | ForEach-Object Name)
if ((Compare-Object $expectedNames $actualNames).Count -ne 0) { throw 'Generated ISO file allowlist mismatch' }
foreach ($name in $expectedNames) {
    $stagedHash = (Get-FileHash -Algorithm SHA256 -LiteralPath (Join-Path $stage $name)).Hash
    $isoHash = (Get-FileHash -Algorithm SHA256 -LiteralPath (Join-Path $verify $name)).Hash
    if ($stagedHash -ne $isoHash) { throw "Generated ISO content mismatch: $name" }
}
$evidence = [ordered]@{
    Schema = 1
    Iso = $iso
    IsoSha256 = (Get-FileHash -Algorithm SHA256 -LiteralPath $iso).Hash.ToLowerInvariant()
    IsoBytes = (Get-Item -LiteralPath $iso).Length
    IsoContentVerified = $true
    VolumeName = $image.VolumeName
    Files = $entries
}
$evidence | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath (Join-Path $output 'transfer-evidence.json') -Encoding UTF8
$evidence
