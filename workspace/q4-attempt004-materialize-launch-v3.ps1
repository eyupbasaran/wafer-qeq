#Requires -Version 5.1

[CmdletBinding()]
param(
    [ValidateSet('Materialize', 'Audit', 'Launch')]
    [string] $Mode = 'Materialize'
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

# Attempt-004 corrected one-connection materializer v3. Materialize and Audit
# never open SSH; only explicit Launch can perform the sole frozen SSH argv.
$TemplateName = 'q4-attempt004-one-connection-driver-v4.template.sh'
$PackageTarName = 'wafer-qeq-m4-q4-package-72a56bd5-attempt-004.tar'
$BundleName = 'wafer-qeq-m4-g6-72a56bd5a376.bundle'
$OutputName = 'q4-attempt004-one-connection-driver-v4.materialized-v3.sh'

$TemplatePath = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot $TemplateName))
$PackageTarPath = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot $PackageTarName))
$BundlePath = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot $BundleName))
$OutputPath = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot $OutputName))

$TemplateBytesExpected = 28600L
$TemplateSha256Expected = '4003adf259b8d5e712ef49af6e9de252771cc7124465c3851ddf7ff8635e2edf'
$PackageTarBytesExpected = 225280L
$PackageTarSha256Expected = 'e104bc82fc8f3dd13982f4817c14bbd280c5539caa8ddfffe6f136ec6772990c'
$BundleBytesExpected = 3561224L
$BundleSha256Expected = '601bd36371510355920214681945cc3816bcf4743a91ba1219d3773469212cac'
$MaterializedBytesExpected = 5143634L
$MaterializedSha256Expected = 'fa9124762e098c7b6f7e250f7d65fd027c4c2498cfec161a891e81dfbf0aaa31'

$PackageMarker = '__Q4_G6_ATTEMPT004_PACKAGE_TAR_PAYLOAD__'
$BundleMarker = '__Q4_G6_BUNDLE_BASE64_PAYLOAD__'
$Utf8Strict = New-Object Text.UTF8Encoding($false, $true)

$SshPath = 'C:\Windows\System32\OpenSSH\ssh.exe'
$IdentityPath = 'C:\Users\eyupa\Desktop\crbrs.pem'
$RemoteTarget = 'ubuntu@16.171.34.189'
$RemoteCommand = '/usr/bin/env -i HOME=/home/ubuntu USER=ubuntu LOGNAME=ubuntu PATH=/usr/bin:/bin /usr/bin/bash --noprofile --norc -s'
$SshArguments = @(
    '-T',
    '-i', $IdentityPath,
    '-o', 'IdentitiesOnly=yes',
    '-o', 'BatchMode=yes',
    '-o', 'ConnectionAttempts=1',
    $RemoteTarget,
    $RemoteCommand
)

function Stop-Materializer {
    param([Parameter(Mandatory = $true)][string] $Message)
    throw "ATTEMPT004_MATERIALIZER_ERROR: $Message"
}

function Get-Sha256Hex {
    param([Parameter(Mandatory = $true)][byte[]] $Bytes)
    $sha256 = [Security.Cryptography.SHA256]::Create()
    try {
        return ([BitConverter]::ToString($sha256.ComputeHash($Bytes))).Replace('-', '').ToLowerInvariant()
    }
    finally {
        $sha256.Dispose()
    }
}

function Assert-RegularNonReparseFile {
    param([Parameter(Mandatory = $true)][string] $LiteralPath)
    if (-not [IO.File]::Exists($LiteralPath)) {
        Stop-Materializer "required file is absent: $LiteralPath"
    }
    $attributes = [IO.File]::GetAttributes($LiteralPath)
    if (($attributes -band [IO.FileAttributes]::Directory) -ne 0) {
        Stop-Materializer "required file is a directory: $LiteralPath"
    }
    if (($attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0) {
        Stop-Materializer "required file is a reparse point: $LiteralPath"
    }
}

function Read-AuthenticatedFile {
    param(
        [Parameter(Mandatory = $true)][string] $LiteralPath,
        [Parameter(Mandatory = $true)][long] $ExpectedBytes,
        [Parameter(Mandatory = $true)][string] $ExpectedSha256
    )
    Assert-RegularNonReparseFile $LiteralPath
    $bytes = [IO.File]::ReadAllBytes($LiteralPath)
    if ($bytes.LongLength -ne $ExpectedBytes) {
        Stop-Materializer "wrong byte length for ${LiteralPath}: expected $ExpectedBytes, observed $($bytes.LongLength)"
    }
    $observedSha256 = Get-Sha256Hex $bytes
    if ($observedSha256 -cne $ExpectedSha256) {
        Stop-Materializer "wrong SHA-256 for ${LiteralPath}: expected $ExpectedSha256, observed $observedSha256"
    }
    return ,$bytes
}

function Assert-MarkerExactlyOnce {
    param(
        [Parameter(Mandatory = $true)][string] $Text,
        [Parameter(Mandatory = $true)][string] $Marker
    )
    $first = $Text.IndexOf($Marker, [StringComparison]::Ordinal)
    $last = $Text.LastIndexOf($Marker, [StringComparison]::Ordinal)
    if ($first -lt 0 -or $first -ne $last) {
        Stop-Materializer "payload marker must occur exactly once: $Marker"
    }
}

function ConvertTo-GnuBase64Payload {
    param([Parameter(Mandatory = $true)][byte[]] $Bytes)

    $flat = [Convert]::ToBase64String($Bytes)
    # Do not pass a constructor argument through New-Object here. On Windows
    # PowerShell 5.1 that syntax can select StringBuilder(string), seeding the
    # payload with the decimal capacity. A parameterless builder is canonical.
    $builder = New-Object Text.StringBuilder
    for ($offset = 0; $offset -lt $flat.Length; $offset += 76) {
        if ($offset -gt 0) {
            [void] $builder.Append("`n")
        }
        $count = [Math]::Min(76, $flat.Length - $offset)
        [void] $builder.Append($flat, $offset, $count)
    }
    return $builder.ToString()
}

function Get-MaterializedBytes {
    $templateBytes = Read-AuthenticatedFile $TemplatePath $TemplateBytesExpected $TemplateSha256Expected
    $packageTarBytes = Read-AuthenticatedFile $PackageTarPath $PackageTarBytesExpected $PackageTarSha256Expected
    $bundleBytes = Read-AuthenticatedFile $BundlePath $BundleBytesExpected $BundleSha256Expected

    $templateText = $Utf8Strict.GetString($templateBytes)
    if ($templateText.Contains("`0") -or $templateText.Contains("`r")) {
        Stop-Materializer 'template is not NUL-free, LF-only UTF-8'
    }
    if (-not $templateText.EndsWith("`n", [StringComparison]::Ordinal)) {
        Stop-Materializer 'template lacks its final LF'
    }
    Assert-MarkerExactlyOnce $templateText $PackageMarker
    Assert-MarkerExactlyOnce $templateText $BundleMarker

    $materializedText = $templateText.Replace(
        $PackageMarker,
        (ConvertTo-GnuBase64Payload $packageTarBytes)
    )
    $materializedText = $materializedText.Replace(
        $BundleMarker,
        (ConvertTo-GnuBase64Payload $bundleBytes)
    )
    if ($materializedText.Contains($PackageMarker) -or $materializedText.Contains($BundleMarker)) {
        Stop-Materializer 'a payload marker survived materialization'
    }
    if ($materializedText.Contains("`0") -or $materializedText.Contains("`r")) {
        Stop-Materializer 'materialized script is not NUL-free, LF-only UTF-8'
    }
    if (-not $materializedText.EndsWith("`n", [StringComparison]::Ordinal)) {
        Stop-Materializer 'materialized script lacks its final LF'
    }

    $materializedBytes = $Utf8Strict.GetBytes($materializedText)
    if ($materializedBytes.LongLength -ne $MaterializedBytesExpected) {
        Stop-Materializer "canonical materialized length differs: expected $MaterializedBytesExpected, observed $($materializedBytes.LongLength)"
    }
    $materializedSha256 = Get-Sha256Hex $materializedBytes
    if ($materializedSha256 -cne $MaterializedSha256Expected) {
        Stop-Materializer "canonical materialized SHA-256 differs: expected $MaterializedSha256Expected, observed $materializedSha256"
    }
    return ,$materializedBytes
}

function Assert-ByteArraysEqual {
    param(
        [Parameter(Mandatory = $true)][byte[]] $Expected,
        [Parameter(Mandatory = $true)][byte[]] $Observed,
        [Parameter(Mandatory = $true)][string] $Label
    )
    if ($Expected.LongLength -ne $Observed.LongLength) {
        Stop-Materializer "$Label length differs: expected $($Expected.LongLength), observed $($Observed.LongLength)"
    }
    for ($index = 0L; $index -lt $Expected.LongLength; $index++) {
        if ($Expected[$index] -ne $Observed[$index]) {
            Stop-Materializer "$Label differs at byte offset $index"
        }
    }
}

function Assert-MaterializedFile {
    param([Parameter(Mandatory = $true)][byte[]] $ExpectedBytes)
    Assert-RegularNonReparseFile $OutputPath
    $attributes = [IO.File]::GetAttributes($OutputPath)
    if (($attributes -band [IO.FileAttributes]::ReadOnly) -eq 0) {
        Stop-Materializer "materialized script is not frozen read-only: $OutputPath"
    }
    $observedBytes = [IO.File]::ReadAllBytes($OutputPath)
    Assert-ByteArraysEqual $ExpectedBytes $observedBytes 'materialized script'
    $observedSha256 = Get-Sha256Hex $observedBytes
    if ($observedSha256 -cne $MaterializedSha256Expected) {
        Stop-Materializer "materialized script SHA-256 differs: expected $MaterializedSha256Expected, observed $observedSha256"
    }
    return [PSCustomObject]@{
        Path = $OutputPath
        Bytes = $observedBytes.LongLength
        Sha256 = $observedSha256
        ReadOnly = $true
    }
}

function ConvertTo-WindowsCommandLineArgument {
    param([Parameter(Mandatory = $true)][string] $Argument)
    if ($Argument.Length -gt 0 -and $Argument -notmatch '[\s"]') {
        return $Argument
    }
    $builder = New-Object Text.StringBuilder
    [void] $builder.Append('"')
    $backslashes = 0
    foreach ($character in $Argument.ToCharArray()) {
        if ($character -eq '\') {
            $backslashes++
            continue
        }
        if ($character -eq '"') {
            [void] $builder.Append(('\' * (($backslashes * 2) + 1)))
            [void] $builder.Append('"')
            $backslashes = 0
            continue
        }
        if ($backslashes -gt 0) {
            [void] $builder.Append(('\' * $backslashes))
            $backslashes = 0
        }
        [void] $builder.Append($character)
    }
    if ($backslashes -gt 0) {
        [void] $builder.Append(('\' * ($backslashes * 2)))
    }
    [void] $builder.Append('"')
    return $builder.ToString()
}

function Show-FrozenIdentityAndArgv {
    param([Parameter(Mandatory = $true)] $Identity)
    $argvJson = ConvertTo-Json -Compress -InputObject ([object[]](@($SshPath) + $SshArguments))
    Write-Output "MATERIALIZED_PATH=$($Identity.Path)"
    Write-Output "MATERIALIZED_BYTES=$($Identity.Bytes)"
    Write-Output "MATERIALIZED_SHA256=$($Identity.Sha256)"
    Write-Output "MATERIALIZED_READONLY=$($Identity.ReadOnly.ToString().ToLowerInvariant())"
    Write-Output "SSH_ARGV_JSON=$argvJson"
    Write-Output 'SSH_STDIN=exact materialized file bytes'
}

function Invoke-SingleSsh {
    param([Parameter(Mandatory = $true)][byte[]] $InputBytes)
    Assert-RegularNonReparseFile $SshPath
    Assert-RegularNonReparseFile $IdentityPath

    $quotedArguments = foreach ($argument in $SshArguments) {
        ConvertTo-WindowsCommandLineArgument $argument
    }
    $startInfo = New-Object Diagnostics.ProcessStartInfo
    $startInfo.FileName = $SshPath
    $startInfo.Arguments = [String]::Join(' ', [string[]] $quotedArguments)
    $startInfo.UseShellExecute = $false
    $startInfo.RedirectStandardInput = $true
    $startInfo.CreateNoWindow = $false

    $process = New-Object Diagnostics.Process
    $process.StartInfo = $startInfo
    try {
        # Sole SSH start: no probe, retry, fallback, cleanup, or second call.
        if (-not $process.Start()) {
            Stop-Materializer 'the sole SSH process did not start'
        }
        try {
            $process.StandardInput.BaseStream.Write($InputBytes, 0, $InputBytes.Length)
            $process.StandardInput.BaseStream.Flush()
        }
        finally {
            $process.StandardInput.Close()
        }
        $process.WaitForExit()
        if ($process.ExitCode -ne 0) {
            Stop-Materializer "the sole SSH process exited $($process.ExitCode); state is preserved and no retry is attempted"
        }
    }
    finally {
        $process.Dispose()
    }
}

$expectedMaterializedBytes = Get-MaterializedBytes

switch ($Mode) {
    'Materialize' {
        if ([IO.File]::Exists($OutputPath) -or [IO.Directory]::Exists($OutputPath)) {
            Stop-Materializer "no-clobber output collision: $OutputPath"
        }
        $stream = [IO.File]::Open(
            $OutputPath,
            [IO.FileMode]::CreateNew,
            [IO.FileAccess]::Write,
            [IO.FileShare]::None
        )
        try {
            $stream.Write($expectedMaterializedBytes, 0, $expectedMaterializedBytes.Length)
            $stream.Flush($true)
        }
        finally {
            $stream.Dispose()
        }

        Assert-ByteArraysEqual $expectedMaterializedBytes ([IO.File]::ReadAllBytes($OutputPath)) 'new materialized script'
        $attributes = [IO.File]::GetAttributes($OutputPath)
        [IO.File]::SetAttributes($OutputPath, ($attributes -bor [IO.FileAttributes]::ReadOnly))
        $identity = Assert-MaterializedFile $expectedMaterializedBytes
        Show-FrozenIdentityAndArgv $identity
        Write-Output 'SSH_EXECUTED=false'
    }
    'Audit' {
        $identity = Assert-MaterializedFile $expectedMaterializedBytes
        Show-FrozenIdentityAndArgv $identity
        Write-Output 'SSH_EXECUTED=false'
    }
    'Launch' {
        $identity = Assert-MaterializedFile $expectedMaterializedBytes
        Show-FrozenIdentityAndArgv $identity
        Invoke-SingleSsh $expectedMaterializedBytes
        Write-Output 'SSH_EXECUTED=true'
        Write-Output 'SSH_INVOCATIONS=1'
    }
}
