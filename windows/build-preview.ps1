# Build an UNSHIPPED Windows EXE preview. No deployment or credential provisioning.
# Requirements: Python 3.12+, PyInstaller 6.x and tzdata on Windows.
[CmdletBinding()]
param([string]$Python = "python")

$ErrorActionPreference = "Stop"
$root = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$source = Join-Path $PSScriptRoot "level_client_candidate.py"
if (-not (Test-Path $source)) { throw "Candidate source not found." }

Push-Location $root
try {
    & $Python -c "import PyInstaller, tzdata"
    if ($LASTEXITCODE -ne 0) {
        throw "Missing build dependencies: python -m pip install 'pyinstaller>=6,<7' tzdata"
    }

    & $Python -m unittest discover -s tests -v
    if ($LASTEXITCODE -ne 0) { throw "Tests failed; refusing to build." }

    $buildArgs = @(
        "--noconfirm", "--clean", "--onefile",
        "--name", "WoWLevelTrackerPreview",
        "--paths", $PSScriptRoot,
        "--collect-all", "tzdata",
        "--distpath", (Join-Path $root "dist"),
        "--workpath", (Join-Path $root "build/pyinstaller"),
        "--specpath", (Join-Path $root "build"),
        $source
    )
    & $Python -m PyInstaller @buildArgs
    if ($LASTEXITCODE -ne 0) { throw "PyInstaller failed." }

    $exe = Join-Path $root "dist/WoWLevelTrackerPreview.exe"
    if (-not (Test-Path $exe)) { throw "Preview executable not created." }
    Write-Host "UNSHIPPED preview created:" $exe
    Write-Host "Do not distribute. Shared-token redesign and release checks pending."
} finally {
    Pop-Location
}
