param(
    [Parameter(Mandatory = $true)]
    [string]$InstallerPath
)

$ErrorActionPreference = 'Stop'
$expectedHash = '0810dd631f750a8e1bc61d33d2e0270288a33bf09d5a31f482d64a11b795e90d'
$identity = [Security.Principal.WindowsIdentity]::GetCurrent()
$principal = [Security.Principal.WindowsPrincipal]::new($identity)
$os = Get-CimInstance Win32_OperatingSystem
$computer = Get-CimInstance Win32_ComputerSystem
$profiles = Get-CimInstance Win32_UserProfile | Where-Object { -not $_.Special } |
    Select-Object LocalPath, Loaded
$adapters = Get-NetAdapter | Select-Object Name, Status
$signature = Get-AuthenticodeSignature -LiteralPath $InstallerPath
$actualHash = (Get-FileHash -Algorithm SHA256 -LiteralPath $InstallerPath).Hash.ToLowerInvariant()

# This script only reports metadata. A human must inspect the guest for real data
# before any installation; neither filenames nor profile counts prove absence.
[pscustomobject]@{
    ComputerName = $env:COMPUTERNAME
    Manufacturer = $computer.Manufacturer
    Model = $computer.Model
    OS = $os.Caption
    OSBuild = $os.BuildNumber
    Account = $identity.Name
    IsAdministrator = $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
    SessionId = (Get-Process -Id $PID).SessionId
    Profiles = $profiles
    NetworkAdapters = $adapters
    InstallerHashMatches = ($actualHash -eq $expectedHash)
    InstallerSignature = $signature.Status.ToString()
} | ConvertTo-Json -Depth 4

if ($actualHash -ne $expectedHash) { throw 'Installer SHA-256 mismatch' }
