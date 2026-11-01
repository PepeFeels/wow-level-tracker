$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot '..\tools\qt_vm_acceptance_checks.ps1')

$install = 'C:\Users\WLTInstallerTest\AppData\Local\Programs\PepeLevelTrackerQt'
$productId = 'PepeFeels.WoWForeverLevelTracker.Qt_is1'
$valid = [pscustomobject]@{
    KeyName = $productId
    DisplayName = "Pepe's Level Tracker version 1.1.0"
    DisplayVersion = '1.1.0'
    InstallLocation = $install
    UninstallString = '"' + (Join-Path $install 'unins000.exe') + '"'
}

function Assert-Rejected([string]$Name, [scriptblock]$Action) {
    try { & $Action }
    catch { return [pscustomobject]@{ Case = $Name; Result = 'REJECTED' } }
    throw "Regression case '$Name' was incorrectly accepted."
}

Assert-WltUninstallRecord -Entries @($valid) -ExpectedProductId $productId `
    -ExpectedDisplayName "Pepe's Level Tracker version 1.1.0" -ExpectedDisplayVersion '1.1.0' `
    -ExpectedInstallLocation $install -ExpectedUninstallString $valid.UninstallString
$results = @([pscustomobject]@{ Case = 'exact product uninstall record'; Result = 'PASS' })
$trailingInstallSlash = $valid.PSObject.Copy()
$trailingInstallSlash.InstallLocation = $install + '\'
Assert-WltUninstallRecord -Entries @($trailingInstallSlash) -ExpectedProductId $productId `
    -ExpectedDisplayName "Pepe's Level Tracker version 1.1.0" -ExpectedDisplayVersion '1.1.0' `
    -ExpectedInstallLocation $install -ExpectedUninstallString $valid.UninstallString
$results += [pscustomobject]@{ Case = 'InstallLocation trailing slash'; Result = 'PASS' }
$irrelevantInvalidPath = [pscustomobject]@{
    KeyName = 'UnrelatedVendor_is1'
    DisplayName = 'Unrelated Vendor Tool'
    DisplayVersion = '3.2'
    InstallLocation = 'C:\Vendor\Tools'
    UninstallString = '"C:\Vendor\Bad|Path\unins000.exe"'
}
Assert-WltUninstallRecord -Entries @($valid, $irrelevantInvalidPath) -ExpectedProductId $productId `
    -ExpectedDisplayName "Pepe's Level Tracker version 1.1.0" -ExpectedDisplayVersion '1.1.0' `
    -ExpectedInstallLocation $install -ExpectedUninstallString $valid.UninstallString
$results += [pscustomobject]@{ Case = 'ignore irrelevant invalid uninstall path'; Result = 'PASS' }
$irrelevantInvalidInstall = [pscustomobject]@{
    KeyName = 'AnotherVendor_is1'
    DisplayName = 'Another Vendor Tool'
    DisplayVersion = '1.0'
    InstallLocation = 'C:\Vendor\Odd|Install'
    UninstallString = '"C:\Vendor\unins000.exe"'
}
Assert-WltUninstallRecord -Entries @($valid, $irrelevantInvalidInstall) -ExpectedProductId $productId `
    -ExpectedDisplayName "Pepe's Level Tracker version 1.1.0" -ExpectedDisplayVersion '1.1.0' `
    -ExpectedInstallLocation $install -ExpectedUninstallString $valid.UninstallString
$results += [pscustomobject]@{ Case = 'ignore irrelevant invalid install path'; Result = 'PASS' }

$badName = $valid.PSObject.Copy(); $badName.DisplayName = 'Wrong Product version 1.1.0'
$badVersion = $valid.PSObject.Copy(); $badVersion.DisplayVersion = '1.0.0'
$badLocation = $valid.PSObject.Copy(); $badLocation.InstallLocation = 'C:\Users\Other\Programs\PepeLevelTrackerQt'
$badUninstaller = $valid.PSObject.Copy(); $badUninstaller.UninstallString = '"C:\Wrong\unins000.exe"'
$invalidLocation = $valid.PSObject.Copy(); $invalidLocation.InstallLocation = 'C:\Users\WLTInstallerTest\Bad|Install'
$invalidUninstaller = $valid.PSObject.Copy(); $invalidUninstaller.UninstallString = '"C:\Users\WLTInstallerTest\Bad|Install\unins000.exe"'
$duplicate = $valid.PSObject.Copy(); $duplicate.KeyName = 'Duplicate.Qt_is1'
$cases = @(
    @{ Name = 'wrong product name'; Entries = @($badName) },
    @{ Name = 'wrong product version'; Entries = @($badVersion) },
    @{ Name = 'wrong install folder'; Entries = @($badLocation) },
    @{ Name = 'wrong uninstaller'; Entries = @($badUninstaller) },
    @{ Name = 'invalid product install path'; Entries = @($invalidLocation) },
    @{ Name = 'invalid product uninstaller path'; Entries = @($invalidUninstaller) },
    @{ Name = 'missing product record'; Entries = @() },
    @{ Name = 'duplicate product records'; Entries = @($valid, $duplicate) }
)
foreach ($case in $cases) {
    $arguments = @{
        Entries = $case.Entries
        ExpectedProductId = $productId
        ExpectedDisplayName = "Pepe's Level Tracker version 1.1.0"
        ExpectedDisplayVersion = '1.1.0'
        ExpectedInstallLocation = $install
        ExpectedUninstallString = $valid.UninstallString
    }
    $results += Assert-Rejected $case.Name { Assert-WltUninstallRecord @arguments }
}

$tempRoot = Join-Path ([IO.Path]::GetTempPath()) ('wlt-checks-' + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $tempRoot | Out-Null
try {
    $preference = Join-Path $tempRoot 'gui_preferences.json'
    [IO.File]::WriteAllText($preference, '{"auto_sync":true}', [Text.Encoding]::UTF8)
    Assert-WltAutoSyncPreference -PreferencePath $preference -ExpectedValue $true
    $results += [pscustomobject]@{ Case = 'persisted boolean autosync ON'; Result = 'PASS' }
    foreach ($case in @(
        @{ Name = 'autosync OFF'; Json = '{"auto_sync":false}' },
        @{ Name = 'autosync missing'; Json = '{}' },
        @{ Name = 'autosync is not boolean'; Json = '{"auto_sync":"true"}' }
    )) {
        [IO.File]::WriteAllText($preference, $case.Json, [Text.Encoding]::UTF8)
        $results += Assert-Rejected $case.Name {
            Assert-WltAutoSyncPreference -PreferencePath $preference -ExpectedValue $true
        }
    }
} finally {
    Remove-Item -LiteralPath $tempRoot -Recurse -Force
}

$results | ConvertTo-Json -Compress
