#Requires -Version 5.1

[CmdletBinding()]
param()

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$ControllerName = 'q4-attempt007-retrieve-q4-v6-readonly-v2.ps1'
$ControllerPathExpected = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot $ControllerName))
$ControllerBytesExpected = 19409L
$ControllerSha256Expected = '44c3eef7c10ee8129796f0b88418509f3e2d4c291e5e9516753207222d5d514f'
$ExpectedEarlyStdout = [Text.Encoding]::ASCII.GetBytes("EARLY-OUT`n")
$ExpectedEarlyStderr = [Text.Encoding]::ASCII.GetBytes("EARLY-ERR`n")

function Stop-Harness {
    param([Parameter(Mandatory = $true)][string] $Message)
    throw "Q4_RETRIEVER_V2_HARNESS_ERROR: $Message"
}

function Get-HarnessSha256 {
    param([Parameter(Mandatory = $true)][byte[]] $Bytes)
    $sha256 = [Security.Cryptography.SHA256]::Create()
    try {
        return ([BitConverter]::ToString($sha256.ComputeHash($Bytes))).Replace('-', '').ToLowerInvariant()
    }
    finally {
        $sha256.Dispose()
    }
}

function Assert-HarnessBytesEqual {
    param(
        [Parameter(Mandatory = $true)][byte[]] $Expected,
        [Parameter(Mandatory = $true)][byte[]] $Observed,
        [Parameter(Mandatory = $true)][string] $Label
    )
    if ($Expected.LongLength -ne $Observed.LongLength) {
        Stop-Harness "$Label length differs: expected $($Expected.LongLength), observed $($Observed.LongLength)"
    }
    for ($index = 0; $index -lt $Expected.Length; $index++) {
        if ($Expected[$index] -ne $Observed[$index]) {
            Stop-Harness "$Label differs at byte offset $index"
        }
    }
}

if (-not [IO.File]::Exists($ControllerPathExpected)) {
    Stop-Harness 'v2 controller is absent'
}
$controllerAttributes = [IO.File]::GetAttributes($ControllerPathExpected)
if (($controllerAttributes -band [IO.FileAttributes]::ReparsePoint) -ne 0) {
    Stop-Harness 'v2 controller is a reparse point'
}
if (($controllerAttributes -band [IO.FileAttributes]::ReadOnly) -eq 0) {
    Stop-Harness 'v2 controller is not read-only'
}
$controllerBytes = [IO.File]::ReadAllBytes($ControllerPathExpected)
if ($controllerBytes.LongLength -ne $ControllerBytesExpected) {
    Stop-Harness 'v2 controller byte length differs'
}
if ((Get-HarnessSha256 $controllerBytes) -cne $ControllerSha256Expected) {
    Stop-Harness 'v2 controller SHA-256 differs'
}

$tokens = $null
$errors = $null
$controllerAst = [Management.Automation.Language.Parser]::ParseFile(
    $ControllerPathExpected,
    [ref] $tokens,
    [ref] $errors
)
if ($errors.Count -ne 0) {
    Stop-Harness "v2 controller has parse errors: $($errors[0])"
}
$finallyCommands = @(
    $controllerAst.FindAll(
        {
            param($node)
            $node -is [Management.Automation.Language.CommandAst] -and
                $node.GetCommandName() -ceq 'finally'
        },
        $true
    )
)
if ($finallyCommands.Count -ne 0) {
    Stop-Harness 'v2 controller has a CommandAst named finally'
}
$controllerText = [Text.Encoding]::UTF8.GetString($controllerBytes)
if (([regex]::Matches($controllerText, '\$process\.Start\(\)')).Count -ne 1) {
    Stop-Harness 'v2 controller process Start cardinality differs from one'
}
if (([regex]::Matches($controllerText, '\$process\.WaitForExit\(\)')).Count -ne 1) {
    Stop-Harness 'v2 controller WaitForExit cardinality differs from one'
}
if (([regex]::Matches($controllerText, '\[IO\.FileMode\]::CreateNew')).Count -ne 1) {
    Stop-Harness 'v2 controller CreateNew cardinality differs from one'
}

# DefinitionsOnly returns before input authentication, dispatch, or any process
# start. Dot-sourcing keeps the exact production capture function in scope.
. $ControllerPathExpected -Mode HarnessDefinitions
if ($ControllerPath -cne $ControllerPathExpected) {
    Stop-Harness 'definitions-only controller path differs'
}
if (Test-AnyPathEntry $OutputPath) {
    Stop-Harness 'fresh v2 retrieval output path is not absent before harness'
}

$pythonCommand = Get-Command python.exe -ErrorAction Stop
$SshPath = [IO.Path]::GetFullPath($pythonCommand.Source)
$IdentityPath = $ControllerPathExpected
$KnownHostsPath = $ControllerPathExpected
$KnownHostsBytesExpected = $ControllerBytesExpected
$KnownHostsSha256Expected = $ControllerSha256Expected
$script:HarnessExpectedPayload = $null
$script:PublishedStdout = $null
$script:PublishedStderr = $null
$script:PublishCalls = 0

function Assert-Q4Payload {
    param([Parameter(Mandatory = $true)][byte[]] $Bytes)
    if ($null -eq $script:HarnessExpectedPayload) {
        Stop-Harness 'mock payload expectation is unset'
    }
    Assert-HarnessBytesEqual $script:HarnessExpectedPayload $Bytes 'mock returned payload'
}

function Publish-CapturedRawStreams {
    param(
        [Parameter(Mandatory = $true)][byte[]] $StdoutBytes,
        [Parameter(Mandatory = $true)][byte[]] $StderrBytes
    )
    $script:PublishCalls++
    $script:PublishedStdout = [byte[]] $StdoutBytes.Clone()
    $script:PublishedStderr = [byte[]] $StderrBytes.Clone()
}

# Success subtest: exercise the exact production capture path with input larger
# than two 64-KiB chunks and require a byte-exact raw echo with no publication.
$echoInput = New-Object byte[] ((3 * 64 * 1024) + 257)
for ($index = 0; $index -lt $echoInput.Length; $index++) {
    $echoInput[$index] = [byte] (($index * 31 + 17) % 256)
}
$script:HarnessExpectedPayload = $echoInput
$SshArguments = @(
    '-I',
    '-B',
    '-c',
    'import sys; data = sys.stdin.buffer.read(); sys.stdout.buffer.write(data); sys.stdout.buffer.flush()'
)
$echoObserved = Invoke-SingleReadOnlySsh $echoInput
Assert-HarnessBytesEqual $echoInput $echoObserved 'successful echo'
if ($script:PublishCalls -ne 0) {
    Stop-Harness 'successful echo unexpectedly published failure streams'
}
Write-Output 'LOCAL_ECHO_SUBTEST_PASS'

# Failure subtest: a child that never reads stdin emits both streams and exits
# 23. Eight MiB guarantees the chunked writer encounters a closed/broken pipe.
# The production function must still close stdin, wait, drain both raw streams,
# capture exit 23, publish exact bytes, and only then reject the attempt.
$earlyInput = New-Object byte[] (8 * 1024 * 1024)
$script:HarnessExpectedPayload = $earlyInput
$script:PublishedStdout = $null
$script:PublishedStderr = $null
$script:PublishCalls = 0
$SshArguments = @(
    '-I',
    '-B',
    '-c',
    'import os; os.write(1, b"EARLY-OUT\n"); os.write(2, b"EARLY-ERR\n"); os._exit(23)'
)
$rejected = $false
$failureMessage = ''
try {
    [void] (Invoke-SingleReadOnlySsh $earlyInput)
}
catch {
    $rejected = $true
    $failureMessage = $_.Exception.Message
}
if (-not $rejected) {
    Stop-Harness 'early-exit child was not rejected'
}
foreach ($requiredMessage in @('stdin write:', 'exit code: 23', 'nonempty stderr: 10 bytes')) {
    if (-not $failureMessage.Contains($requiredMessage)) {
        Stop-Harness "early-exit failure omitted: $requiredMessage"
    }
}
if ($script:PublishCalls -ne 1) {
    Stop-Harness 'early-exit capture publication count differs from one'
}
Assert-HarnessBytesEqual $ExpectedEarlyStdout $script:PublishedStdout 'early-exit stdout capture'
Assert-HarnessBytesEqual $ExpectedEarlyStderr $script:PublishedStderr 'early-exit stderr capture'
Write-Output 'LOCAL_BROKEN_PIPE_SUBTEST_PASS'

if (Test-AnyPathEntry $OutputPath) {
    Stop-Harness 'v2 retrieval output appeared during local harness'
}
Write-Output 'Q4_RETRIEVER_V2_LOCAL_HARNESS_PASS'
