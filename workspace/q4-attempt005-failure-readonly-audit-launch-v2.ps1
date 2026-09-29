#Requires -Version 5.1

[CmdletBinding()]
param(
    [ValidateSet('Audit', 'Launch')]
    [string] $Mode = 'Audit'
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

# Local one-shot launcher v2 for the frozen attempt-005 read-only evidence
# audit. Default Audit mode runs only ssh.exe -G, which parses and prints the
# effective configuration without connecting. Only explicit Launch mode can
# start the single frozen SSH connection. No temporary file, retry, fallback,
# cleanup, remote write, or second process start exists in this driver.

$AuditName = 'q4-attempt005-failure-readonly-audit-v1.sh'
$AuditPath = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot $AuditName))
$AuditBytesExpected = 32037L
$AuditSha256Expected = 'b84a085b6594e3decb765162daa6bb0e2019d4be9c0c2fa4709408690407302e'

$SshPath = 'C:\Windows\System32\OpenSSH\ssh.exe'
$SshBytesExpected = 1255424L
$SshSha256Expected = '6250fd52163fe99a0dc49403ed1b4bbef9b764bdb7bada017a93d057d9376a42'
$IdentityPath = 'C:\Users\eyupa\Desktop\crbrs.pem'
$IdentityBytesExpected = 1674L
$IdentitySha256Expected = '721239576fc543a7053ac5e227571a7a428ab59011b7658a4e8cec817456b3c3'
$KnownHostsPath = 'C:\Users\eyupa\.ssh\known_hosts'
$KnownHostsBytesExpected = 2901L
$KnownHostsSha256Expected = '5cc6e3b55b967ba7fe46ec2b12a399be2cff024e899cb114bb7c809a919f473c'

$RemoteTarget = 'ubuntu@16.171.34.189'
$RemoteCommand = '/usr/bin/env -i HOME=/home/ubuntu USER=ubuntu LOGNAME=ubuntu PATH=/usr/bin:/bin /usr/bin/bash --noprofile --norc -s'
$SshArguments = @(
    '-T',
    '-F', 'NUL',
    '-i', $IdentityPath,
    '-o', 'IdentitiesOnly=yes',
    '-o', 'BatchMode=yes',
    '-o', 'ConnectionAttempts=1',
    '-o', "UserKnownHostsFile=$KnownHostsPath",
    '-o', 'StrictHostKeyChecking=yes',
    '-o', 'UpdateHostKeys=no',
    '-o', 'GlobalKnownHostsFile=NUL',
    '-o', 'VerifyHostKeyDNS=no',
    '-o', 'ProxyCommand=none',
    '-o', 'ProxyJump=none',
    '-o', 'ControlMaster=no',
    '-o', 'ControlPath=none',
    '-o', 'ControlPersist=no',
    '-o', 'PermitLocalCommand=no',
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
    $RemoteTarget,
    $RemoteCommand
)

function Stop-Launcher {
    param([Parameter(Mandatory = $true)][string] $Message)
    throw "ATTEMPT005_READONLY_LAUNCHER_V2_ERROR: $Message"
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

function Assert-CanonicalRegularNonReparseFile {
    param([Parameter(Mandatory = $true)][string] $LiteralPath)
    $expectedFullPath = [IO.Path]::GetFullPath($LiteralPath)
    if ($expectedFullPath -cne $LiteralPath) {
        Stop-Launcher "path is not the exact frozen canonical spelling: $LiteralPath"
    }
    if (-not [IO.File]::Exists($LiteralPath)) {
        Stop-Launcher "required file is absent: $LiteralPath"
    }
    $attributes = [IO.File]::GetAttributes($LiteralPath)
    if (($attributes -band [IO.FileAttributes]::Directory) -ne 0) {
        Stop-Launcher "required file is a directory: $LiteralPath"
    }
    if (($attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0) {
        Stop-Launcher "required file is a reparse point: $LiteralPath"
    }
    $item = Get-Item -Force -LiteralPath $LiteralPath
    if ($item.FullName -cne $LiteralPath) {
        Stop-Launcher "resolved path differs from frozen canonical path: $LiteralPath"
    }
}

function Read-AuthenticatedFile {
    param(
        [Parameter(Mandatory = $true)][string] $LiteralPath,
        [Parameter(Mandatory = $true)][long] $ExpectedBytes,
        [Parameter(Mandatory = $true)][string] $ExpectedSha256
    )
    Assert-CanonicalRegularNonReparseFile $LiteralPath
    $bytes = [IO.File]::ReadAllBytes($LiteralPath)
    if ($bytes.LongLength -ne $ExpectedBytes) {
        Stop-Launcher "wrong byte length for ${LiteralPath}: expected $ExpectedBytes, observed $($bytes.LongLength)"
    }
    $observedSha256 = Get-Sha256Hex $bytes
    if ($observedSha256 -cne $ExpectedSha256) {
        Stop-Launcher "wrong SHA-256 for ${LiteralPath}: expected $ExpectedSha256, observed $observedSha256"
    }
    return ,$bytes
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
    param([Parameter(Mandatory = $true)][byte[]] $AuditBytes)
    $argvJson = ConvertTo-Json -Compress -InputObject ([object[]](@($SshPath) + $SshArguments))
    Write-Output "AUDIT_PATH=$AuditPath"
    Write-Output "AUDIT_BYTES=$($AuditBytes.LongLength)"
    Write-Output "AUDIT_SHA256=$(Get-Sha256Hex $AuditBytes)"
    Write-Output "IDENTITY_PATH=$IdentityPath"
    Write-Output "IDENTITY_BYTES=$IdentityBytesExpected"
    Write-Output "IDENTITY_SHA256=$IdentitySha256Expected"
    Write-Output "KNOWN_HOSTS_PATH=$KnownHostsPath"
    Write-Output "KNOWN_HOSTS_BYTES=$KnownHostsBytesExpected"
    Write-Output "KNOWN_HOSTS_SHA256=$KnownHostsSha256Expected"
    Write-Output "SSH_PATH=$SshPath"
    Write-Output "SSH_BYTES=$SshBytesExpected"
    Write-Output "SSH_SHA256=$SshSha256Expected"
    Write-Output "SSH_ARGV_JSON=$argvJson"
    Write-Output 'SSH_STDIN=exact authenticated audit script bytes in Launch mode only'
}

function Write-CapturedStream {
    param(
        [Parameter(Mandatory = $true)][string] $Label,
        [Parameter(Mandatory = $true)][byte[]] $Bytes
    )
    Write-Output "${Label}_BYTES=$($Bytes.LongLength)"
    Write-Output "${Label}_SHA256=$(Get-Sha256Hex $Bytes)"
    Write-Output "${Label}_BASE64_BEGIN"
    Write-Output ([Convert]::ToBase64String($Bytes))
    Write-Output "${Label}_BASE64_END"
    Write-Output "${Label}_RAW_BEGIN"
    if ($Bytes.LongLength -gt 0) {
        $output = [Console]::OpenStandardOutput()
        $output.Write($Bytes, 0, $Bytes.Length)
        $output.Flush()
        if ($Bytes[$Bytes.Length - 1] -ne 10) {
            Write-Output ''
        }
    }
    Write-Output "${Label}_RAW_END"
}

function Invoke-SoleSshProcess {
    param(
        [Parameter(Mandatory = $true)][string[]] $Arguments,
        [Parameter(Mandatory = $true)][byte[]] $InputBytes,
        [Parameter(Mandatory = $true)][bool] $WriteInput
    )
    $quotedArguments = foreach ($argument in $Arguments) {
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
    $stdoutMemory = New-Object IO.MemoryStream
    $stderrMemory = New-Object IO.MemoryStream
    try {
        # Sole process start in this driver. Audit passes -G and cannot connect;
        # Launch omits -G and performs the sole authorized SSH connection.
        if (-not $process.Start()) {
            Stop-Launcher 'the sole ssh.exe process did not start'
        }
        $stdoutTask = $process.StandardOutput.BaseStream.CopyToAsync($stdoutMemory)
        $stderrTask = $process.StandardError.BaseStream.CopyToAsync($stderrMemory)
        try {
            if ($WriteInput) {
                $process.StandardInput.BaseStream.Write($InputBytes, 0, $InputBytes.Length)
                $process.StandardInput.BaseStream.Flush()
            }
        }
        finally {
            $process.StandardInput.Close()
        }
        $process.WaitForExit()
        [Threading.Tasks.Task]::WaitAll([Threading.Tasks.Task[]] @($stdoutTask, $stderrTask))
        return [PSCustomObject]@{
            ExitCode = $process.ExitCode
            Stdout = $stdoutMemory.ToArray()
            Stderr = $stderrMemory.ToArray()
        }
    }
    finally {
        $stdoutMemory.Dispose()
        $stderrMemory.Dispose()
        $process.Dispose()
    }
}

$auditBytes = Read-AuthenticatedFile $AuditPath $AuditBytesExpected $AuditSha256Expected
[void] (Read-AuthenticatedFile $IdentityPath $IdentityBytesExpected $IdentitySha256Expected)
[void] (Read-AuthenticatedFile $KnownHostsPath $KnownHostsBytesExpected $KnownHostsSha256Expected)
[void] (Read-AuthenticatedFile $SshPath $SshBytesExpected $SshSha256Expected)
Show-FrozenIdentityAndArgv $auditBytes

switch ($Mode) {
    'Audit' {
        $configAuditArguments = [string[]] (@('-G') + $SshArguments)
        $emptyInput = New-Object byte[] 0
        $result = Invoke-SoleSshProcess $configAuditArguments $emptyInput $false
        Write-Output 'SSH_CONNECTION_EXECUTED=false'
        Write-Output 'SSH_CONFIG_AUDIT_PROCESSES=1'
        Write-Output "SSH_CONFIG_AUDIT_EXIT_CODE=$($result.ExitCode)"
        Write-CapturedStream 'SSH_CONFIG_STDOUT' $result.Stdout
        Write-CapturedStream 'SSH_CONFIG_STDERR' $result.Stderr
        if ($result.ExitCode -ne 0) {
            Stop-Launcher "ssh.exe -G rejected the frozen argv with exit $($result.ExitCode)"
        }
        if ($result.Stdout.LongLength -eq 0) {
            Stop-Launcher 'ssh.exe -G returned empty effective configuration'
        }
        Write-Output 'LOCAL_CONFIG_AUDIT_STATUS=passed'
    }
    'Launch' {
        $result = Invoke-SoleSshProcess $SshArguments $auditBytes $true
        Write-Output 'SSH_CONNECTION_EXECUTED=true'
        Write-Output 'SSH_INVOCATIONS=1'
        Write-Output "SSH_EXIT_CODE=$($result.ExitCode)"
        Write-CapturedStream 'SSH_STDOUT' $result.Stdout
        Write-CapturedStream 'SSH_STDERR' $result.Stderr
        if ($result.ExitCode -ne 0) {
            Stop-Launcher "the sole SSH process exited $($result.ExitCode); state is preserved and no retry is attempted"
        }
        Write-Output 'ONE_SHOT_READONLY_AUDIT_STATUS=passed'
    }
}
