param(
    [string]$Source = (Split-Path $PSScriptRoot -Parent),
    [string]$Python = "$env:USERPROFILE\wlt-build-venv-312\Scripts\python.exe",
    [string]$ExpectedPython = '3.12.10',
    [string]$Lua = '',
    [switch]$InstallerVerification,
    [string]$InnoCompiler = '',
    [string]$InnoCompilerSha256 = '',
    [ValidateSet('WLTTest','WLTInstallerTest')]
    [string]$TestAccount = 'WLTTest'
)
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
if ($InstallerVerification) {
    $account = [Security.Principal.WindowsIdentity]::GetCurrent().Name.Split('\')[-1]
    if ($account -ne $TestAccount) { throw 'Installer verification requires the explicitly selected isolated standard test account. Do not use your normal account.' }
    $identity = [Security.Principal.WindowsIdentity]::GetCurrent()
    if (@($identity.Groups | ForEach-Object { $_.Value }) -contains 'S-1-5-32-544') {
        throw 'Use a standard isolated account outside the Administrators group. No account changes are performed.'
    }
    foreach ($path in @((Join-Path $env:LOCALAPPDATA 'WoWLevelTracker'), (Join-Path $env:LOCALAPPDATA 'WoWForeverLevelTracker'), (Join-Path $env:LOCALAPPDATA 'Programs\WoWForeverLevelTracker'))) {
        if (Test-Path -LiteralPath $path) { throw 'The isolated account already has a profile/product installation. Preserve it and use a fresh test account/VM snapshot; nothing was changed.' }
    }
    $runKey = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Run'
    if (Test-Path $runKey) {
        $properties = Get-ItemProperty $runKey
        if ($properties.PSObject.Properties['WoWForeverLevelTracker']) { throw 'Existing tracker startup registration detected. Nothing was changed.' }
    }
    if (-not (Test-Path -LiteralPath $InnoCompiler -PathType Leaf)) { throw 'Supply a pre-provisioned, independently verified ISCC.exe' }
    if ($InnoCompilerSha256 -notmatch '^[0-9a-fA-F]{64}$') { throw 'Supply the independently approved compiler SHA-256' }
    if ((Get-FileHash -LiteralPath $InnoCompiler -Algorithm SHA256).Hash -ne $InnoCompilerSha256) { throw 'Compiler checksum mismatch' }
}
if (-not (Test-Path -LiteralPath $Python -PathType Leaf)) { throw "Build Python missing: $Python" }
$Source = (Resolve-Path -LiteralPath $Source).Path
$destination = Join-Path $env:USERPROFILE ('wlt-verified-candidate-' + (Get-Date -Format 'yyyyMMdd-HHmmss') + '-' + [guid]::NewGuid().ToString('N').Substring(0,8))
New-Item -ItemType Directory -Path $destination | Out-Null
# Copy source only. Never import build output, credentials, caches or venvs.
foreach ($folder in @('windows','receiver','tests','tools','addon','panel','deploy','docs','releases','installer','.github')) {
    & robocopy (Join-Path $Source $folder) (Join-Path $destination $folder) /E /XD __pycache__ /XF '*.pyc' '*.dpapi' /NFL /NDL /NJH /NJS
    if ($LASTEXITCODE -ge 8) { throw "Source copy failed: $folder ($LASTEXITCODE)" }
}
foreach ($name in @('requirements-panel.txt','CHANGELOG.md','AGENTS.md','README.md','.gitignore','.gitattributes')) {
    Copy-Item -LiteralPath (Join-Path $Source $name) -Destination $destination
}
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
    if ($InstallerVerification) {
        & $Python tools/build_windows_installer.py --candidate $exe --evidence 'build/windows-beta-work/provenance.json' --compiler $InnoCompiler --compiler-sha256 $InnoCompilerSha256 --output 'dist/windows-installer-candidate'
        if ($LASTEXITCODE -ne 0) { throw 'Installer compilation failed; retain all evidence' }
        & $Python tools/prepare_installer_fixtures.py --output 'acceptance-fixtures'
        if ($LASTEXITCODE -ne 0) { throw 'Synthetic fixture preparation failed' }
        $productVersion = $provenance.product_version
        $installer = Join-Path $destination "dist\windows-installer-candidate\WoWForeverLevelTracker-$productVersion-Setup.exe"
        $installerProof = Get-Content -LiteralPath 'dist/windows-installer-candidate/installer-provenance.json' -Raw | ConvertFrom-Json
        if ((Get-FileHash -LiteralPath $installer -Algorithm SHA256).Hash.ToLowerInvariant() -ne $installerProof.installer_sha256) { throw 'Installer checksum mismatch' }
        $summary = @{ version = $productVersion; candidate = $destination; exe = $exe; installer = $installer; installer_sha256 = $installerProof.installer_sha256; status = 'BUILT ONLY - MANUAL ACCEPTANCE NOT EXECUTED'; fixture_root = (Join-Path $destination 'acceptance-fixtures') }
        $summary | ConvertTo-Json | Set-Content -LiteralPath 'verification-summary.json' -Encoding UTF8
        Write-Host "Installer candidate: $installer"
        Write-Host 'STOP: no installer was executed. Follow docs/WINDOWS-INSTALLER-VERIFICATION.md in the isolated account only.'
    }
    Write-Host "Verified synthetic Windows candidate: $exe"
    Write-Host "SHA256: $actual"
    Write-Host 'Real PROD, interactive browser and Windows sign-in acceptance remain manual. No installation or startup setting was changed.'
} finally { Pop-Location }
