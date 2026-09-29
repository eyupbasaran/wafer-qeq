#Requires -Version 5.1

[CmdletBinding()]
param(
    [ValidateSet('Materialize', 'Audit', 'Launch')]
    [string] $Mode = 'Materialize'
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

# Attempt-006 one-connection materializer v1. Materialize and Audit never
# start ssh. Only an explicit Launch can perform the one frozen connection.
$TemplateName = 'q4-attempt006-one-connection-driver-v1.template.sh'
$PackageTarName = 'wafer-qeq-m4-q4-package-77131ff6-attempt-006-v2.tar'
$BundleName = 'wafer-qeq-m4-g8-77131ff68d2a.bundle'
$KnownHostsName = 'q4-attempt006-known-hosts-v1'
$OutputName = 'q4-attempt006-one-connection-driver-v1.materialized-v1.sh'

$TemplatePath = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot $TemplateName))
$PackageTarPath = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot $PackageTarName))
$BundlePath = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot $BundleName))
$KnownHostsPath = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot $KnownHostsName))
$OutputPath = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot $OutputName))

$TemplateBytesExpected = 64857L
$TemplateSha256Expected = 'f904ec1080bd739bd78fc50fa701347bca569ba1e8d274a7d6d7ee4418d88910'
$PackageTarBytesExpected = 389120L
$PackageTarSha256Expected = '672005ee2f7477a0197dc1b68dc04d9f48bb513578e2a74019da3c639c314f40'
$BundleBytesExpected = 3603010L
$BundleSha256Expected = '29150ebee53270ab627a2bb2d679b3d235ecc26ad32c45dcc3a6ab56987a1b6a'
$KnownHostsBytesExpected = 95L
$KnownHostsSha256Expected = '54a143596ae5edb071e560ae007781fe9618273be6a7c893f8159adb5412cebd'
$MaterializedBytesExpected = 5457666L
$MaterializedSha256Expected = 'c58d0a6a5bc0bc62ae65a37af4dd6e5b42e783bccdbf8f9cee900e01d7811e39'

$PackageMarker = '__Q4_G8_ATTEMPT006_PACKAGE_TAR_PAYLOAD__'
$PackageDelimiter = '__Q4_G8_ATTEMPT006_PACKAGE_TAR_BASE64__'
$BundleMarker = '__Q4_G8_BUNDLE_BASE64_PAYLOAD__'
$BundleDelimiter = '__Q4_G8_BUNDLE_BASE64__'
$PackagePayloadStartAnchor = "--keep-old-files --no-same-owner`n"
$BundlePayloadStartAnchor = "<<'$BundleDelimiter'`n"
$SuccessMarker = 'ATTEMPT006_QUALIFICATION_COMPLETE'
$Utf8Strict = New-Object Text.UTF8Encoding($false, $true)

$SshPath = 'C:\Windows\System32\OpenSSH\ssh.exe'
$IdentityPath = 'C:\Users\eyupa\Desktop\crbrs.pem'
$RemoteTarget = 'ubuntu@16.171.34.189'
$RemoteCommand = '/usr/bin/env -i HOME=/home/ubuntu USER=ubuntu LOGNAME=ubuntu PATH=/usr/bin:/bin /usr/bin/bash --noprofile --norc -s'
$KnownHostsSshPath = $KnownHostsPath.Replace('\', '/')
$SshArguments = @(
    '-F', 'NUL',
    '-T',
    '-i', $IdentityPath,
    '-o', 'IdentitiesOnly=yes',
    '-o', 'IdentityAgent=none',
    '-o', 'BatchMode=yes',
    '-o', 'PasswordAuthentication=no',
    '-o', 'KbdInteractiveAuthentication=no',
    '-o', 'PreferredAuthentications=publickey',
    '-o', 'NumberOfPasswordPrompts=0',
    '-o', 'ConnectionAttempts=1',
    '-o', ('UserKnownHostsFile="' + $KnownHostsSshPath + '"'),
    '-o', 'GlobalKnownHostsFile=NUL',
    '-o', 'StrictHostKeyChecking=yes',
    '-o', 'HostKeyAlgorithms=ssh-ed25519',
    '-o', 'UpdateHostKeys=no',
    '-o', 'VerifyHostKeyDNS=no',
    '-o', 'ProxyCommand=none',
    '-o', 'ProxyJump=none',
    '-o', 'ControlMaster=no',
    '-o', 'ControlPath=none',
    '-o', 'ControlPersist=no',
    '-o', 'ClearAllForwardings=yes',
    '-o', 'ForwardAgent=no',
    '-o', 'ForwardX11=no',
    '-o', 'PermitLocalCommand=no',
    '-o', 'KnownHostsCommand=none',
    '-o', 'EscapeChar=none',
    '-o', 'RequestTTY=no',
    '-o', 'LogLevel=ERROR',
    $RemoteTarget,
    $RemoteCommand
)

function Stop-Materializer {
    param([Parameter(Mandatory = $true)][string] $Message)
    throw "ATTEMPT006_MATERIALIZER_ERROR: $Message"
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

function Assert-ReadOnlyFile {
    param([Parameter(Mandatory = $true)][string] $LiteralPath)
    Assert-RegularNonReparseFile $LiteralPath
    $attributes = [IO.File]::GetAttributes($LiteralPath)
    if (($attributes -band [IO.FileAttributes]::ReadOnly) -eq 0) {
        Stop-Materializer "required file is not read-only: $LiteralPath"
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

function Assert-TextExactlyOnce {
    param(
        [Parameter(Mandatory = $true)][string] $Text,
        [Parameter(Mandatory = $true)][string] $Needle,
        [Parameter(Mandatory = $true)][string] $Label
    )
    $first = $Text.IndexOf($Needle, [StringComparison]::Ordinal)
    $last = $Text.LastIndexOf($Needle, [StringComparison]::Ordinal)
    if ($first -lt 0 -or $first -ne $last) {
        Stop-Materializer "$Label must occur exactly once"
    }
}

function ConvertTo-GnuBase64Payload {
    param([Parameter(Mandatory = $true)][byte[]] $Bytes)

    $flat = [Convert]::ToBase64String($Bytes)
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

function Get-ReverseDecodedHeredoc {
    param(
        [Parameter(Mandatory = $true)][string] $MaterializedText,
        [Parameter(Mandatory = $true)][string] $Delimiter,
        [Parameter(Mandatory = $true)][string] $PayloadStartAnchor,
        [Parameter(Mandatory = $true)][byte[]] $ExpectedBytes,
        [Parameter(Mandatory = $true)][string] $Label
    )

    $openingToken = "<<'$Delimiter'"
    $closingToken = "`n$Delimiter`n"
    Assert-TextExactlyOnce $MaterializedText $openingToken "$Label heredoc opening"
    Assert-TextExactlyOnce $MaterializedText $closingToken "$Label heredoc closing"
    Assert-TextExactlyOnce $MaterializedText $PayloadStartAnchor "$Label payload-start anchor"
    $openingOffset = $MaterializedText.IndexOf($openingToken, [StringComparison]::Ordinal)
    $anchorOffset = $MaterializedText.IndexOf($PayloadStartAnchor, [StringComparison]::Ordinal)
    $payloadOffset = $anchorOffset + $PayloadStartAnchor.Length
    $closingOffset = $MaterializedText.IndexOf($closingToken, $payloadOffset, [StringComparison]::Ordinal)
    if ($anchorOffset -lt $openingOffset -or $payloadOffset -le 0 -or $closingOffset -lt $payloadOffset) {
        Stop-Materializer "$Label heredoc boundaries are invalid"
    }
    $encoded = $MaterializedText.Substring($payloadOffset, $closingOffset - $payloadOffset)
    if ($encoded.Length -eq 0 -or $encoded.Contains("`r") -or $encoded.Contains("`0")) {
        Stop-Materializer "$Label base64 payload is empty or non-canonical"
    }
    try {
        $decoded = [Convert]::FromBase64String($encoded.Replace("`n", [String]::Empty))
    }
    catch {
        Stop-Materializer "$Label base64 payload cannot be decoded: $($_.Exception.Message)"
    }
    $canonical = ConvertTo-GnuBase64Payload $decoded
    if ($encoded -cne $canonical) {
        Stop-Materializer "$Label base64 payload is not canonical 76-column GNU form"
    }
    Assert-ByteArraysEqual $ExpectedBytes $decoded "$Label reverse-decoded payload"
    return ,$decoded
}

function Get-MaterializedBytes {
    $templateBytes = Read-AuthenticatedFile $TemplatePath $TemplateBytesExpected $TemplateSha256Expected
    $packageTarBytes = Read-AuthenticatedFile $PackageTarPath $PackageTarBytesExpected $PackageTarSha256Expected
    $bundleBytes = Read-AuthenticatedFile $BundlePath $BundleBytesExpected $BundleSha256Expected
    [void] (Read-AuthenticatedFile $KnownHostsPath $KnownHostsBytesExpected $KnownHostsSha256Expected)
    Assert-ReadOnlyFile $KnownHostsPath

    $templateText = $Utf8Strict.GetString($templateBytes)
    if ($templateText.Contains("`0") -or $templateText.Contains("`r")) {
        Stop-Materializer 'template is not NUL-free, LF-only UTF-8'
    }
    if (-not $templateText.EndsWith("`n", [StringComparison]::Ordinal)) {
        Stop-Materializer 'template lacks its final LF'
    }
    Assert-TextExactlyOnce $templateText $PackageMarker 'package payload marker'
    Assert-TextExactlyOnce $templateText $BundleMarker 'bundle payload marker'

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

    [void] (Get-ReverseDecodedHeredoc $materializedText $PackageDelimiter $PackagePayloadStartAnchor $packageTarBytes 'package')
    [void] (Get-ReverseDecodedHeredoc $materializedText $BundleDelimiter $BundlePayloadStartAnchor $bundleBytes 'bundle')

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

function Assert-MaterializedFile {
    param([Parameter(Mandatory = $true)][byte[]] $ExpectedBytes)
    Assert-ReadOnlyFile $OutputPath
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

function Assert-SuccessfulRemoteOutput {
    param(
        [Parameter(Mandatory = $true)][string] $Stdout,
        [Parameter(Mandatory = $true)][string] $Stderr
    )
    if ($Stderr -cne '') {
        Stop-Materializer 'the sole SSH process produced non-empty stderr'
    }
    if ($Stdout.Contains("`0") -or $Stdout.Contains("`r")) {
        Stop-Materializer 'the sole SSH stdout is not canonical LF-only text'
    }
    Assert-TextExactlyOnce $Stdout $SuccessMarker 'remote success marker'
    if (-not $Stdout.EndsWith("$SuccessMarker`n", [StringComparison]::Ordinal)) {
        Stop-Materializer 'remote success marker is not the exact final stdout line'
    }
}

function Invoke-SingleSsh {
    param([Parameter(Mandatory = $true)][byte[]] $InputBytes)
    Assert-RegularNonReparseFile $SshPath
    Assert-RegularNonReparseFile $IdentityPath
    [void] (Read-AuthenticatedFile $KnownHostsPath $KnownHostsBytesExpected $KnownHostsSha256Expected)
    Assert-ReadOnlyFile $KnownHostsPath

    $quotedArguments = foreach ($argument in $SshArguments) {
        ConvertTo-WindowsCommandLineArgument $argument
    }
    $startInfo = New-Object Diagnostics.ProcessStartInfo
    $startInfo.FileName = $SshPath
    $startInfo.Arguments = [String]::Join(' ', [string[]] $quotedArguments)
    $startInfo.UseShellExecute = $false
    $startInfo.RedirectStandardInput = $true
    $startInfo.RedirectStandardOutput = $true
    $startInfo.RedirectStandardError = $true
    $startInfo.StandardOutputEncoding = $Utf8Strict
    $startInfo.StandardErrorEncoding = $Utf8Strict
    $startInfo.CreateNoWindow = $true

    $process = New-Object Diagnostics.Process
    $process.StartInfo = $startInfo
    try {
        # Sole SSH start: no probe, retry, fallback, cleanup, or second call.
        if (-not $process.Start()) {
            Stop-Materializer 'the sole SSH process did not start'
        }
        $stdoutTask = $process.StandardOutput.ReadToEndAsync()
        $stderrTask = $process.StandardError.ReadToEndAsync()
        try {
            $process.StandardInput.BaseStream.Write($InputBytes, 0, $InputBytes.Length)
            $process.StandardInput.BaseStream.Flush()
        }
        finally {
            $process.StandardInput.Close()
        }
        $process.WaitForExit()
        $stdout = $stdoutTask.GetAwaiter().GetResult()
        $stderr = $stderrTask.GetAwaiter().GetResult()
        if ($process.ExitCode -ne 0) {
            Stop-Materializer "the sole SSH process exited $($process.ExitCode); state is preserved and no retry is attempted"
        }
        Assert-SuccessfulRemoteOutput $stdout $stderr
        return [PSCustomObject]@{ Stdout = $stdout; Stderr = $stderr }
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
        $captured = Invoke-SingleSsh $expectedMaterializedBytes
        Write-Output 'SSH_EXECUTED=true'
        Write-Output 'SSH_INVOCATIONS=1'
        [Console]::Out.Write($captured.Stdout)
    }
}
