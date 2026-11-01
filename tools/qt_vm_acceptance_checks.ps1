$ErrorActionPreference = 'Stop'

function ConvertTo-WltComparablePath([string]$Path) {
    if ([string]::IsNullOrWhiteSpace($Path)) { return '' }
    try { return [IO.Path]::GetFullPath($Path).TrimEnd('\') }
    catch { return $null }
}

function Assert-WltUninstallRecord {
    param(
        [Parameter(Mandatory = $true)][object[]]$Entries,
        [Parameter(Mandatory = $true)][string]$ExpectedProductId,
        [Parameter(Mandatory = $true)][string]$ExpectedDisplayName,
        [Parameter(Mandatory = $true)][string]$ExpectedDisplayVersion,
        [Parameter(Mandatory = $true)][string]$ExpectedInstallLocation,
        [Parameter(Mandatory = $true)][string]$ExpectedUninstallString
    )

    $records = @($Entries | Where-Object {
        $_.KeyName -ieq $ExpectedProductId -or
        ($_.DisplayName -is [string] -and $_.DisplayName -like "Pepe's Level Tracker*") -or
        (($_.InstallLocation -is [string]) -and $_.InstallLocation -ieq $ExpectedInstallLocation) -or
        (($_.UninstallString -is [string]) -and $_.UninstallString -ieq $ExpectedUninstallString)
    })
    if ($records.Count -ne 1) {
        throw "Expected exactly one Qt uninstall record; found $($records.Count)."
    }

    $record = $records[0]
    if ($record.KeyName -cne $ExpectedProductId) { throw 'Qt uninstall product ID mismatch.' }
    if ($record.DisplayName -cne $ExpectedDisplayName) { throw 'Qt uninstall DisplayName mismatch.' }
    if ($record.DisplayVersion -cne $ExpectedDisplayVersion) { throw 'Qt uninstall DisplayVersion mismatch.' }
    $expectedInstall = ConvertTo-WltComparablePath $ExpectedInstallLocation
    $actualInstall = ConvertTo-WltComparablePath ([string]$record.InstallLocation)
    if ($null -eq $actualInstall) { throw 'Qt uninstall InstallLocation is invalid.' }
    if ($null -eq $expectedInstall -or $actualInstall -ine $expectedInstall) {
        throw 'Qt uninstall InstallLocation mismatch.'
    }
    if ([string]$record.UninstallString -ine $ExpectedUninstallString) {
        throw 'Qt uninstall UninstallString mismatch.'
    }
}

function Assert-WltAutoSyncPreference {
    param(
        [Parameter(Mandatory = $true)][string]$PreferencePath,
        [Parameter(Mandatory = $true)][bool]$ExpectedValue
    )

    if (-not (Test-Path -LiteralPath $PreferencePath -PathType Leaf)) {
        throw 'Fresh-profile gui_preferences.json is missing.'
    }
    $file = Get-Item -LiteralPath $PreferencePath -Force
    if ($file.Attributes -band [IO.FileAttributes]::ReparsePoint) {
        throw 'gui_preferences.json is a reparse point.'
    }
    try { $preferences = Get-Content -LiteralPath $PreferencePath -Raw | ConvertFrom-Json }
    catch { throw 'gui_preferences.json is not valid JSON.' }
    $names = @($preferences.PSObject.Properties | ForEach-Object Name)
    if ($names -notcontains 'auto_sync' -or $preferences.auto_sync -isnot [bool]) {
        throw 'gui_preferences.json does not contain a boolean auto_sync value.'
    }
    if ($preferences.auto_sync -ne $ExpectedValue) {
        throw "Automatic sync preference mismatch; expected $ExpectedValue."
    }
}
