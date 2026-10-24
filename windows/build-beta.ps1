# Native Windows candidate build. Uses an existing approved environment only.
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)][string]$Python,
    [Parameter(Mandatory = $true)][string]$ExpectedPythonVersion
)
$ErrorActionPreference = 'Stop'
if ([Environment]::OSVersion.Platform -ne [PlatformID]::Win32NT) {
    throw 'Native Windows required; cross-compilation is not supported.'
}
$builder = Join-Path $PSScriptRoot '../tools/build_windows_beta.py'
& $Python -I -B $builder --expected-python $ExpectedPythonVersion
if ($LASTEXITCODE -ne 0) { throw 'Windows candidate validation/build failed.' }
