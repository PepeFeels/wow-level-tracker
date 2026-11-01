$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot '..\tools\qt_vm_installer_diagnostics.ps1')

$setupArgs = @('/VERYSILENT', '/LOG=C:\Users\WLT Installer Test\logs\setup.log', '/D=C:\Program Files\Pepe')
$line = ConvertTo-WltWindowsArgumentLine -Arguments $setupArgs
if ($line -ne '"/VERYSILENT" "/LOG=C:\Users\WLT Installer Test\logs\setup.log" "/D=C:\Program Files\Pepe"') {
    throw "Argument quoting regression: $line"
}

$temp = Join-Path ([IO.Path]::GetTempPath()) ('wlt-inno-regression-' + [guid]::NewGuid().ToString('N'))
try {
    [IO.File]::WriteAllLines($temp, @('Preparing to install', 'Error: another installer instance is running; password=SYNTHETIC_REDACT_ME'))
    $diagnostics = Get-WltInnoLogDiagnostics -LogPath $temp -ExitCode 1
    if (-not $diagnostics.LogFound -or $diagnostics.ExitCode -ne 1) { throw 'Installer log metadata was not captured.' }
    if (($diagnostics.DiagnosticLines -join "`n") -notmatch 'another installer instance is running') { throw 'Root cause line missing from diagnostics.' }
    if (($diagnostics.DiagnosticLines -join "`n") -match 'SYNTHETIC_REDACT_ME') { throw 'Secret-like value was not redacted.' }
    $missing = Get-WltInnoLogDiagnostics -LogPath ($temp + '.missing') -ExitCode 1
    if ($missing.LogFound -or ($missing.DiagnosticLines -join '') -notmatch 'did not create') { throw 'Missing log diagnostic was not reported.' }
} finally {
    Remove-Item -LiteralPath $temp -Force -ErrorAction SilentlyContinue
}
Write-Output 'PASS: Inno log diagnosis, missing-log path, secret redaction, and Windows argument quoting'
