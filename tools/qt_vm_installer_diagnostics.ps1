$ErrorActionPreference = 'Stop'

function ConvertTo-WltWindowsArgument([string]$Argument) {
    if ($null -eq $Argument) { throw 'Null process arguments are not supported.' }
    $builder = New-Object System.Text.StringBuilder
    [void]$builder.Append('"')
    $slashes = 0
    foreach ($character in $Argument.ToCharArray()) {
        if ($character -eq '\') {
            $slashes++
            continue
        }
        if ($character -eq '"') {
            if ($slashes -gt 0) { [void]$builder.Append(('\' * (2 * $slashes))) }
            [void]$builder.Append('\"')
            $slashes = 0
            continue
        }
        if ($slashes -gt 0) { [void]$builder.Append(('\' * $slashes)); $slashes = 0 }
        [void]$builder.Append($character)
    }
    if ($slashes -gt 0) { [void]$builder.Append(('\' * (2 * $slashes))) }
    [void]$builder.Append('"')
    return $builder.ToString()
}

function ConvertTo-WltWindowsArgumentLine([string[]]$Arguments) {
    return (($Arguments | ForEach-Object { ConvertTo-WltWindowsArgument ([string]$_) }) -join ' ')
}

function Get-WltInnoLogDiagnostics {
    param(
        [Parameter(Mandatory = $true)][string]$LogPath,
        [Parameter(Mandatory = $true)][int]$ExitCode
    )

    if (-not (Test-Path -LiteralPath $LogPath -PathType Leaf)) {
        return [pscustomobject]@{
            ExitCode = $ExitCode
            LogFound = $false
            LogPath = $LogPath
            DiagnosticLines = @('Inno Setup did not create the requested log. Check process launch, command-line quoting, or log-directory access.')
        }
    }

    $lines = @(Get-Content -LiteralPath $LogPath -ErrorAction Stop)
    $diagnostics = @($lines | Where-Object {
        $_ -match '(?i)(error|failed|failure|denied|cannot|could not|not allowed|mutex|lock|exception|fatal|abort)'
    } | Select-Object -Last 20)
    if ($diagnostics.Count -eq 0) { $diagnostics = @($lines | Select-Object -Last 20) }
    $diagnostics = @($diagnostics | ForEach-Object {
        [regex]::Replace([string]$_, '(?i)\b(token|secret|password|authorization)\b\s*[:=]\s*\S+', '$1=<redacted>')
    })
    [pscustomobject]@{
        ExitCode = $ExitCode
        LogFound = $true
        LogPath = $LogPath
        DiagnosticLines = $diagnostics
    }
}
