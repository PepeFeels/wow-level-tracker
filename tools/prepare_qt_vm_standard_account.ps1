param(
    [Parameter(Mandatory = $true)]
    [System.Management.Automation.PSCredential]$Credential,
    [switch]$Apply
)

$ErrorActionPreference = 'Stop'
$name = 'WLTInstallerTest'
$usersSid = 'S-1-5-32-545'
$administratorsSid = 'S-1-5-32-544'
$users = ([Security.Principal.SecurityIdentifier]$usersSid).Translate([Security.Principal.NTAccount]).Value
$administrators = ([Security.Principal.SecurityIdentifier]$administratorsSid).Translate([Security.Principal.NTAccount]).Value

if ($Credential.UserName -ne $name) { throw "Credential must use the exact local account name $name" }
if (-not $Apply) {
    [pscustomobject]@{
        Status = 'PLAN ONLY - no account created'
        Account = $name
        AddTo = $users
        MustNotBelongTo = $administrators
        RequiresSeparateApproval = $true
    }
    return
}

throw 'Account creation is intentionally disabled in this preparation phase. Remove this stop only in a separately authorized change.'
