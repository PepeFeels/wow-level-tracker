$ErrorActionPreference = 'Stop'

if (-not ('WltCurrentUserRegistry' -as [type])) {
    Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;

public static class WltCurrentUserRegistry {
    [DllImport("advapi32.dll", SetLastError = true)]
    private static extern int RegOpenCurrentUser(int desiredAccess, out IntPtr key);

    [DllImport("advapi32.dll", SetLastError = true)]
    private static extern int RegCloseKey(IntPtr key);

    [DllImport("ntdll.dll")]
    private static extern int NtQueryKey(IntPtr key, int informationClass,
        IntPtr information, int length, out int resultLength);

    public static string GetCanonicalCurrentUserKeyName() {
        IntPtr key = IntPtr.Zero;
        int result = RegOpenCurrentUser(0x20019, out key); // KEY_READ
        if (result != 0) throw new InvalidOperationException(
            "RegOpenCurrentUser failed with Win32 error " + result);

        try {
            int needed;
            NtQueryKey(key, 3, IntPtr.Zero, 0, out needed); // KeyNameInformation
            if (needed < 4) throw new InvalidOperationException(
                "NtQueryKey returned an invalid name buffer length.");

            IntPtr buffer = Marshal.AllocHGlobal(needed);
            try {
                int status = NtQueryKey(key, 3, buffer, needed, out needed);
                if (status != 0) throw new InvalidOperationException(
                    "NtQueryKey failed with NTSTATUS 0x" + status.ToString("X8"));
                int nameLength = Marshal.ReadInt32(buffer);
                if (nameLength < 0 || nameLength > needed - 4 || (nameLength % 2) != 0)
                    throw new InvalidOperationException("NtQueryKey returned an invalid key name.");
                return Marshal.PtrToStringUni(IntPtr.Add(buffer, 4), nameLength / 2);
            } finally {
                Marshal.FreeHGlobal(buffer);
            }
        } finally {
            RegCloseKey(key);
        }
    }
}
'@
}

function ConvertTo-WltComparablePath([string]$Path) {
    if ([string]::IsNullOrWhiteSpace($Path)) { return '' }
    return [IO.Path]::GetFullPath($Path).TrimEnd('\')
}

function Assert-WltInteractiveIdentity {
    param(
        [Parameter(Mandatory = $true)][string]$ExpectedUsername,
        [Parameter(Mandatory = $true)][string]$ExpectedSid,
        [Parameter(Mandatory = $true)][string]$CurrentUsername,
        [Parameter(Mandatory = $true)][string]$CurrentSid,
        [Parameter(Mandatory = $true)][bool]$UserHiveLoaded,
        [Parameter(Mandatory = $true)][string]$CurrentHkcuCanonicalName,
        [Parameter(Mandatory = $true)][string]$UserProfile,
        [Parameter(Mandatory = $true)][string]$ProfileListImagePath,
        [Parameter(Mandatory = $true)][string]$ExpectedProfile
    )

    if ($CurrentUsername -ine $ExpectedUsername) { throw 'Wrong test username.' }
    if ($CurrentSid -cne $ExpectedSid) { throw 'Current process SID does not match the expected test SID.' }
    if (-not $UserHiveLoaded) { throw 'The current user HKEY_USERS hive is not loaded.' }

    $expectedHkcuName = '\REGISTRY\USER\' + $ExpectedSid
    if ($CurrentHkcuCanonicalName -ine $expectedHkcuName) {
        throw 'The current process HKCU registry handle does not resolve to the expected user SID.'
    }

    $expectedPath = ConvertTo-WltComparablePath $ExpectedProfile
    $userPath = ConvertTo-WltComparablePath $UserProfile
    $profileListPath = ConvertTo-WltComparablePath $ProfileListImagePath
    if ($userPath -ine $expectedPath -or $profileListPath -ine $expectedPath -or
        $userPath -ine $profileListPath) {
        throw 'USERPROFILE and ProfileList do not resolve to the expected test profile.'
    }
}
