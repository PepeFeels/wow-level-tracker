$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot '..\tools\qt_vm_hash_config.ps1')

$temp = Join-Path ([IO.Path]::GetTempPath()) ('wlt-hash-config-' + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $temp | Out-Null
try {
    $installer = Join-Path $temp 'synthetic-installer.bin'
    [IO.File]::WriteAllBytes($installer, [byte[]](1, 2, 3, 4, 5))
    $actual = (Get-FileHash -LiteralPath $installer -Algorithm SHA256).Hash.ToLowerInvariant()
    $suite = Join-Path $temp 'suite.ps1'
    $acceptance = Join-Path $temp 'acceptance.ps1'
    $addon = Join-Path $temp 'addon.ps1'
    [IO.File]::WriteAllText($suite, '$installerHash = [string]$config.installer_sha256')
    [IO.File]::WriteAllText($acceptance, 'if ($config.installer_sha256 -ne $InstallerSha256) { throw }')
    [IO.File]::WriteAllText($addon, 'if ($actual -ne $config.installer_sha256) { throw }')
    $config = [pscustomobject]@{ installer_sha256 = $actual }
    Assert-WltAcceptanceHashConsistency -InstallerPath $installer -ExpectedInstallerSha256 $actual `
        -Config $config -SuiteScriptPath $suite -AcceptanceScriptPath $acceptance -AddonScriptPath $addon | Out-Null

    $rejected = 0
    try { Assert-WltAcceptanceHashConsistency -InstallerPath $installer -ExpectedInstallerSha256 ('0' * 64) `
        -Config $config -SuiteScriptPath $suite -AcceptanceScriptPath $acceptance -AddonScriptPath $addon | Out-Null }
    catch { $rejected++ }
    $config.installer_sha256 = '0' * 64
    try { Assert-WltAcceptanceHashConsistency -InstallerPath $installer -ExpectedInstallerSha256 $actual `
        -Config $config -SuiteScriptPath $suite -AcceptanceScriptPath $acceptance -AddonScriptPath $addon | Out-Null }
    catch { $rejected++ }
    $config.installer_sha256 = $actual
    [IO.File]::WriteAllText($suite, ('$installerHash = ''' + ('a' * 64) + ''''))
    try { Assert-WltAcceptanceHashConsistency -InstallerPath $installer -ExpectedInstallerSha256 $actual `
        -Config $config -SuiteScriptPath $suite -AcceptanceScriptPath $acceptance -AddonScriptPath $addon | Out-Null }
    catch { $rejected++ }
    [IO.File]::WriteAllText($suite, '$installerHash = [string]$config.installer_sha256')
    [IO.File]::WriteAllText($acceptance, ('$expectedInstallerHash = ''' + ('b' * 64) + '''' + "`n" + '$config.installer_sha256'))
    try { Assert-WltAcceptanceHashConsistency -InstallerPath $installer -ExpectedInstallerSha256 $actual `
        -Config $config -SuiteScriptPath $suite -AcceptanceScriptPath $acceptance -AddonScriptPath $addon | Out-Null }
    catch { $rejected++ }
    [IO.File]::WriteAllText($acceptance, 'if ($config.installer_sha256 -ne $InstallerSha256) { throw }')
    [IO.File]::WriteAllText($addon, 'Write-Output "no installer config check"')
    try { Assert-WltAcceptanceHashConsistency -InstallerPath $installer -ExpectedInstallerSha256 $actual `
        -Config $config -SuiteScriptPath $suite -AcceptanceScriptPath $acceptance -AddonScriptPath $addon | Out-Null }
    catch { $rejected++ }
    if ($rejected -ne 5) { throw "Expected five invalid configurations to be rejected; observed $rejected." }
} finally {
    Remove-Item -LiteralPath $temp -Recurse -Force -ErrorAction SilentlyContinue
}
Write-Output 'PASS: actual installer hash, generated configuration, suite reference, and consumer checks remain consistent'
