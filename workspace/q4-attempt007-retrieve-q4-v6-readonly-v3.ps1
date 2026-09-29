#Requires -Version 5.1

[CmdletBinding()]
param(
    [ValidateSet('Audit', 'HarnessDefinitions', 'Launch')]
    [string] $Mode = 'Audit'
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

# Audit is strictly local and cannot start ssh. Launch performs at most one
# read-only connection and creates the authenticated local output with
# FileMode.CreateNew only after the remote process has completed successfully.
$RemoteScriptName = 'q4-attempt007-retrieve-q4-v6-readonly-v1.remote.sh'
$KnownHostsName = 'q4-attempt007-known-hosts-v1'
$OutputName = 'm4_sparse_multicast_run002_preactivation_v6.attempt-007.retrieved-v3.json'

$RemoteScriptPath = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot $RemoteScriptName))
$KnownHostsPath = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot $KnownHostsName))
$OutputPath = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot $OutputName))
$ControllerPath = [IO.Path]::GetFullPath($PSCommandPath)

$RemoteScriptBytesExpected = 4642L
$RemoteScriptSha256Expected = 'f22b8d608a6172fa88585bf29754b0cf87afb395d36615cc126fd7056905d8b5'
$KnownHostsBytesExpected = 95L
$KnownHostsSha256Expected = '54a143596ae5edb071e560ae007781fe9618273be6a7c893f8159adb5412cebd'
$OutputBytesExpected = 29374L
$OutputSha256Expected = '9816e7c4901a176e05d6ea680e4728f02c31f0136a7fedd58135c7f734b51212'

$SshPath = 'C:\Windows\System32\OpenSSH\ssh.exe'
$IdentityPath = 'C:\Users\eyupa\Desktop\crbrs.pem'
$RemoteTarget = 'ubuntu@16.171.34.189'
$RemoteCommand = '/usr/bin/env -i HOME=/home/ubuntu USER=ubuntu LOGNAME=ubuntu PATH=/usr/bin:/bin /usr/bin/bash --noprofile --norc -s'
$KnownHostsSshPath = $KnownHostsPath.Replace('\', '/')
$Utf8Strict = New-Object Text.UTF8Encoding($false, $true)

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
    '-o', 'HostKeyAlias=16.171.34.189',
    '-o', 'CheckHostIP=yes',
    '-o', 'CanonicalizeHostname=no',
    '-o', 'UpdateHostKeys=no',
    '-o', 'VerifyHostKeyDNS=no',
    '-o', 'ProxyCommand=none',
    '-o', 'ProxyJump=none',
    '-o', 'ProxyUseFdpass=no',
    '-o', 'ControlMaster=no',
    '-o', 'ControlPath=none',
    '-o', 'ControlPersist=no',
    '-o', 'ClearAllForwardings=yes',
    '-o', 'ExitOnForwardFailure=yes',
    '-o', 'GatewayPorts=no',
    '-o', 'ForwardAgent=no',
    '-o', 'ForwardX11=no',
    '-o', 'ForwardX11Trusted=no',
    '-o', 'Tunnel=no',
    '-o', 'PermitLocalCommand=no',
    '-o', 'KnownHostsCommand=none',
    '-o', 'EscapeChar=none',
    '-o', 'RequestTTY=no',
    '-o', 'LogLevel=ERROR',
    $RemoteTarget,
    $RemoteCommand
)

function Stop-Retriever {
    param([Parameter(Mandatory = $true)][string] $Message)
    throw "Q4_READONLY_RETRIEVER_V3_ERROR: $Message"
}

function Assert-ControllerAstContract {
    $tokens = $null
    $errors = $null
    $ast = [Management.Automation.Language.Parser]::ParseFile(
        $ControllerPath,
        [ref] $tokens,
        [ref] $errors
    )
    if ($errors.Count -ne 0) {
        Stop-Retriever "controller has PowerShell parse errors: $($errors[0])"
    }
    $finallyCommands = @(
        $ast.FindAll(
            {
                param($node)
                $node -is [Management.Automation.Language.CommandAst] -and
                    $node.GetCommandName() -ceq 'finally'
            },
            $true
        )
    )
    if ($finallyCommands.Count -ne 0) {
        Stop-Retriever 'controller contains a command AST named finally'
    }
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
        Stop-Retriever "required file is absent: $LiteralPath"
    }
    $attributes = [IO.File]::GetAttributes($LiteralPath)
    if (($attributes -band [IO.FileAttributes]::Directory) -ne 0) {
        Stop-Retriever "required file is a directory: $LiteralPath"
    }
    if (($attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0) {
        Stop-Retriever "required file is a reparse point: $LiteralPath"
    }
}

function Assert-ReadOnlyFile {
    param([Parameter(Mandatory = $true)][string] $LiteralPath)
    Assert-RegularNonReparseFile $LiteralPath
    $attributes = [IO.File]::GetAttributes($LiteralPath)
    if (($attributes -band [IO.FileAttributes]::ReadOnly) -eq 0) {
        Stop-Retriever "required file is not read-only: $LiteralPath"
    }
}

function Test-AnyPathEntry {
    param([Parameter(Mandatory = $true)][string] $LiteralPath)
    if ([IO.File]::Exists($LiteralPath) -or [IO.Directory]::Exists($LiteralPath)) {
        return $true
    }
    return [bool] (Get-Item -Force -LiteralPath $LiteralPath -ErrorAction SilentlyContinue)
}

function Read-AuthenticatedFile {
    param(
        [Parameter(Mandatory = $true)][string] $LiteralPath,
        [Parameter(Mandatory = $true)][long] $ExpectedBytes,
        [Parameter(Mandatory = $true)][string] $ExpectedSha256
    )
    Assert-RegularNonReparseFile $LiteralPath
    $before = Get-Item -Force -LiteralPath $LiteralPath
    $bytes = [IO.File]::ReadAllBytes($LiteralPath)
    $after = Get-Item -Force -LiteralPath $LiteralPath
    if (
        $before.Length -ne $after.Length -or
        $before.CreationTimeUtc.Ticks -ne $after.CreationTimeUtc.Ticks -or
        $before.LastWriteTimeUtc.Ticks -ne $after.LastWriteTimeUtc.Ticks -or
        $before.Attributes -ne $after.Attributes
    ) {
        Stop-Retriever "file identity changed during read: $LiteralPath"
    }
    if ($bytes.LongLength -ne $ExpectedBytes) {
        Stop-Retriever "wrong byte length for ${LiteralPath}: expected $ExpectedBytes, observed $($bytes.LongLength)"
    }
    $observedSha256 = Get-Sha256Hex $bytes
    if ($observedSha256 -cne $ExpectedSha256) {
        Stop-Retriever "wrong SHA-256 for ${LiteralPath}: expected $ExpectedSha256, observed $observedSha256"
    }
    return ,$bytes
}

function Assert-RemoteScript {
    param([Parameter(Mandatory = $true)][byte[]] $Bytes)
    $text = $Utf8Strict.GetString($Bytes)
    if ($text.Contains("`0") -or $text.Contains("`r")) {
        Stop-Retriever 'remote script is not NUL-free, LF-only UTF-8'
    }
    if (-not $text.EndsWith("`n", [StringComparison]::Ordinal)) {
        Stop-Retriever 'remote script lacks its final LF'
    }
    $required = @(
        '#!/bin/bash',
        "exec /usr/bin/python3 -I -B -c '",
        'TARGET = "/home/ubuntu/wafer-qeq-m4-g10-9c920868-q4-attempt-007/provenance/qualifications/m4_sparse_multicast_run002_preactivation_v6.json"',
        'EXPECTED_BYTES = 29374',
        'EXPECTED_SHA256 = "9816e7c4901a176e05d6ea680e4728f02c31f0136a7fedd58135c7f734b51212"',
        'flags = os.O_RDONLY | os.O_CLOEXEC | os.O_NOATIME | os.O_NOFOLLOW',
        'os.write(1, view[emitted:])'
    )
    foreach ($needle in $required) {
        if (-not $text.Contains($needle)) {
            Stop-Retriever "remote script contract is missing: $needle"
        }
    }
    if (([regex]::Matches($text, 'os\.write\(1, view\[emitted:\]\)')).Count -ne 1) {
        Stop-Retriever 'remote script target-emission count differs from one'
    }
}

function Assert-Q4Payload {
    param([Parameter(Mandatory = $true)][byte[]] $Bytes)
    if ($Bytes.LongLength -ne $OutputBytesExpected) {
        Stop-Retriever "retrieved Q4 byte length differs: expected $OutputBytesExpected, observed $($Bytes.LongLength)"
    }
    $observedSha256 = Get-Sha256Hex $Bytes
    if ($observedSha256 -cne $OutputSha256Expected) {
        Stop-Retriever "retrieved Q4 SHA-256 differs: expected $OutputSha256Expected, observed $observedSha256"
    }
    if ($Bytes[$Bytes.Length - 1] -ne 10 -or $Bytes -contains 13 -or $Bytes -contains 0) {
        Stop-Retriever 'retrieved Q4 is not final-LF, LF-only, and NUL-free'
    }
    $lfCount = 0
    foreach ($value in $Bytes) {
        if ($value -eq 10) { $lfCount++ }
    }
    if ($lfCount -ne 1) {
        Stop-Retriever "retrieved Q4 line count differs from canonical one-line JSON: observed LF count $lfCount"
    }
    try {
        [void] (ConvertFrom-Json -InputObject ($Utf8Strict.GetString($Bytes)))
    }
    catch {
        Stop-Retriever "retrieved Q4 is not valid UTF-8 JSON: $($_.Exception.Message)"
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

function Show-FrozenContract {
    param([Parameter(Mandatory = $true)][string] $OutputState)
    $argvJson = ConvertTo-Json -Compress -InputObject ([object[]](@($SshPath) + $SshArguments))
    Write-Output "REMOTE_SCRIPT_PATH=$RemoteScriptPath"
    Write-Output "REMOTE_SCRIPT_BYTES=$RemoteScriptBytesExpected"
    Write-Output "REMOTE_SCRIPT_SHA256=$RemoteScriptSha256Expected"
    Write-Output "REMOTE_TARGET_Q4_BYTES=$OutputBytesExpected"
    Write-Output "REMOTE_TARGET_Q4_SHA256=$OutputSha256Expected"
    Write-Output "LOCAL_OUTPUT_PATH=$OutputPath"
    Write-Output "LOCAL_OUTPUT_STATE=$OutputState"
    Write-Output "SSH_ARGV_JSON=$argvJson"
    Write-Output 'SSH_STDIN=exact authenticated remote script bytes'
}

function Publish-CapturedRawStreams {
    param(
        [Parameter(Mandatory = $true)][byte[]] $StdoutBytes,
        [Parameter(Mandatory = $true)][byte[]] $StderrBytes
    )
    [Console]::Error.WriteLine("SSH_STDOUT_BYTES=$($StdoutBytes.LongLength)")
    [Console]::Error.WriteLine("SSH_STDOUT_SHA256=$(Get-Sha256Hex $StdoutBytes)")
    [Console]::Error.WriteLine("SSH_STDOUT_BASE64=$([Convert]::ToBase64String($StdoutBytes))")
    [Console]::Error.WriteLine("SSH_STDERR_BYTES=$($StderrBytes.LongLength)")
    [Console]::Error.WriteLine("SSH_STDERR_SHA256=$(Get-Sha256Hex $StderrBytes)")
    [Console]::Error.WriteLine("SSH_STDERR_BASE64=$([Convert]::ToBase64String($StderrBytes))")
}

function Invoke-SingleReadOnlySsh {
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
    $startInfo.CreateNoWindow = $true

    $process = New-Object Diagnostics.Process
    $process.StartInfo = $startInfo
    $stdoutBuffer = New-Object IO.MemoryStream
    $stderrBuffer = New-Object IO.MemoryStream
    $stdoutTask = $null
    $stderrTask = $null
    $stdoutSetupError = $null
    $stderrSetupError = $null
    $writeError = $null
    $closeError = $null
    $waitError = $null
    $stdoutCaptureError = $null
    $stderrCaptureError = $null
    $exitCode = $null
    try {
        # Sole SSH start: no probe, retry, fallback, cleanup, or second call.
        if (-not $process.Start()) {
            Stop-Retriever 'the sole SSH process did not start'
        }
        try {
            $stdoutTask = $process.StandardOutput.BaseStream.CopyToAsync($stdoutBuffer)
        }
        catch {
            $stdoutSetupError = $_.Exception.Message
        }
        try {
            $stderrTask = $process.StandardError.BaseStream.CopyToAsync($stderrBuffer)
        }
        catch {
            $stderrSetupError = $_.Exception.Message
        }

        # Never send the remote script unless both raw stream drains are live.
        # This try/finally is deliberately paired around the conditional write
        # so stdin is closed on every path before the sole wait/drain decision.
        try {
            if ($null -eq $stdoutSetupError -and $null -eq $stderrSetupError) {
                try {
                    $offset = 0
                    $chunkBytes = 64 * 1024
                    while ($offset -lt $InputBytes.Length) {
                        $count = [Math]::Min($chunkBytes, $InputBytes.Length - $offset)
                        $process.StandardInput.BaseStream.Write($InputBytes, $offset, $count)
                        $offset += $count
                    }
                    $process.StandardInput.BaseStream.Flush()
                }
                catch {
                    $writeError = $_.Exception.Message
                }
            }
        }
        finally {
            try {
                $process.StandardInput.Close()
            }
            catch {
                $closeError = $_.Exception.Message
            }
        }

        try {
            $process.WaitForExit()
        }
        catch {
            $waitError = $_.Exception.Message
        }
        if ($null -ne $stdoutTask) {
            try { [void] $stdoutTask.GetAwaiter().GetResult() }
            catch { $stdoutCaptureError = $_.Exception.Message }
        }
        if ($null -ne $stderrTask) {
            try { [void] $stderrTask.GetAwaiter().GetResult() }
            catch { $stderrCaptureError = $_.Exception.Message }
        }
        try {
            if ($process.HasExited) { $exitCode = $process.ExitCode }
        }
        catch {
            if ($null -eq $waitError) { $waitError = $_.Exception.Message }
        }

        $stdoutBytes = $stdoutBuffer.ToArray()
        $stderrBytes = $stderrBuffer.ToArray()
        $failures = New-Object Collections.Generic.List[string]
        if ($null -ne $stdoutSetupError) { $failures.Add("stdout drain setup: $stdoutSetupError") }
        if ($null -ne $stderrSetupError) { $failures.Add("stderr drain setup: $stderrSetupError") }
        if ($null -ne $writeError) { $failures.Add("stdin write: $writeError") }
        if ($null -ne $closeError) { $failures.Add("stdin close: $closeError") }
        if ($null -ne $waitError) { $failures.Add("process wait: $waitError") }
        if ($null -ne $stdoutCaptureError) { $failures.Add("stdout capture: $stdoutCaptureError") }
        if ($null -ne $stderrCaptureError) { $failures.Add("stderr capture: $stderrCaptureError") }
        if ($null -eq $exitCode) {
            $failures.Add('exit code unavailable')
        }
        elseif ($exitCode -ne 0) {
            $failures.Add("exit code: $exitCode")
        }
        if ($stderrBytes.LongLength -ne 0) {
            $failures.Add("nonempty stderr: $($stderrBytes.LongLength) bytes")
        }
        if ($failures.Count -gt 0) {
            Publish-CapturedRawStreams $stdoutBytes $stderrBytes
            Stop-Retriever (
                'the sole read-only SSH process failed after raw stream capture (' +
                ([String]::Join('; ', $failures.ToArray())) +
                '); no local output was created and no retry is attempted'
            )
        }
        Assert-Q4Payload $stdoutBytes
        return ,$stdoutBytes
    }
    finally {
        # Deliberately do not kill, retry, or clean up the sole connection.
        $stdoutBuffer.Dispose()
        $stderrBuffer.Dispose()
        $process.Dispose()
    }
}

function Write-CreateNewAuthenticatedOutput {
    param([Parameter(Mandatory = $true)][byte[]] $Bytes)
    Assert-Q4Payload $Bytes
    if (Test-AnyPathEntry $OutputPath) {
        Stop-Retriever "no-clobber output collision: $OutputPath"
    }
    $stream = [IO.File]::Open(
        $OutputPath,
        [IO.FileMode]::CreateNew,
        [IO.FileAccess]::Write,
        [IO.FileShare]::None
    )
    try {
        $stream.Write($Bytes, 0, $Bytes.Length)
        $stream.Flush($true)
    }
    finally {
        $stream.Dispose()
    }
    $observed = Read-AuthenticatedFile $OutputPath $OutputBytesExpected $OutputSha256Expected
    Assert-Q4Payload $observed
    $attributes = [IO.File]::GetAttributes($OutputPath)
    [IO.File]::SetAttributes($OutputPath, ($attributes -bor [IO.FileAttributes]::ReadOnly))
    Assert-ReadOnlyFile $OutputPath
}

function Get-AuthenticatedLaunchInputs {
    Assert-ControllerAstContract
    $remoteScriptBytes = Read-AuthenticatedFile $RemoteScriptPath $RemoteScriptBytesExpected $RemoteScriptSha256Expected
    Assert-ReadOnlyFile $RemoteScriptPath
    Assert-RemoteScript $remoteScriptBytes
    [void] (Read-AuthenticatedFile $KnownHostsPath $KnownHostsBytesExpected $KnownHostsSha256Expected)
    Assert-ReadOnlyFile $KnownHostsPath
    Assert-RegularNonReparseFile $SshPath
    Assert-RegularNonReparseFile $IdentityPath
    return ,$remoteScriptBytes
}

if ($Mode -ceq 'HarnessDefinitions') {
    return
}

$authenticatedRemoteScript = Get-AuthenticatedLaunchInputs

switch ($Mode) {
    'Audit' {
        if (Test-AnyPathEntry $OutputPath) {
            $observed = Read-AuthenticatedFile $OutputPath $OutputBytesExpected $OutputSha256Expected
            Assert-Q4Payload $observed
            Assert-ReadOnlyFile $OutputPath
            $outputState = 'authenticated-read-only'
        }
        else {
            $outputState = 'absent'
        }
        Show-FrozenContract $outputState
        Write-Output 'SSH_EXECUTED=false'
    }
    'Launch' {
        if (Test-AnyPathEntry $OutputPath) {
            Stop-Retriever "no-clobber output collision before SSH: $OutputPath"
        }
        Show-FrozenContract 'absent-before-sole-connection'
        $retrievedBytes = Invoke-SingleReadOnlySsh $authenticatedRemoteScript
        Write-CreateNewAuthenticatedOutput $retrievedBytes
        Write-Output "RETRIEVED_Q4_PATH=$OutputPath"
        Write-Output "RETRIEVED_Q4_BYTES=$OutputBytesExpected"
        Write-Output "RETRIEVED_Q4_SHA256=$OutputSha256Expected"
        Write-Output 'RETRIEVED_Q4_READONLY=true'
        Write-Output 'SSH_EXECUTED=true'
        Write-Output 'SSH_INVOCATIONS=1'
    }
}
