#Requires -RunAsAdministrator

$ErrorActionPreference = 'Stop'
$account = 'WLTInstallerTest'
$usersSid = 'S-1-5-32-545'
$administratorsSid = 'S-1-5-32-544'

if (Get-LocalUser -Name $account -ErrorAction SilentlyContinue) {
    throw "The disposable account already exists; restore the pre-account snapshot before retrying."
}

$password = Read-Host 'Enter the generated disposable-account password' -AsSecureString
if ($password.Length -lt 16) { throw 'The disposable password must contain at least 16 characters.' }

$user = New-LocalUser -Name $account -Password $password -AccountNeverExpires:$true `
    -PasswordNeverExpires:$false -UserMayNotChangePassword:$false `
    -Description 'Disposable offline installer acceptance account'

$users = Get-LocalGroup | Where-Object { $_.SID.Value -eq $usersSid }
$administrators = Get-LocalGroup | Where-Object { $_.SID.Value -eq $administratorsSid }
if ($null -eq $users -or $null -eq $administrators) { throw 'Built-in group SID resolution failed.' }

Add-LocalGroupMember -Group $users.Name -Member $user.Name
Remove-LocalGroupMember -Group $administrators.Name -Member $user.Name -ErrorAction SilentlyContinue

$membership = @(Get-LocalGroup | Where-Object {
    Get-LocalGroupMember -Group $_.Name -ErrorAction SilentlyContinue |
        Where-Object { $_.SID -eq $user.SID }
} | ForEach-Object { $_.SID.Value })

if ($membership -contains $administratorsSid -or $membership -notcontains $usersSid) {
    throw 'Disposable account group verification failed.'
}

[pscustomobject]@{
    Status = 'CREATED'
    Account = "$env:COMPUTERNAME\$account"
    SID = $user.SID.Value
    UsersMember = $true
    AdministratorsMember = $false
    MicrosoftAccount = $false
    ProfileCopied = $false
    CredentialCopied = $false
} | ConvertTo-Json -Compress
