#Requires -Version 5.1

[CmdletBinding()]
param()

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$ControllerName = 'q7-attempt009-materialize-launch-v1.ps1'
$ControllerPathExpected = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot $ControllerName))
$ControllerBytesExpected = 77088L
$ControllerSha256Expected = '53795dbbdd1e124e4ee5239928ebeeaf5e7386d0e56b40950c3bdcebbd009f28'
$KnownHostsPathExpected = [IO.Path]::GetFullPath(
    (Join-Path $PSScriptRoot 'q7-attempt009-known-hosts-v1')
)
$SentinelOutputPath = [IO.Path]::GetFullPath(
    (Join-Path $PSScriptRoot 'q7-attempt009-harness-must-remain-absent.tmp')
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
    throw "Q7_ATTEMPT009_TRANSPORT_HARNESS_ERROR: $Message"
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
foreach ($requiredDiagnosticSurface in @(
    'Assert-ReadOnlyFile $TemplatePath',
    'Assert-ReadOnlyFile $PackageTarPath',
    'function Assert-PrewriteDiagnosticPayload',
    'function Assert-BracketCompletionPayload',
    'function ConvertFrom-CanonicalFramePayload',
    '$DiagnosticFrameBegin',
    '$CompletionFrameBegin',
    'ATTEMPT009_PRELAUNCH_OK',
    'postqualification_bracket_pending',
    'bounded_state_basis_sha256'
)) {
    if (-not $controllerText.Contains($requiredDiagnosticSurface)) {
        Stop-Harness "controller lacks diagnostic surface: $requiredDiagnosticSurface"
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
[byte[]] $templateBytesBefore = [IO.File]::ReadAllBytes($TemplatePath)
[byte[]] $packageTarBytesBefore = [IO.File]::ReadAllBytes($PackageTarPath)
$templateAttributes = [IO.File]::GetAttributes($TemplatePath)
$packageTarAttributes = [IO.File]::GetAttributes($PackageTarPath)
if (
    ($templateAttributes -band [IO.FileAttributes]::ReadOnly) -eq 0 -or
    ($templateAttributes -band [IO.FileAttributes]::ReparsePoint) -ne 0 -or
    ($packageTarAttributes -band [IO.FileAttributes]::ReadOnly) -eq 0 -or
    ($packageTarAttributes -band [IO.FileAttributes]::ReparsePoint) -ne 0
) {
    Stop-Harness 'template or package tar custody attributes differ'
}
if (
    $templateBytesBefore.LongLength -ne $TemplateBytesExpected -or
    (Get-HarnessSha256 $templateBytesBefore) -cne $TemplateSha256Expected -or
    $packageTarBytesBefore.LongLength -ne $PackageTarBytesExpected -or
    (Get-HarnessSha256 $packageTarBytesBefore) -cne $PackageTarSha256Expected
) {
    Stop-Harness 'template or package tar byte identity differs'
}
$templateText = $Utf8Strict.GetString($templateBytesBefore)
if (([regex]::Matches($templateText, [regex]::Escape($PackageMarker))).Count -ne 1) {
    Stop-Harness 'template package payload marker cardinality differs from one'
}
if (([regex]::Matches($templateText, [regex]::Escape($PackageDelimiter))).Count -ne 2) {
    Stop-Harness 'template package heredoc delimiter cardinality differs from two'
}
foreach ($forbiddenBundlePayloadSurface in @(
    '__Q7_G12_BUNDLE_BASE64_PAYLOAD__',
    '__Q7_G12_BUNDLE_BASE64__',
    'base64 --decode >"${BUNDLE}"'
)) {
    if ($templateText.Contains($forbiddenBundlePayloadSurface)) {
        Stop-Harness "template contains forbidden bundle resend surface: $forbiddenBundlePayloadSurface"
    }
}
if ([regex]::IsMatch($templateText, '(?im)^.*(?:bundle.*base64|base64.*bundle).*$')) {
    Stop-Harness 'template contains a generically named bundle/base64 resend surface'
}
[byte[]] $inMemoryMaterialized = Get-MaterializedBytes
if (
    $inMemoryMaterialized.LongLength -ne 904458L -or
    (Get-HarnessSha256 $inMemoryMaterialized) -cne 'a7778fd0a104cdb918a6f48703f788982bc06eacec116bb7981496cffcbdedf6'
) {
    Stop-Harness 'in-memory package-only materialized identity differs'
}

$validJson = '{"authority":{"compile_authorized":false,"fabric_simulator_execution_authorized":false,"materialization_authorized":false,"outcome_access_authorized":false,"physical_wse3_execution_authorized":false,"retained_timing_authorized":false},"claim_boundary":"Compiler-free qualification of repaired run-002 governance only; no CSL compile, simulator/runtime execution, timing, chemistry outcome, performance result, or physical WSE-3 observation.","execution_environment":{},"inputs":{},"pre_activation_observations":{},"qualification":{"container_bind_contract":{"contained_home_mount":{"host_home_control":{"path":"/home/ubuntu/waferqeq-q7-unbound-control-4082134d8c6b-attempt-009.txt"}}},"host_machine_identity_evidence":{"path":"results/m4-run002-q7-preactivation-4082134d8c6b-attempt-009/records/host-machine-identity.json"},"qualification_namespace":{"attempt":9,"series":"q7"},"tests":{"count":583,"errors":0,"failures":0,"skipped":0}},"recorded_date_utc":"2026-08-19T00:00:00Z","schema":"waferqeq.m4-sparse-multicast-run002-preactivation-qualification","source":{"branch":"agent/m4-sparse-multicast-v2","failure_closure_commit":"c24ec9955f330a81c912a9005d00d938fe83898a","governance_commit":"4082134d8c6b6a0137ae0dfb898d2bf026eb7d5e","private":true,"remote":"https://github.com/eyupbasaran/wafer-qeq.git","source_repair_commit":"aac03152703fc91c3d9af7e5cb2ff291289f10a6"},"status":"compiler-free-run002-preactivation-passed","version":7}'
[byte[]] $validQ7 = $Utf8Strict.GetBytes($validJson + [string][char] 10)
[void] (Assert-Q7Payload $validQ7)

function New-RegularManifestEntry {
    param(
        [Parameter(Mandatory = $true)][string] $RelativePath,
        [Parameter(Mandatory = $true)][string] $Mode,
        [Parameter(Mandatory = $true)][long] $Size,
        [Parameter(Mandatory = $true)][string] $Sha256,
        [Parameter(Mandatory = $true)][int] $Ordinal
    )
    return [ordered]@{
        ctime_ns = [string] (1787160000000000000L + $Ordinal)
        device_inode = "2049:$([long] 900000 + $Ordinal)"
        gid = 1000
        mode = $Mode
        mtime_ns = [string] (1787160000000000000L + $Ordinal)
        nlink = 1
        relative_path = $RelativePath
        sha256 = $Sha256
        size = $Size
        type = 'regular'
        uid = 1000
    }
}

function New-DirectoryManifestEntry {
    param(
        [Parameter(Mandatory = $true)][string] $RelativePath,
        [Parameter(Mandatory = $true)][string] $Mode,
        [Parameter(Mandatory = $true)][int] $Ordinal
    )
    return [ordered]@{
        ctime_ns = [string] (1787160000000000000L + $Ordinal)
        device_inode = "2049:$([long] 900000 + $Ordinal)"
        gid = 1000
        mode = $Mode
        mtime_ns = [string] (1787160000000000000L + $Ordinal)
        nlink = 2
        relative_path = $RelativePath
        size = 4096
        type = 'directory'
        uid = 1000
    }
}

function New-ValidDiagnosticFixture {
    $postBuilderRecord = [ordered]@{
        observation = [ordered]@{
            observation_scope = (
                'Read-only point-in-time filesystem observation on the authorized host; ' +
                'not a global or future-state proof.'
            )
            observed_date_utc = '2026-08-19T18:00:00Z'
            run001_claim = [ordered]@{
                members = @(
                    [ordered]@{
                        bytes = 2653
                        mode = '0400'
                        name = 'activation-gate-initial.json'
                        sha256 = '3e658c34489750a19863b3ab23cb954361eaad04b230f99f24e8e2f20a727992'
                        symlink = $false
                        type = 'regular'
                    },
                    [ordered]@{
                        bytes = 196
                        mode = '0400'
                        name = 'claim.txt'
                        sha256 = '6e05d336f8408dded17182d38b6287953a559347db5893e0accdbc4cd3e45346'
                        symlink = $false
                        type = 'regular'
                    }
                )
                mode = '0500'
                path = '/home/ubuntu/.waferqeq-m4-v2-run-001.claim'
                present = $true
                symlink = $false
            }
            run002_claim = [ordered]@{
                exists = $false
                path = '/home/ubuntu/.waferqeq-m4-v2-run-002.claim'
                symlink = $false
            }
            run002_results_root = [ordered]@{
                exists = $false
                path = 'results/m4-v2-run-002'
                symlink = $false
            }
        }
        scope = 'post-Q4-builder retained host closure; outside the Q4 record'
    }
    [byte[]] $postBuilderBytes = Get-CanonicalJsonBytes -Value $postBuilderRecord -AppendLf $true
    $emptySha256 = 'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855'
    $exitSha256 = '9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa'
    $scratchManifest = @(
        (New-DirectoryManifestEntry 'logs' '0700' 1),
        (New-RegularManifestEntry 'logs/bundle-verify.exit-status' '0600' 2 $exitSha256 2),
        (New-RegularManifestEntry 'logs/bundle-verify.stderr' '0600' 0 $emptySha256 3),
        (New-RegularManifestEntry 'logs/bundle-verify.stdout' '0600' 0 $emptySha256 4),
        (New-RegularManifestEntry 'logs/clone.exit-status' '0600' 2 $exitSha256 5),
        (New-RegularManifestEntry 'logs/clone.stderr' '0600' 0 $emptySha256 6),
        (New-RegularManifestEntry 'logs/clone.stdout' '0600' 0 $emptySha256 7),
        (New-RegularManifestEntry `
            'post-builder-one-shot-state.json' `
            '0600' `
            $postBuilderBytes.LongLength `
            (Get-HarnessSha256 $postBuilderBytes) `
            8)
    )
    $packageSpecs = @(
        @('m4-run002-q7-build-4082134d8c6b-v1.py', 113869L, 'b4efa4d299e6df96566b6924bcf2a8e1b13c977ecc4fc71aeb5600681bdfe6de'),
        @('m4-run002-q7-qualify-4082134d8c6b-attempt-008-v1.sh', 166440L, 'b957a8bf3ecddedb813ab31115b5b310dce7bc12ccfcccf7b87321fc4002f464'),
        @('m4_run002_q4_attempt002_mount_probe_failure_closure_v1.json', 26816L, '133b79012db7a67cc9118337514c05444961d5c63a802bc6c1077d0502e7df48'),
        @('m4_run002_q4_attempt003_attempt002_replay_failure_closure_v1.json', 17802L, '68a662e76457df255cc0ebf2f5f761c27dbf304711c2cb37f62a0f09b97384c1'),
        @('m4_run002_q4_attempt004_contained_home_mount_failure_closure_v1.json', 18933L, '53f01c0565a31714b21fa8fae3fd415a4940901dd62b46fe85f0e5d7e1e00e6b'),
        @('m4_run002_q4_attempt005_run001_replay_failure_closure_v1.json', 29339L, 'e3e0e1c3fb46c293423f1dac8377cefa0958c5b1adf49b2e403c69f42126c46a'),
        @('m4_run002_q4_attempt006_container_machine_id_failure_closure_v1.json', 14582L, '38c94bed7c5fe08464426f890221ba4a1192f060e5d7e4bc0de64a2515148ea8'),
        @('verify_m4_run002_q4_attempt002_mount_probe_failure_closure_v2.py', 6400L, '086d88fb328075555ad6a1d5d74eae32b52eac00ab41838e6ec574e4c172862e'),
        @('verify_m4_run002_q4_attempt003_attempt002_replay_failure_closure.py', 16408L, '095b3accb0349af21a92e7c1886809eee9ce433cf777656499727e37246c0cc0'),
        @('verify_m4_run002_q4_attempt004_contained_home_mount_failure_closure.py', 21189L, '8ebd64521cf12f3a93af8d06e1a691b1ad81453013109d17d83ab01bab0f92c9'),
        @('verify_m4_run002_q4_attempt005_run001_replay_failure_closure.py', 32906L, '04fab6f5cc03d04d902def995adaa6d5341b8f3b38e4b6ad049cd9f2f13539b3'),
        @('verify_m4_run002_q4_attempt006_container_machine_id_failure_closure.py', 26620L, '416cda26dd181ce772a11269ea6d8a5fee0e083766e6f25875acf9b8bbd9bd10')
    )
    $packageManifest = @()
    for ($index = 0; $index -lt $packageSpecs.Length; $index++) {
        $specification = $packageSpecs[$index]
        $packageManifest += New-RegularManifestEntry `
            $specification[0] `
            '0400' `
            $specification[1] `
            $specification[2] `
            (100 + $index)
    }
    $absencePaths = [ordered]@{
        attempt008_control = $ExpectedPrior008Control
        attempt008_evidence = $ExpectedPrior008Evidence
        attempt008_q7 = $ExpectedPrior008Q7
        attempt008_root = $ExpectedPrior008Root
        attempt008_run002_results = $ExpectedPrior008Root + '/results/m4-v2-run-002'
        attempt008_scratch = $ExpectedPrior008Scratch
        attempt009_control = $ExpectedControlPath
        attempt009_evidence = $ExpectedEvidence
        attempt009_package = $ExpectedPackagePath
        attempt009_q7 = $ExpectedRoot + '/provenance/qualifications/m4_sparse_multicast_run002_preactivation_v7.json'
        attempt009_root = $ExpectedRoot
        attempt009_run002_results = $ExpectedRoot + '/results/m4-v2-run-002'
        attempt009_scratch = $ExpectedScratch
        run002_claim = $ExpectedRun002Claim
    }
    $absences = @()
    foreach ($role in $absencePaths.Keys) {
        $absences += [ordered]@{
            exists = $false
            path = $absencePaths[$role]
            role = $role
            symlink = $false
        }
    }
    $bundle = [ordered]@{
        complete_history_verified = $true
        ctime_ns = '1787160000000000300'
        device_inode = '2049:900300'
        gid = 1000
        mode = '0400'
        mtime_ns = '1787160000000000300'
        nlink = 1
        path = $ExpectedBundlePath
        sha256 = '535b9e56d33893730e11bbb86d7fe7ccda7172fe3946fa3ced6350147bbf4c90'
        size = 3704752
        sole_ref_commit = $ExpectedGovernance
        sole_ref_name = 'refs/heads/agent/m4-sparse-multicast-v2'
        type = 'regular'
        uid = 1000
    }
    $processCensus = [ordered]@{
        command = 'ps -ww -eo pid=,ppid=,args='
        observation_scope = (
            'Strict point-in-time PID/PPID/argv census for frozen compiler, simulator, ' +
            'runtime, wrapper, qualifier, and builder process classes.'
        )
        relevant_process_count = 0
        snapshot_sha256 = ('4' * 64)
    }
    $prior007Digest = '2' * 64
    $attempt008Digest = '3' * 64
    $stateBasis = [ordered]@{
        attempt008_broader_state_digest = $attempt008Digest
        attempt008_downstream_and_attempt009_prewrite_absences = $absences
        g12_bundle = $bundle
        package008_manifest = $packageManifest
        prior007_broader_state_digest = $prior007Digest
        prior007_post_builder_semantic_record = $postBuilderRecord
        prior007_scratch_manifest = $scratchManifest
        process_census = $processCensus
    }
    [byte[]] $basisBytes = Get-CanonicalJsonBytes -Value $stateBasis -AppendLf $false
    $basisSha256 = Get-HarnessSha256 $basisBytes
    [byte[]] $packageManifestBytes = Get-CanonicalJsonBytes -Value $packageManifest -AppendLf $false
    [byte[]] $scratchManifestBytes = Get-CanonicalJsonBytes -Value $scratchManifest -AppendLf $false
    $record = [ordered]@{
        authority = [ordered]@{
            compiler_authorized = $false
            physical_wse3_execution_authorized = $false
            retained_timing_authorized = $false
            run002_claim_authorized = $false
            simulator_or_runtime_authorized = $false
        }
        diagnostic = [ordered]@{
            attempt008_broader_state_digest = $attempt008Digest
            attempt008_broader_state_digest_only = $true
            attempt008_downstream_and_attempt009_prewrite_absences = $absences
            attempt009_namespace_write_performed_before_observation = $false
            bounded_state_basis_sha256 = $basisSha256
            g12_bundle = $bundle
            historical_hash_baseline_matched = $false
            package008_manifest = $packageManifest
            package008_manifest_complete = $true
            package008_manifest_sha256 = Get-HarnessSha256 $packageManifestBytes
            postqualification_bracket_pending = $true
            prior007_broader_state_digest = $prior007Digest
            prior007_broader_state_digest_only = $true
            prior007_post_builder_semantic_record = $postBuilderRecord
            prior007_scratch_manifest = $scratchManifest
            prior007_scratch_manifest_complete = $true
            prior007_scratch_manifest_sha256 = Get-HarnessSha256 $scratchManifestBytes
            process_census = $processCensus
            scoped_inventory_deltas_excluded_at_observation = $true
            unscoped_remote_inventory_deltas_excluded = $false
        }
        governance = [ordered]@{
            commit = $ExpectedGovernance
            tree = $ExpectedGovernanceTree
        }
        observation_scope = (
            'Point-in-time read-only authentication of the bounded preserved attempt-007 ' +
            'and attempt-008 state plus fresh attempt-009 namespace absences; not a ' +
            'qualification, scientific, execution, timing, or future-state proof.'
        )
        observed_date_utc = '2026-08-19T18:10:00Z'
        schema = 'waferqeq.m4-run002-q7-attempt009-integrated-readonly-prewrite.v1'
        status = 'prewrite-preserved-failure-state-authenticated'
        version = 1
    }
    [byte[]] $payload = Get-CanonicalJsonBytes -Value $record -AppendLf $true
    return [PSCustomObject]@{
        BoundedStateSha256 = $basisSha256
        Bytes = $payload
        Record = $record
    }
}

function New-ValidCompletionFixture {
    param(
        [Parameter(Mandatory = $true)][string] $DiagnosticPayloadSha256,
        [Parameter(Mandatory = $true)][string] $BoundedStateSha256
    )
    $record = [ordered]@{
        bounded_state_basis_sha256 = $BoundedStateSha256
        completed_date_utc = '2026-08-19T18:10:01Z'
        diagnostic_payload_sha256 = $DiagnosticPayloadSha256
        postqualification_bracket_pending = $false
        schema = 'waferqeq.m4-run002-q7-attempt009-integrated-readonly-bracket-completion.v1'
        status = 'preserved-failure-state-bracket-complete'
        version = 1
    }
    [byte[]] $payload = Get-CanonicalJsonBytes -Value $record -AppendLf $true
    return [PSCustomObject]@{
        Bytes = $payload
        Record = $record
    }
}

$validDiagnostic = New-ValidDiagnosticFixture
$validDiagnosticSha256 = Get-HarnessSha256 $validDiagnostic.Bytes
$validCompletion = New-ValidCompletionFixture `
    $validDiagnosticSha256 `
    $validDiagnostic.BoundedStateSha256

function New-RemoteTranscript {
    param(
        [Parameter(Mandatory = $true)][byte[]] $Payload,
        [byte[]] $DiagnosticPayload = $validDiagnostic.Bytes,
        [string] $BoundedStateSha256 = $validDiagnostic.BoundedStateSha256,
        [byte[]] $CompletionPayload = $validCompletion.Bytes
    )
    $payloadSha256 = Get-HarnessSha256 $Payload
    $payloadBase64 = [Convert]::ToBase64String($Payload)
    $diagnosticSha256 = Get-HarnessSha256 $DiagnosticPayload
    $completionSha256 = Get-HarnessSha256 $CompletionPayload
    $text = (
        "ATTEMPT009_SYNTHETIC_REMOTE_PREFIX`n" +
        "$DiagnosticFrameBegin`n" +
        "DIAGNOSTIC_BYTES=$($DiagnosticPayload.LongLength)`n" +
        "DIAGNOSTIC_SHA256=$diagnosticSha256`n" +
        "BOUNDED_STATE_BASIS_SHA256=$BoundedStateSha256`n" +
        "DIAGNOSTIC_BASE64=$([Convert]::ToBase64String($DiagnosticPayload))`n" +
        "$DiagnosticFrameEnd`n" +
        "ATTEMPT009_PREFLIGHT_OK package_tar_name=$PackageTarName " +
        "package_tar_bytes=$PackageTarBytesExpected package_tar_sha256=$PackageTarSha256Expected`n" +
        "ATTEMPT009_PRELAUNCH_OK`n" +
        "QUALIFICATION_COMPLETE root=$ExpectedRoot evidence=$ExpectedEvidence " +
        "q7_bytes=$($Payload.LongLength) q7_sha256=$payloadSha256`n" +
        "ATTEMPT009_EVIDENCE_MANIFEST_BEGIN`n" +
        "ATTEMPT009_EVIDENCE_MANIFEST_END`n" +
        "$CompletionFrameBegin`n" +
        "COMPLETION_BYTES=$($CompletionPayload.LongLength)`n" +
        "COMPLETION_SHA256=$completionSha256`n" +
        "DIAGNOSTIC_SHA256=$diagnosticSha256`n" +
        "BOUNDED_STATE_BASIS_SHA256=$BoundedStateSha256`n" +
        "COMPLETION_BASE64=$([Convert]::ToBase64String($CompletionPayload))`n" +
        "$CompletionFrameEnd`n" +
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

function New-MutatedDiagnosticPayload {
    param([Parameter(Mandatory = $true)][scriptblock] $Mutation)
    $record = ConvertFrom-CanonicalAsciiJsonPayload `
        $validDiagnostic.Bytes `
        8000000L `
        'harness diagnostic copy'
    [void] (& $Mutation $record)
    return ,(Get-CanonicalJsonBytes -Value $record -AppendLf $true)
}

function New-MutatedCompletionPayload {
    param([Parameter(Mandatory = $true)][scriptblock] $Mutation)
    $record = ConvertFrom-CanonicalAsciiJsonPayload `
        $validCompletion.Bytes `
        1000000L `
        'harness completion copy'
    [void] (& $Mutation $record)
    return ,(Get-CanonicalJsonBytes -Value $record -AppendLf $true)
}

Assert-Rejected {
    $duplicate = $validText.Replace(
        $DiagnosticFrameBegin,
        "$DiagnosticFrameBegin`n$DiagnosticFrameBegin"
    )
    Assert-SuccessfulRemoteOutput $Utf8Strict.GetBytes($duplicate)
} 'duplicate diagnostic frame'
Assert-Rejected {
    $missing = $validText.Replace("$DiagnosticFrameEnd`n", '')
    Assert-SuccessfulRemoteOutput $Utf8Strict.GetBytes($missing)
} 'missing diagnostic frame end'
Assert-Rejected {
    $duplicate = $validText.Replace(
        $CompletionFrameBegin,
        "$CompletionFrameBegin`n$CompletionFrameBegin"
    )
    Assert-SuccessfulRemoteOutput $Utf8Strict.GetBytes($duplicate)
} 'duplicate completion frame'
Assert-Rejected {
    $missing = $validText.Replace("$CompletionFrameEnd`n", '')
    Assert-SuccessfulRemoteOutput $Utf8Strict.GetBytes($missing)
} 'missing completion frame end'
Assert-Rejected {
    $diagnosticStart = $validText.IndexOf(
        "$DiagnosticFrameBegin`n",
        [StringComparison]::Ordinal
    )
    $diagnosticEnd = $validText.IndexOf(
        "$DiagnosticFrameEnd`n",
        $diagnosticStart,
        [StringComparison]::Ordinal
    ) + $DiagnosticFrameEnd.Length + 1
    $completionStart = $validText.IndexOf(
        "$CompletionFrameBegin`n",
        [StringComparison]::Ordinal
    )
    $completionEnd = $validText.IndexOf(
        "$CompletionFrameEnd`n",
        $completionStart,
        [StringComparison]::Ordinal
    ) + $CompletionFrameEnd.Length + 1
    if (
        $diagnosticStart -lt 0 -or
        $diagnosticEnd -le $diagnosticStart -or
        $completionStart -le $diagnosticEnd -or
        $completionEnd -le $completionStart
    ) {
        Stop-Harness 'could not construct true prewrite/completion reorder adversary'
    }
    $diagnosticBlock = $validText.Substring(
        $diagnosticStart,
        $diagnosticEnd - $diagnosticStart
    )
    $completionBlock = $validText.Substring(
        $completionStart,
        $completionEnd - $completionStart
    )
    $reordered = (
        $validText.Substring(0, $diagnosticStart) +
        $completionBlock +
        $validText.Substring(
            $diagnosticEnd,
            $completionStart - $diagnosticEnd
        ) +
        $diagnosticBlock +
        $validText.Substring($completionEnd)
    )
    Assert-SuccessfulRemoteOutput $Utf8Strict.GetBytes($reordered)
} 'prewrite and completion frame reorder'
Assert-Rejected {
    $completionStart = $validText.IndexOf(
        "$CompletionFrameBegin`n",
        [StringComparison]::Ordinal
    )
    $q7Start = $validText.IndexOf(
        "$FrameBegin`n",
        $completionStart,
        [StringComparison]::Ordinal
    )
    $successStart = $validText.IndexOf(
        "$SuccessMarker`n",
        $q7Start,
        [StringComparison]::Ordinal
    )
    if ($completionStart -lt 0 -or $q7Start -le $completionStart -or $successStart -le $q7Start) {
        Stop-Harness 'could not construct true completion/Q7 reorder adversary'
    }
    $completionBlock = $validText.Substring(
        $completionStart,
        $q7Start - $completionStart
    )
    $q7Block = $validText.Substring($q7Start, $successStart - $q7Start)
    $reordered = (
        $validText.Substring(0, $completionStart) +
        $q7Block +
        $completionBlock +
        $validText.Substring($successStart)
    )
    Assert-SuccessfulRemoteOutput $Utf8Strict.GetBytes($reordered)
} 'completion and Q7 frame reorder'
$validPreflightLine = (
    'ATTEMPT009_PREFLIGHT_OK package_tar_name=' +
    $PackageTarName +
    ' package_tar_bytes=' +
    $PackageTarBytesExpected +
    ' package_tar_sha256=' +
    $PackageTarSha256Expected
)
Assert-Rejected {
    $duplicate = $validText.Replace(
        "$validPreflightLine`n",
        "$validPreflightLine`n$validPreflightLine`n"
    )
    Assert-SuccessfulRemoteOutput $Utf8Strict.GetBytes($duplicate)
} 'duplicate preflight marker'
Assert-Rejected {
    $missing = $validText.Replace("ATTEMPT009_PRELAUNCH_OK`n", '')
    Assert-SuccessfulRemoteOutput $Utf8Strict.GetBytes($missing)
} 'missing prelaunch marker'
Assert-Rejected {
    $reordered = $validText.Replace(
        "$validPreflightLine`nATTEMPT009_PRELAUNCH_OK`n",
        "ATTEMPT009_PRELAUNCH_OK`n$validPreflightLine`n"
    )
    Assert-SuccessfulRemoteOutput $Utf8Strict.GetBytes($reordered)
} 'preflight and prelaunch reorder'
Assert-Rejected {
    $badBase64 = [regex]::Replace(
        $validText,
        '(?m)^DIAGNOSTIC_BASE64=.',
        'DIAGNOSTIC_BASE64=*'
    )
    Assert-SuccessfulRemoteOutput $Utf8Strict.GetBytes($badBase64)
} 'malformed diagnostic base64'
Assert-Rejected {
    $badSha = $validText.Replace(
        "DIAGNOSTIC_SHA256=$validDiagnosticSha256",
        ('DIAGNOSTIC_SHA256=' + ('0' * 64))
    )
    Assert-SuccessfulRemoteOutput $Utf8Strict.GetBytes($badSha)
} 'diagnostic SHA mismatch'
Assert-Rejected {
    $badBasis = $validText.Replace(
        "BOUNDED_STATE_BASIS_SHA256=$($validDiagnostic.BoundedStateSha256)",
        ('BOUNDED_STATE_BASIS_SHA256=' + ('0' * 64))
    )
    Assert-SuccessfulRemoteOutput $Utf8Strict.GetBytes($badBasis)
} 'bounded-state echo mismatch'

[byte[]] $noncanonicalDiagnostic = $Utf8Strict.GetBytes(
    $Utf8Strict.GetString($validDiagnostic.Bytes).Replace('{"authority"', '{ "authority"')
)
Assert-Rejected {
    Assert-PrewriteDiagnosticPayload `
        $noncanonicalDiagnostic `
        $validDiagnostic.BoundedStateSha256
} 'noncanonical diagnostic JSON'
[byte[]] $duplicateDiagnostic = $Utf8Strict.GetBytes(
    $Utf8Strict.GetString($validDiagnostic.Bytes).Replace(
        '"version":1}',
        '"version":1,"version":1}'
    )
)
Assert-Rejected {
    Assert-PrewriteDiagnosticPayload `
        $duplicateDiagnostic `
        $validDiagnostic.BoundedStateSha256
} 'duplicate diagnostic JSON key'

$diagnosticMutations = @(
    [PSCustomObject]@{
        Label = 'prewrite status lie'
        Mutation = { param($record) $record['status'] = 'wrong' }
    },
    [PSCustomObject]@{
        Label = 'diagnostic pending false'
        Mutation = { param($record) $record['diagnostic']['postqualification_bracket_pending'] = $false }
    },
    [PSCustomObject]@{
        Label = 'diagnostic scoped completeness false'
        Mutation = { param($record) $record['diagnostic']['package008_manifest_complete'] = $false }
    },
    [PSCustomObject]@{
        Label = 'diagnostic unscoped overclaim'
        Mutation = { param($record) $record['diagnostic']['unscoped_remote_inventory_deltas_excluded'] = $true }
    },
    [PSCustomObject]@{
        Label = 'diagnostic historical baseline overclaim'
        Mutation = { param($record) $record['diagnostic']['historical_hash_baseline_matched'] = $true }
    },
    [PSCustomObject]@{
        Label = 'diagnostic pre-observation namespace write'
        Mutation = { param($record) $record['diagnostic']['attempt009_namespace_write_performed_before_observation'] = $true }
    },
    [PSCustomObject]@{
        Label = 'package manifest order'
        Mutation = {
            param($record)
            [object[]] $items = @($record['diagnostic']['package008_manifest'])
            $temporary = $items[0]
            $items[0] = $items[1]
            $items[1] = $temporary
            $record['diagnostic']['package008_manifest'] = $items
        }
    },
    [PSCustomObject]@{
        Label = 'package manifest numeric mode'
        Mutation = { param($record) $record['diagnostic']['package008_manifest'][0]['mode'] = 400 }
    },
    [PSCustomObject]@{
        Label = 'package manifest wrong exact SHA'
        Mutation = { param($record) $record['diagnostic']['package008_manifest'][0]['sha256'] = ('0' * 64) }
    },
    [PSCustomObject]@{
        Label = 'scratch fixed exit identity'
        Mutation = { param($record) $record['diagnostic']['prior007_scratch_manifest'][1]['size'] = 3 }
    },
    [PSCustomObject]@{
        Label = 'scratch directory null SHA key'
        Mutation = { param($record) $record['diagnostic']['prior007_scratch_manifest'][0]['sha256'] = $null }
    },
    [PSCustomObject]@{
        Label = 'post-builder semantic scope'
        Mutation = { param($record) $record['diagnostic']['prior007_post_builder_semantic_record']['scope'] = 'wrong' }
    },
    [PSCustomObject]@{
        Label = 'post-builder numeric false'
        Mutation = {
            param($record)
            $record['diagnostic']['prior007_post_builder_semantic_record']['observation']['run002_claim']['exists'] = 0
        }
    },
    [PSCustomObject]@{
        Label = 'bundle complete-history false'
        Mutation = { param($record) $record['diagnostic']['g12_bundle']['complete_history_verified'] = $false }
    },
    [PSCustomObject]@{
        Label = 'bundle wrong sole ref'
        Mutation = { param($record) $record['diagnostic']['g12_bundle']['sole_ref_commit'] = ('0' * 40) }
    },
    [PSCustomObject]@{
        Label = 'absence path mismatch'
        Mutation = {
            param($record)
            $record['diagnostic']['attempt008_downstream_and_attempt009_prewrite_absences'][0]['path'] = '/wrong'
        }
    },
    [PSCustomObject]@{
        Label = 'absence numeric false'
        Mutation = {
            param($record)
            $record['diagnostic']['attempt008_downstream_and_attempt009_prewrite_absences'][0]['exists'] = 0
        }
    },
    [PSCustomObject]@{
        Label = 'process count nonzero'
        Mutation = { param($record) $record['diagnostic']['process_census']['relevant_process_count'] = 1 }
    },
    [PSCustomObject]@{
        Label = 'process snapshot malformed'
        Mutation = { param($record) $record['diagnostic']['process_census']['snapshot_sha256'] = 'bad' }
    }
)
foreach ($case in $diagnosticMutations) {
    [byte[]] $mutated = New-MutatedDiagnosticPayload $case.Mutation
    Assert-Rejected {
        Assert-PrewriteDiagnosticPayload `
            $mutated `
            $validDiagnostic.BoundedStateSha256
    } $case.Label
}

$completionMutations = @(
    [PSCustomObject]@{
        Label = 'completion pending true'
        Mutation = { param($record) $record['postqualification_bracket_pending'] = $true }
    },
    [PSCustomObject]@{
        Label = 'completion diagnostic digest mismatch'
        Mutation = { param($record) $record['diagnostic_payload_sha256'] = ('0' * 64) }
    },
    [PSCustomObject]@{
        Label = 'completion bounded-state mismatch'
        Mutation = { param($record) $record['bounded_state_basis_sha256'] = ('0' * 64) }
    },
    [PSCustomObject]@{
        Label = 'completion UTC precedes prewrite'
        Mutation = { param($record) $record['completed_date_utc'] = '2026-08-19T18:09:59Z' }
    },
    [PSCustomObject]@{
        Label = 'completion status mismatch'
        Mutation = { param($record) $record['status'] = 'wrong' }
    }
)
foreach ($case in $completionMutations) {
    [byte[]] $mutated = New-MutatedCompletionPayload $case.Mutation
    Assert-Rejected {
        Assert-SuccessfulRemoteOutput (
            New-RemoteTranscript -Payload $validQ7 -CompletionPayload $mutated
        )
    } $case.Label
}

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
    $validJson.Replace('"attempt":9', '"attempt":8') + [string][char] 10
)
[byte[]] $wrongNamespaceTranscript = New-RemoteTranscript $wrongNamespaceQ7
Assert-Rejected {
    Assert-SuccessfulRemoteOutput $wrongNamespaceTranscript
} 'wrong Q7 namespace'
[byte[]] $wrongTestsQ7 = $Utf8Strict.GetBytes(
    $validJson.Replace('"count":583', '"count":582') + [string][char] 10
)
Assert-Rejected {
    Assert-SuccessfulRemoteOutput (New-RemoteTranscript $wrongTestsQ7)
} 'wrong Q7 test count'
[byte[]] $booleanTestsQ7 = $Utf8Strict.GetBytes(
    $validJson.Replace('"count":583', '"count":true') + [string][char] 10
)
Assert-Rejected {
    Assert-SuccessfulRemoteOutput (New-RemoteTranscript $booleanTestsQ7)
} 'boolean Q7 test count'
[byte[]] $staleNamespacePathQ7 = $Utf8Strict.GetBytes(
    $validJson.Replace('attempt-009', 'attempt-008') + [string][char] 10
)
Assert-Rejected {
    Assert-SuccessfulRemoteOutput (New-RemoteTranscript $staleNamespacePathQ7)
} 'stale attempt008 Q7 paths'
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
    $validJson.Replace('"attempt":9', '"attempt":true') + [string][char] 10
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
[byte[]] $templateBytesAfter = [IO.File]::ReadAllBytes($TemplatePath)
[byte[]] $packageTarBytesAfter = [IO.File]::ReadAllBytes($PackageTarPath)
Assert-HarnessBytesEqual $templateBytesBefore $templateBytesAfter 'template no-drift'
Assert-HarnessBytesEqual $packageTarBytesBefore $packageTarBytesAfter 'package tar no-drift'
if (
    [IO.File]::GetAttributes($TemplatePath) -ne $templateAttributes -or
    [IO.File]::GetAttributes($PackageTarPath) -ne $packageTarAttributes
) {
    Stop-Harness 'template or package tar attributes drifted'
}
[byte[]] $harnessBytesAfter = [IO.File]::ReadAllBytes($HarnessPathExpected)
Assert-HarnessBytesEqual $harnessBytesBefore $harnessBytesAfter 'harness self no-drift'
if ((Get-HarnessSha256 $harnessBytesAfter) -cne $harnessSha256Before) {
    Stop-Harness 'harness self SHA-256 drifted'
}
if (
    [IO.File]::GetAttributes($ControllerPathExpected) -ne $controllerAttributes -or
    [IO.File]::GetAttributes($KnownHostsPathExpected) -ne $knownHostsAttributes -or
    [IO.File]::GetAttributes($HarnessPathExpected) -ne $harnessAttributes
) {
    Stop-Harness 'controller, known-hosts, or harness attributes drifted'
}
Assert-FailedHarnessEvidence
Write-Output 'Q7_ATTEMPT009_TRANSPORT_LOCAL_HARNESS_PASS'
