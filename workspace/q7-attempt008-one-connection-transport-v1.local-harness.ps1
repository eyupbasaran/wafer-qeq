#Requires -Version 5.1

[CmdletBinding()]
param()

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$ControllerName = 'q7-attempt008-materialize-launch-v1.ps1'
$ControllerPathExpected = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot $ControllerName))
$ControllerBytesExpected = 41266L
$ControllerSha256Expected = '5348b0b7f059064270948c9531db27d5751180662e14cc8cf9b9b574a33c474f'
$KnownHostsPathExpected = [IO.Path]::GetFullPath(
    (Join-Path $PSScriptRoot 'q7-attempt008-known-hosts-v1')
)
$SentinelOutputPath = [IO.Path]::GetFullPath(
    (Join-Path $PSScriptRoot 'q7-attempt008-harness-must-remain-absent.tmp')
)
$HarnessPathExpected = [IO.Path]::GetFullPath($PSCommandPath)
$FailedHarnessEvidencePaths = @(
    'C:\Users\eyupa\AppData\Local\Temp\q7-attempt008-harness-preserved-0bf8726c9bc64f9a966e25fb79569a1d.json',
    'C:\Users\eyupa\AppData\Local\Temp\q7-attempt008-harness-preserved-9efe76565c2249fd8027583a67027f77.json'
)
$FailedHarnessEvidenceBytesExpected = 1440L
$FailedHarnessEvidenceSha256Expected = '9bbd13ac835cc78c1a39de7c4718ce615d3c6897a79efdc5a7ba815bd9660f00'

function Stop-Harness {
    param([Parameter(Mandatory = $true)][string] $Message)
    throw "Q7_ATTEMPT008_TRANSPORT_HARNESS_ERROR: $Message"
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
    for ($index = 0L; $index -lt $Expected.LongLength; $index++) {
        if ($Expected[$index] -ne $Observed[$index]) {
            Stop-Harness "$Label differs at byte offset $index"
        }
    }
}

function Assert-Rejected {
    param(
        [Parameter(Mandatory = $true)][scriptblock] $Operation,
        [Parameter(Mandatory = $true)][string] $Label
    )
    $rejected = $false
    try {
        [void] (& $Operation)
    }
    catch {
        $rejected = $true
    }
    if (-not $rejected) {
        Stop-Harness "$Label was not rejected"
    }
}

function Assert-FailedHarnessEvidence {
    $observed = @(
        Get-ChildItem -Force -LiteralPath ([IO.Path]::GetTempPath()) |
            Where-Object { $_.Name -like 'q7-attempt008-harness-preserved-*.json' } |
            ForEach-Object { [IO.Path]::GetFullPath($_.FullName) } |
            Sort-Object
    )
    $expected = @($FailedHarnessEvidencePaths | Sort-Object)
    if ($observed.Count -ne $expected.Count) {
        Stop-Harness 'failed-harness temp evidence cardinality differs'
    }
    for ($index = 0; $index -lt $expected.Count; $index++) {
        if ($observed[$index] -cne $expected[$index]) {
            Stop-Harness 'failed-harness temp evidence path set differs'
        }
        $attributes = [IO.File]::GetAttributes($expected[$index])
        if (
            ($attributes -band [IO.FileAttributes]::Directory) -ne 0 -or
            ($attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0 -or
            ($attributes -band [IO.FileAttributes]::ReadOnly) -eq 0
        ) {
            Stop-Harness 'failed-harness temp evidence attributes differ'
        }
        [byte[]] $bytes = [IO.File]::ReadAllBytes($expected[$index])
        if (
            $bytes.LongLength -ne $FailedHarnessEvidenceBytesExpected -or
            (Get-HarnessSha256 $bytes) -cne $FailedHarnessEvidenceSha256Expected
        ) {
            Stop-Harness 'failed-harness temp evidence identity differs'
        }
    }
}

if (-not [IO.File]::Exists($ControllerPathExpected)) {
    Stop-Harness 'controller is absent'
}
$controllerAttributes = [IO.File]::GetAttributes($ControllerPathExpected)
if (($controllerAttributes -band [IO.FileAttributes]::ReparsePoint) -ne 0) {
    Stop-Harness 'controller is a reparse point'
}
if (($controllerAttributes -band [IO.FileAttributes]::ReadOnly) -eq 0) {
    Stop-Harness 'controller is not read-only'
}
$controllerBytes = [IO.File]::ReadAllBytes($ControllerPathExpected)
if ($controllerBytes.LongLength -ne $ControllerBytesExpected) {
    Stop-Harness 'controller byte length differs'
}
if ((Get-HarnessSha256 $controllerBytes) -cne $ControllerSha256Expected) {
    Stop-Harness 'controller SHA-256 differs'
}
[byte[]] $harnessBytesBefore = [IO.File]::ReadAllBytes($HarnessPathExpected)
$harnessSha256Before = Get-HarnessSha256 $harnessBytesBefore
[byte[]] $knownHostsBytesBefore = [IO.File]::ReadAllBytes($KnownHostsPathExpected)
$knownHostsSha256Before = Get-HarnessSha256 $knownHostsBytesBefore
$harnessAttributes = [IO.File]::GetAttributes($HarnessPathExpected)
$knownHostsAttributes = [IO.File]::GetAttributes($KnownHostsPathExpected)
if (
    ($harnessAttributes -band [IO.FileAttributes]::ReparsePoint) -ne 0 -or
    ($harnessAttributes -band [IO.FileAttributes]::ReadOnly) -eq 0
) {
    Stop-Harness 'harness self attributes differ'
}
if (
    ($knownHostsAttributes -band [IO.FileAttributes]::ReparsePoint) -ne 0 -or
    ($knownHostsAttributes -band [IO.FileAttributes]::ReadOnly) -eq 0
) {
    Stop-Harness 'known-hosts attributes differ'
}
if (
    $knownHostsBytesBefore.LongLength -ne 95L -or
    $knownHostsSha256Before -cne '54a143596ae5edb071e560ae007781fe9618273be6a7c893f8159adb5412cebd'
) {
    Stop-Harness 'known-hosts pretest identity differs'
}
Assert-FailedHarnessEvidence

$tokens = $null
$errors = $null
$controllerAst = [Management.Automation.Language.Parser]::ParseFile(
    $ControllerPathExpected,
    [ref] $tokens,
    [ref] $errors
)
if ($errors.Count -ne 0) {
    Stop-Harness "controller has parse errors: $($errors[0])"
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
    Stop-Harness 'controller has a CommandAst named finally'
}
$controllerText = [Text.Encoding]::UTF8.GetString($controllerBytes)
if (([regex]::Matches($controllerText, '\$process\.Start\(\)')).Count -ne 1) {
    Stop-Harness 'controller process Start cardinality differs from one'
}
if (([regex]::Matches($controllerText, '\$process\.WaitForExit\(\)')).Count -ne 1) {
    Stop-Harness 'controller WaitForExit cardinality differs from one'
}
if (([regex]::Matches($controllerText, '\.CopyToAsync\(')).Count -ne 2) {
    Stop-Harness 'controller raw CopyToAsync cardinality differs from two'
}
if (([regex]::Matches($controllerText, 'ReadToEndAsync')).Count -ne 0) {
    Stop-Harness 'controller contains decoded-text stream capture'
}
if (([regex]::Matches($controllerText, '\[IO\.FileMode\]::CreateNew')).Count -ne 2) {
    Stop-Harness 'controller CreateNew cardinality differs from two'
}
$publicationFunctions = @(
    $controllerAst.FindAll(
        {
            param($node)
            $node -is [Management.Automation.Language.FunctionDefinitionAst] -and
                $node.Name -ceq 'Write-CreateNewAuthenticatedQ7'
        },
        $true
    )
)
if ($publicationFunctions.Count -ne 1) {
    Stop-Harness 'controller publication function cardinality differs from one'
}
$publicationText = $publicationFunctions[0].Extent.Text
$createOffset = $publicationText.IndexOf('[IO.FileMode]::CreateNew', [StringComparison]::Ordinal)
$flushOffset = $publicationText.IndexOf('$stream.Flush($true)', [StringComparison]::Ordinal)
$firstAuthOffset = $publicationText.IndexOf(
    '$observed = Read-AuthenticatedFile $RetrievedOutputPath',
    [StringComparison]::Ordinal
)
$readOnlyOffset = $publicationText.IndexOf(
    '[IO.FileAttributes]::ReadOnly',
    [StringComparison]::Ordinal
)
$finalAuthOffset = $publicationText.IndexOf(
    '$finalObserved = Read-AuthenticatedFile $RetrievedOutputPath',
    [StringComparison]::Ordinal
)
if (
    $createOffset -lt 0 -or
    $flushOffset -le $createOffset -or
    $firstAuthOffset -le $flushOffset -or
    $readOnlyOffset -le $firstAuthOffset -or
    $finalAuthOffset -le $readOnlyOffset
) {
    Stop-Harness 'controller CreateNew/flush/authenticate/ReadOnly/final-auth order differs'
}
if (([regex]::Matches($publicationText, 'Assert-Q7Payload')).Count -lt 3) {
    Stop-Harness 'controller publication Q7 revalidation count differs'
}
foreach ($requiredPublicationSurface in @(
    'function Write-CreateNewAuthenticatedQ7',
    '[IO.FileMode]::CreateNew',
    '[IO.FileAttributes]::ReadOnly',
    'Assert-ReadOnlyFile $RetrievedOutputPath',
    '$finalObserved = Read-AuthenticatedFile $RetrievedOutputPath',
    'Assert-ByteArraysEqual $Bytes $finalObserved ''read-only retrieved Q7 staging file''',
    'Assert-Q7Payload $finalObserved'
)) {
    if (-not $controllerText.Contains($requiredPublicationSurface)) {
        Stop-Harness "controller lacks publication surface: $requiredPublicationSurface"
    }
}
foreach ($forbidden in @(
    'Remove-Item',
    '[IO.File]::Delete',
    '.Delete(',
    '.Kill(',
    'Start-Sleep',
    'Start-Process',
    'Invoke-Expression',
    'Invoke-WebRequest',
    'Invoke-RestMethod'
)) {
    if ($controllerText.Contains($forbidden)) {
        Stop-Harness "controller contains forbidden surface: $forbidden"
    }
}
$forbiddenCommandNames = @(
    'curl',
    'del',
    'erase',
    'rd',
    'retry',
    'rmdir',
    'scp',
    'sftp',
    'Start-Process',
    'wget'
)
$forbiddenCommands = @(
    $controllerAst.FindAll(
        {
            param($node)
            if ($node -isnot [Management.Automation.Language.CommandAst]) {
                return $false
            }
            $name = $node.GetCommandName()
            return $null -ne $name -and $forbiddenCommandNames -contains $name
        },
        $true
    )
)
if ($forbiddenCommands.Count -ne 0) {
    Stop-Harness "controller contains forbidden command: $($forbiddenCommands[0].GetCommandName())"
}

. $ControllerPathExpected -Mode HarnessDefinitions
$RealMaterializedOutputPath = $OutputPath
$RealRetrievedOutputPath = $RetrievedOutputPath
if (Test-AnyPathEntry $RealMaterializedOutputPath) {
    Stop-Harness 'real materialized output exists before no-network testing'
}
if (Test-AnyPathEntry $RealRetrievedOutputPath) {
    Stop-Harness 'real retrieved Q7 staging output exists before no-network testing'
}
if (Test-AnyPathEntry $SentinelOutputPath) {
    Stop-Harness 'harness sentinel output exists before testing'
}

$validJson = '{"authority":{"compile_authorized":false,"fabric_simulator_execution_authorized":false,"materialization_authorized":false,"outcome_access_authorized":false,"physical_wse3_execution_authorized":false,"retained_timing_authorized":false},"claim_boundary":"Compiler-free qualification of repaired run-002 governance only; no CSL compile, simulator/runtime execution, timing, chemistry outcome, performance result, or physical WSE-3 observation.","execution_environment":{},"inputs":{},"pre_activation_observations":{},"qualification":{"container_bind_contract":{"contained_home_mount":{"host_home_control":{"path":"/home/ubuntu/waferqeq-q7-unbound-control-4082134d8c6b-attempt-008.txt"}}},"host_machine_identity_evidence":{"path":"results/m4-run002-q7-preactivation-4082134d8c6b-attempt-008/records/host-machine-identity.json"},"qualification_namespace":{"attempt":8,"series":"q7"},"tests":{"count":583,"errors":0,"failures":0,"skipped":0}},"recorded_date_utc":"2026-08-19T00:00:00Z","schema":"waferqeq.m4-sparse-multicast-run002-preactivation-qualification","source":{"branch":"agent/m4-sparse-multicast-v2","failure_closure_commit":"c24ec9955f330a81c912a9005d00d938fe83898a","governance_commit":"4082134d8c6b6a0137ae0dfb898d2bf026eb7d5e","private":true,"remote":"https://github.com/eyupbasaran/wafer-qeq.git","source_repair_commit":"aac03152703fc91c3d9af7e5cb2ff291289f10a6"},"status":"compiler-free-run002-preactivation-passed","version":7}'
[byte[]] $validQ7 = $Utf8Strict.GetBytes($validJson + [string][char] 10)
[void] (Assert-Q7Payload $validQ7)

function New-RemoteTranscript {
    param([Parameter(Mandatory = $true)][byte[]] $Payload)
    $payloadSha256 = Get-HarnessSha256 $Payload
    $payloadBase64 = [Convert]::ToBase64String($Payload)
    $text = (
        "ATTEMPT008_SYNTHETIC_REMOTE_PREFIX`n" +
        "QUALIFICATION_COMPLETE root=$ExpectedRoot evidence=$ExpectedEvidence " +
        "q7_bytes=$($Payload.LongLength) q7_sha256=$payloadSha256`n" +
        "$FrameBegin`n" +
        "Q7_BYTES=$($Payload.LongLength)`n" +
        "Q7_SHA256=$payloadSha256`n" +
        "Q7_BASE64=$payloadBase64`n" +
        "$FrameEnd`n" +
        "$SuccessMarker`n"
    )
    return ,$Utf8Strict.GetBytes($text)
}

[byte[]] $validTranscript = New-RemoteTranscript $validQ7
[byte[]] $benignStderr = @(65, 108, 114, 101, 97, 100, 121, 32, 111, 110, 32, 98, 114, 97, 110, 99, 104, 10, 255)
$pythonCommand = Get-Command python.exe -ErrorAction Stop
$SshPath = [IO.Path]::GetFullPath($pythonCommand.Source)
$IdentityPath = $ControllerPathExpected
$KnownHostsPath = $KnownHostsPathExpected
$KnownHostsBytesExpected = 95L
$KnownHostsSha256Expected = '54a143596ae5edb071e560ae007781fe9618273be6a7c893f8159adb5412cebd'
$RetrievedOutputPath = $SentinelOutputPath
$script:PublishedStdout = $null
$script:PublishedStderr = $null
$script:PublishedInputTotal = -1L
$script:PublishedInputConfirmed = -1L
$script:PublishCalls = 0

function Publish-CapturedSshStreams {
    param(
        [Parameter(Mandatory = $true)][byte[]] $StdoutBytes,
        [Parameter(Mandatory = $true)][byte[]] $StderrBytes,
        [Parameter(Mandatory = $true)][long] $InputBytesTotal,
        [Parameter(Mandatory = $true)][long] $InputBytesConfirmed
    )
    $script:PublishCalls++
    $script:PublishedStdout = [byte[]] $StdoutBytes.Clone()
    $script:PublishedStderr = [byte[]] $StderrBytes.Clone()
    $script:PublishedInputTotal = $InputBytesTotal
    $script:PublishedInputConfirmed = $InputBytesConfirmed
}

$successInput = New-Object byte[] ((3 * 64 * 1024) + 257)
for ($index = 0; $index -lt $successInput.Length; $index++) {
    $successInput[$index] = [byte] (($index * 31 + 17) % 256)
}
$successCode = 'import base64,sys; data=sys.stdin.buffer.read(); expected=int(sys.argv[1]); sys.stdout.buffer.write(base64.b64decode(sys.argv[2])); sys.stderr.buffer.write(base64.b64decode(sys.argv[3])); sys.stdout.buffer.flush(); sys.stderr.buffer.flush(); sys.exit(0 if len(data)==expected else 22)'
$SshArguments = @(
    '-I',
    '-B',
    '-c',
    $successCode,
    [string] $successInput.LongLength,
    [Convert]::ToBase64String($validTranscript),
    [Convert]::ToBase64String($benignStderr)
)
$successCaptured = Invoke-SingleSsh $successInput
Assert-HarnessBytesEqual $validTranscript $successCaptured.StdoutBytes 'successful stdout capture'
Assert-HarnessBytesEqual $benignStderr $successCaptured.StderrBytes 'successful stderr capture'
Assert-HarnessBytesEqual $validQ7 $successCaptured.Q7Bytes 'successful Q7 decode'
if (
    $successCaptured.InputBytesTotal -ne $successInput.LongLength -or
    $successCaptured.InputBytesConfirmed -ne $successInput.LongLength -or
    $script:PublishedInputTotal -ne $successInput.LongLength -or
    $script:PublishedInputConfirmed -ne $successInput.LongLength
) {
    Stop-Harness 'successful stdin accounting differs'
}
if ($script:PublishCalls -ne 1) {
    Stop-Harness 'successful raw stream publication count differs'
}
Write-Output 'LOCAL_RAW_SUCCESS_WITH_STDERR_PASS'

[byte[]] $earlyStdout = [Text.Encoding]::ASCII.GetBytes("EARLY-OUT`n")
[byte[]] $earlyStderr = @(69, 65, 82, 76, 89, 45, 69, 82, 82, 10, 254)
$earlyInput = New-Object byte[] (8 * 1024 * 1024)
$script:PublishedStdout = $null
$script:PublishedStderr = $null
$script:PublishedInputTotal = -1L
$script:PublishedInputConfirmed = -1L
$script:PublishCalls = 0
$earlyCode = 'import base64,os,sys; os.write(1,base64.b64decode(sys.argv[1])); os.write(2,base64.b64decode(sys.argv[2])); os._exit(23)'
$SshArguments = @(
    '-I',
    '-B',
    '-c',
    $earlyCode,
    [Convert]::ToBase64String($earlyStdout),
    [Convert]::ToBase64String($earlyStderr)
)
$failureMessage = ''
try {
    [void] (Invoke-SingleSsh $earlyInput)
    Stop-Harness 'early-exit child was not rejected'
}
catch {
    $failureMessage = $_.Exception.Message
}
if (-not $failureMessage.Contains('exit code: 23')) {
    Stop-Harness 'early-exit failure omitted exit code 23'
}
if ($script:PublishCalls -ne 1) {
    Stop-Harness 'early-exit raw stream publication count differs'
}
Assert-HarnessBytesEqual $earlyStdout $script:PublishedStdout 'early-exit stdout capture'
Assert-HarnessBytesEqual $earlyStderr $script:PublishedStderr 'early-exit stderr capture'
if (
    $script:PublishedInputTotal -ne $earlyInput.LongLength -or
    $script:PublishedInputConfirmed -ge $earlyInput.LongLength
) {
    Stop-Harness 'early-exit stdin accounting did not preserve partial-write evidence'
}
Write-Output 'LOCAL_BROKEN_PIPE_CAPTURE_PASS'

$validText = $Utf8Strict.GetString($validTranscript)
Assert-Rejected {
    Assert-SuccessfulRemoteOutput $Utf8Strict.GetBytes($validText + "TRAILING`n")
} 'trailing stdout'
Assert-Rejected {
    $duplicate = $validText.Replace($FrameBegin, "$FrameBegin`n$FrameBegin")
    Assert-SuccessfulRemoteOutput $Utf8Strict.GetBytes($duplicate)
} 'duplicate frame'
Assert-Rejected {
    $missing = $validText.Replace("$FrameEnd`n", '')
    Assert-SuccessfulRemoteOutput $Utf8Strict.GetBytes($missing)
} 'missing frame end'
Assert-Rejected {
    $badBase64 = [regex]::Replace($validText, '(?m)^Q7_BASE64=.', 'Q7_BASE64=*')
    Assert-SuccessfulRemoteOutput $Utf8Strict.GetBytes($badBase64)
} 'malformed base64'
Assert-Rejected {
    $noncanonicalBase64 = [regex]::Replace(
        $validText,
        '(?m)^Q7_BASE64=(.)',
        'Q7_BASE64=$1    '
    )
    Assert-SuccessfulRemoteOutput $Utf8Strict.GetBytes($noncanonicalBase64)
} 'noncanonical decodable base64'
Assert-Rejected {
    $badBytes = $validText.Replace("Q7_BYTES=$($validQ7.LongLength)", "Q7_BYTES=$($validQ7.LongLength + 1)")
    Assert-SuccessfulRemoteOutput $Utf8Strict.GetBytes($badBytes)
} 'wrong declared bytes'
Assert-Rejected {
    $sha = Get-HarnessSha256 $validQ7
    $badSha = $validText.Replace("Q7_SHA256=$sha", ('Q7_SHA256=' + ('0' * 64)))
    Assert-SuccessfulRemoteOutput $Utf8Strict.GetBytes($badSha)
} 'wrong declared SHA-256'
Assert-Rejected {
    $badQualifierBytes = $validText.Replace(
        "q7_bytes=$($validQ7.LongLength)",
        "q7_bytes=$($validQ7.LongLength + 1)"
    )
    Assert-SuccessfulRemoteOutput $Utf8Strict.GetBytes($badQualifierBytes)
} 'qualifier byte identity mismatch'
Assert-Rejected {
    $sha = Get-HarnessSha256 $validQ7
    $badQualifierSha = $validText.Replace(
        "q7_sha256=$sha",
        ('q7_sha256=' + ('0' * 64))
    )
    Assert-SuccessfulRemoteOutput $Utf8Strict.GetBytes($badQualifierSha)
} 'qualifier SHA-256 identity mismatch'
[byte[]] $noncanonicalQ7 = $Utf8Strict.GetBytes(
    $validJson.Replace('{"authority"', '{ "authority"') + [string][char] 10
)
[byte[]] $noncanonicalTranscript = New-RemoteTranscript $noncanonicalQ7
Assert-Rejected {
    Assert-SuccessfulRemoteOutput $noncanonicalTranscript
} 'noncanonical JSON'
[byte[]] $wrongGovernanceQ7 = $Utf8Strict.GetBytes(
    $validJson.Replace($ExpectedGovernance, ('0' * 40)) + [string][char] 10
)
[byte[]] $wrongGovernanceTranscript = New-RemoteTranscript $wrongGovernanceQ7
Assert-Rejected {
    Assert-SuccessfulRemoteOutput $wrongGovernanceTranscript
} 'wrong G12 governance'
[byte[]] $wrongNamespaceQ7 = $Utf8Strict.GetBytes(
    $validJson.Replace('"attempt":8', '"attempt":9') + [string][char] 10
)
[byte[]] $wrongNamespaceTranscript = New-RemoteTranscript $wrongNamespaceQ7
Assert-Rejected {
    Assert-SuccessfulRemoteOutput $wrongNamespaceTranscript
} 'wrong Q7 namespace'
[byte[]] $numericPrivateQ7 = $Utf8Strict.GetBytes(
    $validJson.Replace('"private":true', '"private":0') + [string][char] 10
)
[byte[]] $numericPrivateTranscript = New-RemoteTranscript $numericPrivateQ7
Assert-Rejected {
    Assert-SuccessfulRemoteOutput $numericPrivateTranscript
} 'numeric private authority'
[byte[]] $wrongVersionQ7 = $Utf8Strict.GetBytes(
    $validJson.Replace('"version":7}', '"version":8}') + [string][char] 10
)
Assert-Rejected {
    Assert-SuccessfulRemoteOutput (New-RemoteTranscript $wrongVersionQ7)
} 'wrong Q7 version'
[byte[]] $booleanVersionQ7 = $Utf8Strict.GetBytes(
    $validJson.Replace('"version":7}', '"version":true}') + [string][char] 10
)
Assert-Rejected {
    Assert-SuccessfulRemoteOutput (New-RemoteTranscript $booleanVersionQ7)
} 'boolean Q7 version'
[byte[]] $booleanAttemptQ7 = $Utf8Strict.GetBytes(
    $validJson.Replace('"attempt":8', '"attempt":true') + [string][char] 10
)
Assert-Rejected {
    Assert-SuccessfulRemoteOutput (New-RemoteTranscript $booleanAttemptQ7)
} 'boolean Q7 namespace attempt'
[byte[]] $numericAuthorityQ7 = $Utf8Strict.GetBytes(
    $validJson.Replace('"compile_authorized":false', '"compile_authorized":0') +
        [string][char] 10
)
Assert-Rejected {
    Assert-SuccessfulRemoteOutput (New-RemoteTranscript $numericAuthorityQ7)
} 'numeric false authority'
[byte[]] $extraTopKeyQ7 = $Utf8Strict.GetBytes(
    $validJson.Replace('"version":7}', '"version":7,"zzz_extra":0}') +
        [string][char] 10
)
Assert-Rejected {
    Assert-SuccessfulRemoteOutput (New-RemoteTranscript $extraTopKeyQ7)
} 'extra top-level key'
[byte[]] $duplicateTopKeyQ7 = $Utf8Strict.GetBytes(
    $validJson.Replace('"version":7}', '"version":7,"version":7}') +
        [string][char] 10
)
Assert-Rejected {
    Assert-SuccessfulRemoteOutput (New-RemoteTranscript $duplicateTopKeyQ7)
} 'duplicate top-level key'

if (Test-AnyPathEntry $SentinelOutputPath) {
    Stop-Harness 'harness sentinel output appeared during no-network tests'
}
if (Test-AnyPathEntry $RealMaterializedOutputPath) {
    Stop-Harness 'real materialized output appeared during no-network tests'
}
if (Test-AnyPathEntry $RealRetrievedOutputPath) {
    Stop-Harness 'real retrieved Q7 staging output appeared during no-network tests'
}
[byte[]] $controllerBytesAfter = [IO.File]::ReadAllBytes($ControllerPathExpected)
Assert-HarnessBytesEqual $controllerBytes $controllerBytesAfter 'controller no-drift'
[byte[]] $knownHostsBytesAfter = [IO.File]::ReadAllBytes($KnownHostsPathExpected)
Assert-HarnessBytesEqual $knownHostsBytesBefore $knownHostsBytesAfter 'known-hosts no-drift'
[byte[]] $harnessBytesAfter = [IO.File]::ReadAllBytes($HarnessPathExpected)
Assert-HarnessBytesEqual $harnessBytesBefore $harnessBytesAfter 'harness self no-drift'
if ((Get-HarnessSha256 $harnessBytesAfter) -cne $harnessSha256Before) {
    Stop-Harness 'harness self SHA-256 drifted'
}
Assert-FailedHarnessEvidence
Write-Output 'Q7_ATTEMPT008_TRANSPORT_LOCAL_HARNESS_PASS'
