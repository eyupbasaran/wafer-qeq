#Requires -Version 5.1

[CmdletBinding()]
param(
    [ValidateSet('Materialize', 'Audit', 'Launch')]
    [string] $Mode = 'Materialize'
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$TemplateName = 'q4-attempt003-one-connection-driver-v3.template.sh'
$PackageTarName = 'wafer-qeq-m4-q4-package-98b8805b-attempt-003-upload.tar'
$BundleName = 'wafer-qeq-m4-g5-98b8805bd69e.bundle'
$OutputName = 'q4-attempt003-one-connection-driver-v3.materialized-v1.sh'

$TemplatePath = [IO.Path]::GetFullPath((Join-Path -Path $PSScriptRoot -ChildPath $TemplateName))
$PackageTarPath = [IO.Path]::GetFullPath((Join-Path -Path $PSScriptRoot -ChildPath $PackageTarName))
$BundlePath = [IO.Path]::GetFullPath((Join-Path -Path $PSScriptRoot -ChildPath $BundleName))
$OutputPath = [IO.Path]::GetFullPath((Join-Path -Path $PSScriptRoot -ChildPath $OutputName))

$TemplateBytesExpected = 20289L
$TemplateSha256Expected = '3db46f110d3df141d643b91c99ca209029f58bae4bf6da15cf6ad698e3477732'
$PackageTarBytesExpected = 194560L
$PackageTarSha256Expected = '2a76591e4924fad6570780de8f1be362116f2eb082b52b1492f694828711400a'
$BundleBytesExpected = 3525712L
$BundleSha256Expected = '8c14200953f5cedd37515735eeaadc45506c4295fa48b2207aabf6090f554810'

$PackageMarker = '__Q4_G5_ATTEMPT003_PACKAGE_TAR_PAYLOAD__'
$BundleMarker = '__Q4_G5_BUNDLE_BASE64_PAYLOAD__'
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
    throw "ATTEMPT003_MATERIALIZER_ERROR: $Message"
}

function Get-Sha256Hex {
    param([Parameter(Mandatory = $true)][byte[]] $Bytes)

    $sha256 = [Security.Cryptography.SHA256]::Create()
    try {
        $digest = $sha256.ComputeHash($Bytes)
        return ([BitConverter]::ToString($digest)).Replace('-', '').ToLowerInvariant()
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

    Assert-RegularNonReparseFile -LiteralPath $LiteralPath
    $bytes = [IO.File]::ReadAllBytes($LiteralPath)
    if ($bytes.LongLength -ne $ExpectedBytes) {
        Stop-Materializer "wrong byte length for ${LiteralPath}: expected $ExpectedBytes, observed $($bytes.LongLength)"
    }
    $observedSha256 = Get-Sha256Hex -Bytes $bytes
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

    # GNU base64 wraps at 76 columns. The template supplies the final LF after
    # the marker, so this function intentionally omits a second trailing LF.
    $flat = [Convert]::ToBase64String($Bytes)
    $builder = New-Object Text.StringBuilder ($flat.Length + [Math]::Ceiling($flat.Length / 76.0))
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
    $templateBytes = Read-AuthenticatedFile `
        -LiteralPath $TemplatePath `
        -ExpectedBytes $TemplateBytesExpected `
        -ExpectedSha256 $TemplateSha256Expected
    $packageTarBytes = Read-AuthenticatedFile `
        -LiteralPath $PackageTarPath `
        -ExpectedBytes $PackageTarBytesExpected `
        -ExpectedSha256 $PackageTarSha256Expected
    $bundleBytes = Read-AuthenticatedFile `
        -LiteralPath $BundlePath `
        -ExpectedBytes $BundleBytesExpected `
        -ExpectedSha256 $BundleSha256Expected

    $templateText = $Utf8Strict.GetString($templateBytes)
    if ($templateText.Contains("`0")) {
        Stop-Materializer 'template contains NUL'
    }
    if ($templateText.Contains("`r")) {
        Stop-Materializer 'template is not LF-only'
    }
    if (-not $templateText.EndsWith("`n", [StringComparison]::Ordinal)) {
        Stop-Materializer 'template lacks its final LF'
    }
    Assert-MarkerExactlyOnce -Text $templateText -Marker $PackageMarker
    Assert-MarkerExactlyOnce -Text $templateText -Marker $BundleMarker

    $packagePayload = ConvertTo-GnuBase64Payload -Bytes $packageTarBytes
    $bundlePayload = ConvertTo-GnuBase64Payload -Bytes $bundleBytes
    $materializedText = $templateText.Replace($PackageMarker, $packagePayload)
    $materializedText = $materializedText.Replace($BundleMarker, $bundlePayload)

    if ($materializedText.Contains($PackageMarker) -or $materializedText.Contains($BundleMarker)) {
        Stop-Materializer 'a payload marker survived materialization'
    }
    if ($materializedText.Contains("`0") -or $materializedText.Contains("`r")) {
        Stop-Materializer 'materialized script is not NUL-free, LF-only UTF-8'
    }
    if (-not $materializedText.EndsWith("`n", [StringComparison]::Ordinal)) {
        Stop-Materializer 'materialized script lacks its final LF'
    }
    return ,$Utf8Strict.GetBytes($materializedText)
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

    Assert-RegularNonReparseFile -LiteralPath $OutputPath
    $attributes = [IO.File]::GetAttributes($OutputPath)
    if (($attributes -band [IO.FileAttributes]::ReadOnly) -eq 0) {
        Stop-Materializer "materialized script is not frozen read-only: $OutputPath"
    }
    $observedBytes = [IO.File]::ReadAllBytes($OutputPath)
    Assert-ByteArraysEqual -Expected $ExpectedBytes -Observed $observedBytes -Label 'materialized script'
    $expectedSha256 = Get-Sha256Hex -Bytes $ExpectedBytes
    $observedSha256 = Get-Sha256Hex -Bytes $observedBytes
    if ($observedSha256 -cne $expectedSha256) {
        Stop-Materializer "materialized script SHA-256 differs: expected $expectedSha256, observed $observedSha256"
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

    Assert-RegularNonReparseFile -LiteralPath $SshPath
    Assert-RegularNonReparseFile -LiteralPath $IdentityPath

    $quotedArguments = foreach ($argument in $SshArguments) {
        ConvertTo-WindowsCommandLineArgument -Argument $argument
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
        # This is the helper's sole SSH process start. There is no probe, retry,
        # fallback transport, cleanup, or second invocation anywhere in it.
        if (-not $process.Start()) {
            Stop-Materializer 'the sole SSH process did not start'
        }
        try {
            $process.StandardInput.BaseStream.Write($InputBytes, 0, $InputBytes.Length)
            $process.StandardInput.BaseStream.Flush()
            $process.StandardInput.Close()
        }
        finally {
            if (-not $process.StandardInput.BaseStream.CanWrite) {
                # Already closed after the only permitted input stream.
            }
            else {
                $process.StandardInput.Close()
            }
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

        $writtenBytes = [IO.File]::ReadAllBytes($OutputPath)
        Assert-ByteArraysEqual -Expected $expectedMaterializedBytes -Observed $writtenBytes -Label 'new materialized script'
        $attributes = [IO.File]::GetAttributes($OutputPath)
        [IO.File]::SetAttributes($OutputPath, ($attributes -bor [IO.FileAttributes]::ReadOnly))
        $identity = Assert-MaterializedFile -ExpectedBytes $expectedMaterializedBytes
        Show-FrozenIdentityAndArgv -Identity $identity
        Write-Output 'SSH_EXECUTED=false'
    }
    'Audit' {
        $identity = Assert-MaterializedFile -ExpectedBytes $expectedMaterializedBytes
        Show-FrozenIdentityAndArgv -Identity $identity
        Write-Output 'SSH_EXECUTED=false'
    }
    'Launch' {
        $identity = Assert-MaterializedFile -ExpectedBytes $expectedMaterializedBytes
        Show-FrozenIdentityAndArgv -Identity $identity
        Invoke-SingleSsh -InputBytes $expectedMaterializedBytes
        Write-Output 'SSH_EXECUTED=true'
        Write-Output 'SSH_INVOCATIONS=1'
    }
}
