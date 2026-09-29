#Requires -Version 5.1

[CmdletBinding()]
param(
    [ValidateSet('Audit', 'Launch')]
    [string] $Mode = 'Audit'
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

# V4 changes only Windows OpenSSH known-hosts argv custody. Audit is the
# default and runs ssh.exe -G only. Launch is the sole connection path.
# Stdin errors are evidence: all streams are drained and emitted before
# rejection. There is no retry, fallback, cleanup, temp file, or second Start.

$AuditPath = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot 'q4-attempt006-failure-readonly-audit-v3.sh'))
$AuditBytesExpected = 27243L
$AuditSha256Expected = '486cdd7c181ad3e96896c6b6fea103d323c590b1700120b2a20b64f6e85265dc'
$SshPath = 'C:\Windows\System32\OpenSSH\ssh.exe'
$SshBytesExpected = 1255424L
$SshSha256Expected = '6250fd52163fe99a0dc49403ed1b4bbef9b764bdb7bada017a93d057d9376a42'
$IdentityPath = 'C:\Users\eyupa\Desktop\crbrs.pem'
$IdentityBytesExpected = 1674L
$IdentitySha256Expected = '721239576fc543a7053ac5e227571a7a428ab59011b7658a4e8cec817456b3c3'
$KnownHostsPath = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot 'q4-attempt006-known-hosts-v1'))
$KnownHostsBytesExpected = 95L
$KnownHostsSha256Expected = '54a143596ae5edb071e560ae007781fe9618273be6a7c893f8159adb5412cebd'
$KnownHostsSshPath = $KnownHostsPath.Replace('\', '/')
$KnownHostsOption = 'UserKnownHostsFile="' + $KnownHostsSshPath + '"'
$RemoteTarget = 'ubuntu@16.171.34.189'
$RemoteCommand = '/usr/bin/env -i HOME=/home/ubuntu USER=ubuntu LOGNAME=ubuntu PATH=/usr/bin:/bin /usr/bin/bash --noprofile --norc -s'
$SshArguments = [string[]] @(
    '-T', '-F', 'NUL', '-i', $IdentityPath,
    '-o', 'IdentitiesOnly=yes',
    '-o', 'BatchMode=yes',
    '-o', 'ConnectionAttempts=1',
    '-o', $KnownHostsOption,
    '-o', 'StrictHostKeyChecking=yes',
    '-o', 'HostKeyAlgorithms=ssh-ed25519',
    '-o', 'UpdateHostKeys=no',
    '-o', 'GlobalKnownHostsFile=NUL',
    '-o', 'VerifyHostKeyDNS=no',
    '-o', 'ProxyCommand=none',
    '-o', 'ProxyJump=none',
    '-o', 'ControlMaster=no',
    '-o', 'ControlPath=none',
    '-o', 'ControlPersist=no',
    '-o', 'PermitLocalCommand=no',
    '-o', 'KnownHostsCommand=none',
    '-o', 'ClearAllForwardings=yes',
    '-o', 'ForwardAgent=no',
    '-o', 'ForwardX11=no',
    '-o', 'ExitOnForwardFailure=yes',
    '-o', 'RequestTTY=no',
    '-o', 'CanonicalizeHostname=no',
    '-o', 'AddressFamily=inet',
    '-o', 'PasswordAuthentication=no',
    '-o', 'KbdInteractiveAuthentication=no',
    '-o', 'PreferredAuthentications=publickey',
    '-o', 'PubkeyAuthentication=yes',
    '-o', 'AddKeysToAgent=no',
    '-o', 'IdentityAgent=none',
    '-o', 'NumberOfPasswordPrompts=0',
    '-o', 'EscapeChar=none',
    '-o', 'LogLevel=ERROR',
    $RemoteTarget, $RemoteCommand
)

function Stop-Launcher {
    param([Parameter(Mandatory = $true)][string] $Message)
    throw "ATTEMPT006_FAILURE_READONLY_LAUNCHER_V4_ERROR: $Message"
}

function Get-Sha256Hex {
    param([Parameter(Mandatory = $true)][AllowEmptyCollection()][byte[]] $Bytes)
    $sha = [Security.Cryptography.SHA256]::Create()
    try {
        return ([BitConverter]::ToString($sha.ComputeHash($Bytes))).Replace('-', '').ToLowerInvariant()
    }
    finally {
        $sha.Dispose()
    }
}

function Read-AuthenticatedFile {
    param(
        [Parameter(Mandatory = $true)][string] $LiteralPath,
        [Parameter(Mandatory = $true)][long] $ExpectedBytes,
        [Parameter(Mandatory = $true)][string] $ExpectedSha256,
        [bool] $RequireReadOnly = $false
    )
    if ([IO.Path]::GetFullPath($LiteralPath) -cne $LiteralPath) {
        Stop-Launcher "path spelling is not canonical: $LiteralPath"
    }
    if (-not [IO.File]::Exists($LiteralPath)) {
        Stop-Launcher "required file is absent: $LiteralPath"
    }
    $item = Get-Item -Force -LiteralPath $LiteralPath
    if ($item.FullName -cne $LiteralPath) {
        Stop-Launcher "resolved path differs: $LiteralPath"
    }
    if (($item.Attributes -band [IO.FileAttributes]::Directory) -ne 0 -or
        ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0) {
        Stop-Launcher "required path is not a regular non-reparse file: $LiteralPath"
    }
    if ($RequireReadOnly -and
        ($item.Attributes -band [IO.FileAttributes]::ReadOnly) -eq 0) {
        Stop-Launcher "required file is not ReadOnly: $LiteralPath"
    }
    $bytes = [IO.File]::ReadAllBytes($LiteralPath)
    if ($bytes.LongLength -ne $ExpectedBytes) {
        Stop-Launcher "byte length differs for $LiteralPath"
    }
    if ((Get-Sha256Hex $bytes) -cne $ExpectedSha256) {
        Stop-Launcher "SHA-256 differs for $LiteralPath"
    }
    return ,$bytes
}

function Quote-WindowsArgument {
    param([Parameter(Mandatory = $true)][string] $Argument)
    if ($Argument.Length -gt 0 -and $Argument -notmatch '[\s"]') {
        return $Argument
    }
    $builder = New-Object Text.StringBuilder
    [void] $builder.Append('"')
    $slashes = 0
    foreach ($character in $Argument.ToCharArray()) {
        if ($character -eq '\') {
            $slashes++
            continue
        }
        if ($character -eq '"') {
            [void] $builder.Append(('\' * (($slashes * 2) + 1)))
            [void] $builder.Append('"')
            $slashes = 0
            continue
        }
        if ($slashes -gt 0) {
            [void] $builder.Append(('\' * $slashes))
            $slashes = 0
        }
        [void] $builder.Append($character)
    }
    if ($slashes -gt 0) {
        [void] $builder.Append(('\' * ($slashes * 2)))
    }
    [void] $builder.Append('"')
    return $builder.ToString()
}

function Assert-KnownHostsArgumentCustody {
    if ($KnownHostsSshPath.Contains('\')) {
        Stop-Launcher 'known-hosts SSH path still contains a Windows path separator'
    }
    $expectedOption = 'UserKnownHostsFile="' + $KnownHostsSshPath + '"'
    if ($KnownHostsOption -cne $expectedOption) {
        Stop-Launcher 'known-hosts option lacks exact embedded double quotes'
    }
    $matchCount = 0
    foreach ($argument in $SshArguments) {
        if ($argument.StartsWith('UserKnownHostsFile=', [StringComparison]::Ordinal)) {
            $matchCount++
            if ($argument -cne $expectedOption) {
                Stop-Launcher 'SSH argv contains a noncanonical known-hosts option'
            }
        }
    }
    if ($matchCount -ne 1) {
        Stop-Launcher 'SSH argv must contain exactly one known-hosts option'
    }
    $expectedSerialized = '"UserKnownHostsFile=\"' + $KnownHostsSshPath + '\""'
    $observedSerialized = Quote-WindowsArgument $KnownHostsOption
    if ($observedSerialized -cne $expectedSerialized) {
        Stop-Launcher 'Windows command-line serializer did not preserve embedded known-hosts quotes'
    }
    return $observedSerialized
}

function Invoke-SoleSshProcess {
    param(
        [Parameter(Mandatory = $true)][string[]] $Arguments,
        [Parameter(Mandatory = $true)][AllowEmptyCollection()][byte[]] $InputBytes,
        [Parameter(Mandatory = $true)][bool] $WriteInput
    )
    $quoted = foreach ($argument in $Arguments) {
        Quote-WindowsArgument $argument
    }
    $info = New-Object Diagnostics.ProcessStartInfo
    $info.FileName = $SshPath
    $info.Arguments = [String]::Join(' ', [string[]] $quoted)
    $info.UseShellExecute = $false
    $info.RedirectStandardInput = $true
    $info.RedirectStandardOutput = $true
    $info.RedirectStandardError = $true
    $info.CreateNoWindow = $true
    $process = New-Object Diagnostics.Process
    $process.StartInfo = $info
    $stdout = New-Object IO.MemoryStream
    $stderr = New-Object IO.MemoryStream
    $writeError = ''
    $flushError = ''
    $closeError = ''
    $waitError = ''
    $drainError = ''
    [long] $confirmedWritten = 0
    $exitCode = [int]::MinValue
    try {
        # The only Process.Start call: -G in Audit, one connection in Launch.
        if (-not $process.Start()) {
            Stop-Launcher 'sole ssh.exe process did not start'
        }
        $stdoutTask = $process.StandardOutput.BaseStream.CopyToAsync($stdout)
        $stderrTask = $process.StandardError.BaseStream.CopyToAsync($stderr)
        try {
            if ($WriteInput) {
                [long] $offset = 0
                $chunkSize = 4096
                while ($offset -lt $InputBytes.LongLength) {
                    $remaining = $InputBytes.LongLength - $offset
                    $count = [int] [Math]::Min([long] $chunkSize, $remaining)
                    try {
                        $process.StandardInput.BaseStream.Write($InputBytes, [int] $offset, $count)
                        $offset += $count
                        $confirmedWritten = $offset
                    }
                    catch {
                        $writeError = $_.Exception.ToString()
                        break
                    }
                    try {
                        $process.StandardInput.BaseStream.Flush()
                    }
                    catch {
                        $flushError = $_.Exception.ToString()
                        break
                    }
                }
            }
        }
        finally {
            try {
                $process.StandardInput.Close()
            }
            catch {
                $closeError = $_.Exception.ToString()
            }
        }
        try {
            $process.WaitForExit()
            if ($process.HasExited) {
                $exitCode = $process.ExitCode
            }
        }
        catch {
            $waitError = $_.Exception.ToString()
        }
        try {
            [Threading.Tasks.Task]::WaitAll([Threading.Tasks.Task[]] @($stdoutTask, $stderrTask))
        }
        catch {
            $drainError = $_.Exception.ToString()
        }
        return [PSCustomObject] @{
            ExitCode = $exitCode
            InputBytesTotal = $InputBytes.LongLength
            InputBytesConfirmedWritten = $confirmedWritten
            InputWriteError = $writeError
            InputFlushError = $flushError
            InputCloseError = $closeError
            WaitError = $waitError
            DrainError = $drainError
            Stdout = $stdout.ToArray()
            Stderr = $stderr.ToArray()
        }
    }
    finally {
        $stdout.Dispose()
        $stderr.Dispose()
        $process.Dispose()
    }
}

function Write-CapturedEvidence {
    param(
        [Parameter(Mandatory = $true)][string] $Label,
        [Parameter(Mandatory = $true)][AllowEmptyCollection()][byte[]] $Bytes,
        [Parameter(Mandatory = $true)][bool] $EmitRaw
    )
    Write-Output "${Label}_BYTES=$($Bytes.LongLength)"
    Write-Output "${Label}_SHA256=$(Get-Sha256Hex $Bytes)"
    Write-Output "${Label}_BASE64_BEGIN"
    if ($Bytes.LongLength -gt 0) {
        Write-Output ([Convert]::ToBase64String($Bytes))
    }
    Write-Output "${Label}_BASE64_END"
    if ($EmitRaw) {
        Write-Output "${Label}_RAW_BEGIN"
        if ($Bytes.LongLength -gt 0) {
            $standardOutput = [Console]::OpenStandardOutput()
            $standardOutput.Write($Bytes, 0, $Bytes.Length)
            $standardOutput.Flush()
            if ($Bytes[$Bytes.Length - 1] -ne 10) {
                Write-Output ''
            }
        }
        Write-Output "${Label}_RAW_END"
    }
}

function Write-TransportEvidence {
    param(
        [Parameter(Mandatory = $true)][string] $Prefix,
        [Parameter(Mandatory = $true)] $Result
    )
    $inputErrorPresent = (
        -not [string]::IsNullOrEmpty([string] $Result.InputWriteError) -or
        -not [string]::IsNullOrEmpty([string] $Result.InputFlushError) -or
        -not [string]::IsNullOrEmpty([string] $Result.InputCloseError)
    )
    $writeStatus = 'complete'
    if ($inputErrorPresent) {
        $writeStatus = 'error'
    }
    elseif ($Result.InputBytesConfirmedWritten -ne $Result.InputBytesTotal) {
        $writeStatus = 'partial'
    }
    Write-Output "${Prefix}_STDIN_WRITE_STATUS=$writeStatus"
    Write-Output "${Prefix}_STDIN_INPUT_ERROR_PRESENT=$($inputErrorPresent.ToString().ToLowerInvariant())"
    Write-Output "${Prefix}_STDIN_BYTES_TOTAL=$($Result.InputBytesTotal)"
    Write-Output "${Prefix}_STDIN_BYTES_CONFIRMED_WRITTEN=$($Result.InputBytesConfirmedWritten)"
    foreach ($field in @(
        'InputWriteError',
        'InputFlushError',
        'InputCloseError',
        'WaitError',
        'DrainError'
    )) {
        $text = [string] $Result.$field
        $bytes = [Text.Encoding]::UTF8.GetBytes($text)
        Write-CapturedEvidence "${Prefix}_$($field.ToUpperInvariant())" $bytes $true
    }
}

function Test-TransportError {
    param([Parameter(Mandatory = $true)] $Result)
    return (
        -not [string]::IsNullOrEmpty([string] $Result.InputWriteError) -or
        -not [string]::IsNullOrEmpty([string] $Result.InputFlushError) -or
        -not [string]::IsNullOrEmpty([string] $Result.InputCloseError) -or
        -not [string]::IsNullOrEmpty([string] $Result.WaitError) -or
        -not [string]::IsNullOrEmpty([string] $Result.DrainError)
    )
}

$serializedKnownHostsOption = Assert-KnownHostsArgumentCustody
$auditBytes = Read-AuthenticatedFile $AuditPath $AuditBytesExpected $AuditSha256Expected
[void] (Read-AuthenticatedFile $IdentityPath $IdentityBytesExpected $IdentitySha256Expected)
[void] (Read-AuthenticatedFile $KnownHostsPath $KnownHostsBytesExpected $KnownHostsSha256Expected $true)
[void] (Read-AuthenticatedFile $SshPath $SshBytesExpected $SshSha256Expected)
$argvJson = ConvertTo-Json -Compress -InputObject ([object[]] (@($SshPath) + $SshArguments))
$expectedJsonKnownHostsFragment = '"UserKnownHostsFile=\"' + $KnownHostsSshPath + '\""'
if (-not $argvJson.Contains($expectedJsonKnownHostsFragment)) {
    Stop-Launcher 'emitted SSH argv JSON lacks escaped embedded known-hosts quotes'
}
Write-Output "AUDIT_PATH=$AuditPath"
Write-Output "AUDIT_BYTES=$($auditBytes.LongLength)"
Write-Output "AUDIT_SHA256=$(Get-Sha256Hex $auditBytes)"
Write-Output "IDENTITY_PATH=$IdentityPath"
Write-Output "IDENTITY_BYTES=$IdentityBytesExpected"
Write-Output "IDENTITY_SHA256=$IdentitySha256Expected"
Write-Output "KNOWN_HOSTS_PATH=$KnownHostsPath"
Write-Output "KNOWN_HOSTS_SSH_PATH=$KnownHostsSshPath"
Write-Output "KNOWN_HOSTS_BYTES=$KnownHostsBytesExpected"
Write-Output "KNOWN_HOSTS_SHA256=$KnownHostsSha256Expected"
Write-Output "SSH_PATH=$SshPath"
Write-Output "SSH_BYTES=$SshBytesExpected"
Write-Output "SSH_SHA256=$SshSha256Expected"
Write-Output "SSH_KNOWN_HOSTS_SERIALIZED_ARGUMENT=$serializedKnownHostsOption"
Write-Output "SSH_ARGV_JSON=$argvJson"

switch ($Mode) {
    'Audit' {
        $configArguments = [string[]] (@('-G') + $SshArguments)
        [byte[]] $dummyInput = @()
        $result = Invoke-SoleSshProcess $configArguments $dummyInput $false
        Write-Output 'SSH_CONNECTION_EXECUTED=false'
        Write-Output 'SSH_CONFIG_AUDIT_PROCESSES=1'
        Write-Output "SSH_CONFIG_AUDIT_EXIT_CODE=$($result.ExitCode)"
        Write-TransportEvidence 'SSH_CONFIG' $result
        Write-CapturedEvidence 'SSH_CONFIG_STDOUT' $result.Stdout $false
        Write-CapturedEvidence 'SSH_CONFIG_STDERR' $result.Stderr $false
        if (Test-TransportError $result) {
            Stop-Launcher 'ssh.exe -G transport bookkeeping reported an error after captured evidence was emitted'
        }
        if ($result.ExitCode -ne 0) {
            Stop-Launcher "ssh.exe -G rejected frozen argv with exit $($result.ExitCode)"
        }
        if ($result.Stdout.LongLength -eq 0) {
            Stop-Launcher 'ssh.exe -G output is empty'
        }
        $configText = [Text.Encoding]::UTF8.GetString($result.Stdout)
        $effectiveKnownHosts = @()
        foreach ($line in $configText.Split("`n")) {
            $canonicalLine = $line.TrimEnd("`r")
            if ($canonicalLine.StartsWith('userknownhostsfile ', [StringComparison]::Ordinal)) {
                $effectiveKnownHosts += $canonicalLine
            }
        }
        if ($effectiveKnownHosts.Count -ne 1) {
            Stop-Launcher 'ssh.exe -G did not emit exactly one effective userknownhostsfile line'
        }
        $expectedEffectiveKnownHosts = "userknownhostsfile $KnownHostsSshPath"
        if ($effectiveKnownHosts[0] -cne $expectedEffectiveKnownHosts) {
            Stop-Launcher "ssh.exe -G effective known-hosts path differs: $($effectiveKnownHosts[0])"
        }
        Write-Output "SSH_CONFIG_EFFECTIVE_KNOWN_HOSTS=$($effectiveKnownHosts[0])"
        Write-Output 'LOCAL_CONFIG_AUDIT_STATUS=passed'
    }
    'Launch' {
        $result = Invoke-SoleSshProcess $SshArguments $auditBytes $true
        Write-Output 'SSH_CONNECTION_EXECUTED=true'
        Write-Output 'SSH_INVOCATIONS=1'
        Write-Output "SSH_EXIT_CODE=$($result.ExitCode)"
        Write-TransportEvidence 'SSH' $result
        Write-CapturedEvidence 'SSH_STDOUT' $result.Stdout $true
        Write-CapturedEvidence 'SSH_STDERR' $result.Stderr $true
        if ($result.InputBytesConfirmedWritten -ne $result.InputBytesTotal) {
            Stop-Launcher 'sole read-only SSH confirmed stdin byte count differs; both streams emitted; no retry or cleanup'
        }
        if (Test-TransportError $result) {
            Stop-Launcher 'sole read-only SSH input/wait/drain error captured; both streams emitted; no retry or cleanup'
        }
        if ($result.ExitCode -eq [int]::MinValue) {
            Stop-Launcher 'sole read-only SSH exit code is unavailable; both streams emitted; no retry or cleanup'
        }
        if ($result.ExitCode -ne 0) {
            Stop-Launcher "sole read-only SSH exited $($result.ExitCode); captured streams emitted; no retry or cleanup"
        }
        Write-Output 'ONE_SHOT_READONLY_AUDIT_STATUS=passed'
    }
}
