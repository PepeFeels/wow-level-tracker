param(
    [string]$Source = (Split-Path $PSScriptRoot -Parent),
    [string]$Python = "$env:USERPROFILE\wlt-build-venv-312\Scripts\python.exe",
    [string]$ExpectedPython = '3.12.10',
    [string]$Lua = ''
)
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
if (-not (Test-Path -LiteralPath $Python -PathType Leaf)) { throw "Build Python missing: $Python" }
$Source = (Resolve-Path -LiteralPath $Source).Path
$destination = Join-Path $env:USERPROFILE ('wlt-verified-candidate-' + (Get-Date -Format 'yyyyMMdd-HHmmss') + '-' + [guid]::NewGuid().ToString('N').Substring(0,8))
New-Item -ItemType Directory -Path $destination | Out-Null
# Copy source only. Never import build output, credentials, caches or venvs.
foreach ($folder in @('windows','receiver','tests','tools','addon','panel','deploy','docs','releases')) {
    & robocopy (Join-Path $Source $folder) (Join-Path $destination $folder) /E /XD __pycache__ /XF '*.pyc' '*.dpapi' /NFL /NDL /NJH /NJS
    if ($LASTEXITCODE -ge 8) { throw "Source copy failed: $folder ($LASTEXITCODE)" }
}
Copy-Item -LiteralPath (Join-Path $Source 'requirements-panel.txt') -Destination $destination
Push-Location $destination
try {
    # A separate test venv keeps Pillow out of the locked PyInstaller environment.
    & $Python -m venv '.regression-venv'
    if ($LASTEXITCODE -ne 0) { throw 'Test venv creation failed' }
    $testPython = Join-Path $destination '.regression-venv\Scripts\python.exe'
    & $testPython -m pip install --disable-pip-version-check -r requirements-panel.txt
    if ($LASTEXITCODE -ne 0) { throw 'Declared regression dependency installation failed' }
    $testArgs = @('tools/run_client_regression.py', '--output', 'regression-evidence')
    if ($Lua) { $testArgs += @('--lua', (Resolve-Path -LiteralPath $Lua).Path) }
    & $testPython @testArgs
    if ($LASTEXITCODE -ne 0) { throw 'Full regression failed; inspect regression-evidence' }
    & $Python tools/build_windows_beta.py --expected-python $ExpectedPython
    if ($LASTEXITCODE -ne 0) { throw 'Native build/acceptance failed; retain all output for inspection' }
    $exe = Join-Path $destination 'build\windows-beta\WoWForeverLevelTracker.exe'
    $actual = (Get-FileHash -LiteralPath $exe -Algorithm SHA256).Hash.ToLowerInvariant()
    $provenance = Get-Content -LiteralPath 'build/windows-beta-work/provenance.json' -Raw | ConvertFrom-Json
    if ($actual -ne $provenance.exe_sha256) { throw 'EXE provenance checksum mismatch' }
    Write-Host "Verified synthetic Windows candidate: $exe"
    Write-Host "SHA256: $actual"
    Write-Host 'Real PROD, interactive browser and Windows sign-in acceptance remain manual. No installation or startup setting was changed.'
} finally { Pop-Location }
