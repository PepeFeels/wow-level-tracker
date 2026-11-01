$ErrorActionPreference = 'Stop'

function Assert-WltAcceptanceHashConsistency {
    param(
        [Parameter(Mandatory = $true)][string]$InstallerPath,
        [Parameter(Mandatory = $true)][string]$ExpectedInstallerSha256,
        [Parameter(Mandatory = $true)][object]$Config,
        [Parameter(Mandatory = $true)][string]$SuiteScriptPath,
        [Parameter(Mandatory = $true)][string]$AcceptanceScriptPath,
        [Parameter(Mandatory = $true)][string]$AddonScriptPath
    )

    if ($ExpectedInstallerSha256 -notmatch '^[0-9a-fA-F]{64}$') {
        throw 'Expected installer SHA-256 is missing or malformed.'
    }
    $actual = (Get-FileHash -LiteralPath $InstallerPath -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($actual -ne $ExpectedInstallerSha256.ToLowerInvariant()) {
        throw 'Actual installer SHA-256 differs from the requested package hash.'
    }
    if ($Config.installer_sha256 -isnot [string] -or
        $Config.installer_sha256.ToLowerInvariant() -ne $actual) {
        throw 'Acceptance configuration installer SHA-256 differs from the actual installer.'
    }

    $suite = Get-Content -LiteralPath $SuiteScriptPath -Raw -ErrorAction Stop
    if ($suite -match '(?im)^\s*\$installerHash\s*=\s*["''][0-9a-f]{64}["'']') {
        throw 'Suite contains a hard-coded installer hash; use acceptance-config.json.'
    }
    if ($suite -notmatch '(?im)^\s*\$installerHash\s*=\s*\[string\]\$config\.installer_sha256\s*$') {
        throw 'Suite does not source installerHash from acceptance-config.json.'
    }
    foreach ($path in @($AcceptanceScriptPath, $AddonScriptPath)) {
        $script = Get-Content -LiteralPath $path -Raw -ErrorAction Stop
        if ($script -match '(?im)^\s*\$[A-Za-z0-9_]*(?:installer|hash)[A-Za-z0-9_]*\s*=\s*["''][0-9a-f]{64}["'']') {
            throw "Acceptance script contains a hard-coded installer hash: $(Split-Path -Leaf $path)"
        }
        if ($script -notmatch '(?i)\$config\.installer_sha256') {
            throw "Acceptance script does not validate the configured installer hash: $(Split-Path -Leaf $path)"
        }
    }
    [pscustomobject]@{ ActualInstallerSha256 = $actual; ConfigMatches = $true; SuiteUsesConfig = $true }
}
