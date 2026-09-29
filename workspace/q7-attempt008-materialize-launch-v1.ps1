#Requires -Version 5.1

[CmdletBinding()]
param(
    [ValidateSet('Materialize', 'Audit', 'Launch', 'HarnessDefinitions')]
    [string] $Mode = 'Materialize'
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

# Q7 attempt-008 one-connection materializer v1. Materialize and Audit never
# start ssh. Only an explicit Launch can perform the one frozen connection.
$TemplateName = 'q7-attempt008-one-connection-driver-v1.template.sh'
$PackageTarName = 'wafer-qeq-m4-q7-package-4082134d8c6b-attempt-008.tar'
$BundleName = 'wafer-qeq-m4-g12-4082134d8c6b.bundle'
$KnownHostsName = 'q7-attempt008-known-hosts-v1'
$OutputName = 'q7-attempt008-one-connection-driver-v1.materialized-v1.sh'
$RetrievedOutputName = 'm4_sparse_multicast_run002_preactivation_v7.attempt-008.retrieved-v1.json'

$TemplatePath = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot $TemplateName))
$PackageTarPath = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot $PackageTarName))
$BundlePath = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot $BundleName))
$KnownHostsPath = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot $KnownHostsName))
$OutputPath = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot $OutputName))
$RetrievedOutputPath = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot $RetrievedOutputName))

$TemplateBytesExpected = 99468L
$TemplateSha256Expected = '5368b087ee5e535c2a328b645dab728c9651f6f3366951c40521296b15da04f7'
$PackageTarBytesExpected = 501760L
$PackageTarSha256Expected = 'f85c3397a9127dc5ea2746221be6e4c7ea5ec67deaf69df8bd4e604ea6c6b172'
$BundleBytesExpected = 3704752L
$BundleSha256Expected = '535b9e56d33893730e11bbb86d7fe7ccda7172fe3946fa3ced6350147bbf4c90'
$KnownHostsBytesExpected = 95L
$KnownHostsSha256Expected = '54a143596ae5edb071e560ae007781fe9618273be6a7c893f8159adb5412cebd'
$MaterializedBytesExpected = 5781880L
$MaterializedSha256Expected = 'fa5a93db2738a017de29debac76eb864d387c9a51a7657fdc26d850f6964d8b5'

$PackageMarker = '__Q7_G12_ATTEMPT008_PACKAGE_TAR_PAYLOAD__'
$PackageDelimiter = '__Q7_G12_ATTEMPT008_PACKAGE_TAR_BASE64__'
$BundleMarker = '__Q7_G12_BUNDLE_BASE64_PAYLOAD__'
$BundleDelimiter = '__Q7_G12_BUNDLE_BASE64__'
$PackagePayloadStartAnchor = "--keep-old-files --no-same-owner`n"
$BundlePayloadStartAnchor = "<<'$BundleDelimiter'`n"
$FrameBegin = 'ATTEMPT008_Q7_PAYLOAD_BEGIN'
$FrameEnd = 'ATTEMPT008_Q7_PAYLOAD_END'
$SuccessMarker = 'ATTEMPT008_QUALIFICATION_COMPLETE'
$ExpectedGovernance = '4082134d8c6b6a0137ae0dfb898d2bf026eb7d5e'
$ExpectedRoot = '/home/ubuntu/wafer-qeq-m4-g12-4082134d8c6b-q7-attempt-008'
$ExpectedEvidence = $ExpectedRoot + '/results/m4-run002-q7-preactivation-4082134d8c6b-attempt-008'
$ExpectedHostEvidencePath = 'results/m4-run002-q7-preactivation-4082134d8c6b-attempt-008/records/host-machine-identity.json'
$ExpectedControlPath = '/home/ubuntu/waferqeq-q7-unbound-control-4082134d8c6b-attempt-008.txt'
$ExpectedClaimBoundary = 'Compiler-free qualification of repaired run-002 governance only; no CSL compile, simulator/runtime execution, timing, chemistry outcome, performance result, or physical WSE-3 observation.'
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

function Stop-Materializer {
    param([Parameter(Mandatory = $true)][string] $Message)
    throw "ATTEMPT008_MATERIALIZER_ERROR: $Message"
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

function Assert-FrozenIdentityContract {
    param(
        [Parameter(Mandatory = $true)][string] $Label,
        [Parameter(Mandatory = $true)][long] $ExpectedBytes,
        [Parameter(Mandatory = $true)][string] $ExpectedSha256
    )
    if ($ExpectedBytes -le 0) {
        Stop-Materializer "$Label byte identity is not frozen"
    }
    if ($ExpectedSha256 -cnotmatch '^[0-9a-f]{64}$') {
        Stop-Materializer "$Label SHA-256 identity is not frozen"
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

function Test-AnyPathEntry {
    param([Parameter(Mandatory = $true)][string] $LiteralPath)
    if ([IO.File]::Exists($LiteralPath) -or [IO.Directory]::Exists($LiteralPath)) {
        return $true
    }
    return [bool] (Get-Item -Force -LiteralPath $LiteralPath -ErrorAction SilentlyContinue)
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
    Assert-FrozenIdentityContract 'template' $TemplateBytesExpected $TemplateSha256Expected
    Assert-FrozenIdentityContract 'package tar' $PackageTarBytesExpected $PackageTarSha256Expected
    Assert-FrozenIdentityContract 'bundle' $BundleBytesExpected $BundleSha256Expected
    Assert-FrozenIdentityContract 'known-hosts' $KnownHostsBytesExpected $KnownHostsSha256Expected
    Assert-FrozenIdentityContract 'materialized script' $MaterializedBytesExpected $MaterializedSha256Expected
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

function Assert-ExactKeySet {
    param(
        [Parameter(Mandatory = $true)][Collections.IDictionary] $Value,
        [Parameter(Mandatory = $true)][string[]] $Expected,
        [Parameter(Mandatory = $true)][string] $Label
    )
    $observed = [string[]] @($Value.Keys | ForEach-Object { [string] $_ })
    $observedSorted = [string[]] $observed.Clone()
    $expectedSorted = [string[]] $Expected.Clone()
    [Array]::Sort($observedSorted, [StringComparer]::Ordinal)
    [Array]::Sort($expectedSorted, [StringComparer]::Ordinal)
    if ($observedSorted.Length -ne $expectedSorted.Length) {
        Stop-Materializer "$Label key count differs"
    }
    for ($index = 0; $index -lt $expectedSorted.Length; $index++) {
        if ($observedSorted[$index] -cne $expectedSorted[$index]) {
            Stop-Materializer "$Label key set differs"
        }
    }
}

function Assert-CanonicalJsonTree {
    param(
        [AllowNull()] $Value,
        [Parameter(Mandatory = $true)][string] $Label
    )
    if ($Value -is [Collections.IDictionary]) {
        $keys = [string[]] @($Value.Keys | ForEach-Object { [string] $_ })
        $sorted = [string[]] $keys.Clone()
        [Array]::Sort($sorted, [StringComparer]::Ordinal)
        if ($keys.Length -ne $sorted.Length) {
            Stop-Materializer "$Label object key cardinality differs"
        }
        for ($index = 0; $index -lt $keys.Length; $index++) {
            if ($keys[$index] -cne $sorted[$index]) {
                Stop-Materializer "$Label object keys are not in ordinal order"
            }
            Assert-CanonicalJsonTree $Value[$keys[$index]] "$Label.$($keys[$index])"
        }
        return
    }
    if ($Value -is [Collections.IEnumerable] -and $Value -isnot [string]) {
        $index = 0
        foreach ($item in $Value) {
            Assert-CanonicalJsonTree $item "$Label[$index]"
            $index++
        }
        return
    }
    if ($Value -is [double]) {
        if ([double]::IsNaN($Value) -or [double]::IsInfinity($Value)) {
            Stop-Materializer "$Label contains a non-finite double"
        }
    }
    if ($Value -is [single]) {
        if ([single]::IsNaN($Value) -or [single]::IsInfinity($Value)) {
            Stop-Materializer "$Label contains a non-finite single"
        }
    }
}

function Assert-Q7Payload {
    param([Parameter(Mandatory = $true)][byte[]] $Bytes)
    if ($Bytes.LongLength -lt 1 -or $Bytes.LongLength -gt 1000000L) {
        Stop-Materializer 'retrieved Q7 byte length is outside the frozen safe bound'
    }
    $lfCount = 0
    foreach ($value in $Bytes) {
        if ($value -eq 0 -or $value -eq 13 -or $value -gt 127) {
            Stop-Materializer 'retrieved Q7 is not NUL-free, CR-free canonical ASCII'
        }
        if ($value -eq 10) {
            $lfCount++
        }
    }
    if ($Bytes[$Bytes.Length - 1] -ne 10 -or $lfCount -ne 1) {
        Stop-Materializer 'retrieved Q7 is not compact JSON plus exactly one final LF'
    }
    try {
        $text = $Utf8Strict.GetString($Bytes)
    }
    catch {
        Stop-Materializer "retrieved Q7 is not strict UTF-8: $($_.Exception.Message)"
    }
    try {
        Add-Type -AssemblyName System.Web.Extensions
        $serializer = New-Object Web.Script.Serialization.JavaScriptSerializer
        $serializer.MaxJsonLength = 1000000
        $serializer.RecursionLimit = 256
        $record = $serializer.DeserializeObject($text)
    }
    catch {
        Stop-Materializer "retrieved Q7 JSON parse failed: $($_.Exception.Message)"
    }
    if ($record -isnot [Collections.IDictionary]) {
        Stop-Materializer 'retrieved Q7 top level is not an object'
    }
    Assert-CanonicalJsonTree $record 'Q7'
    try {
        $rendered = $serializer.Serialize($record)
    }
    catch {
        Stop-Materializer "retrieved Q7 JSON re-render failed: $($_.Exception.Message)"
    }
    $rendered = $rendered.Replace('\u003e', '>').Replace('\u003c', '<')
    $rendered = $rendered.Replace('\u0026', '&')
    $rendered = $rendered.Replace('\u0027', [string][char] 39)
    if (($rendered + [string][char] 10) -cne $text) {
        Stop-Materializer 'retrieved Q7 is not exact canonical sorted JSON plus LF'
    }

    Assert-ExactKeySet $record @(
        'authority',
        'claim_boundary',
        'execution_environment',
        'inputs',
        'pre_activation_observations',
        'qualification',
        'recorded_date_utc',
        'schema',
        'source',
        'status',
        'version'
    ) 'Q7 top level'
    if ($record['schema'] -cne 'waferqeq.m4-sparse-multicast-run002-preactivation-qualification') {
        Stop-Materializer 'retrieved Q7 schema differs'
    }
    if (
        $record['version'] -is [bool] -or
        ($record['version'] -isnot [int] -and $record['version'] -isnot [long]) -or
        [long] $record['version'] -ne 7L
    ) {
        Stop-Materializer 'retrieved Q7 version differs'
    }
    if ($record['status'] -cne 'compiler-free-run002-preactivation-passed') {
        Stop-Materializer 'retrieved Q7 status differs'
    }
    if ($record['claim_boundary'] -cne $ExpectedClaimBoundary) {
        Stop-Materializer 'retrieved Q7 claim boundary differs'
    }

    $source = $record['source']
    if ($source -isnot [Collections.IDictionary]) {
        Stop-Materializer 'retrieved Q7 source ledger is not an object'
    }
    Assert-ExactKeySet $source @(
        'branch',
        'failure_closure_commit',
        'governance_commit',
        'private',
        'remote',
        'source_repair_commit'
    ) 'Q7 source'
    if ($source['governance_commit'] -cne $ExpectedGovernance) {
        Stop-Materializer 'retrieved Q7 governance commit differs'
    }
    if ($source['branch'] -cne 'agent/m4-sparse-multicast-v2') {
        Stop-Materializer 'retrieved Q7 source branch differs'
    }
    if ($source['remote'] -cne 'https://github.com/eyupbasaran/wafer-qeq.git') {
        Stop-Materializer 'retrieved Q7 source remote differs'
    }
    if ($source['private'] -isnot [bool] -or $source['private'] -ne $true) {
        Stop-Materializer 'retrieved Q7 source private field is not typed true'
    }
    if ($source['failure_closure_commit'] -cne 'c24ec9955f330a81c912a9005d00d938fe83898a') {
        Stop-Materializer 'retrieved Q7 failure-closure commit differs'
    }
    if ($source['source_repair_commit'] -cne 'aac03152703fc91c3d9af7e5cb2ff291289f10a6') {
        Stop-Materializer 'retrieved Q7 source-repair commit differs'
    }

    $authority = $record['authority']
    $authorityKeys = @(
        'compile_authorized',
        'fabric_simulator_execution_authorized',
        'materialization_authorized',
        'outcome_access_authorized',
        'physical_wse3_execution_authorized',
        'retained_timing_authorized'
    )
    if ($authority -isnot [Collections.IDictionary]) {
        Stop-Materializer 'retrieved Q7 authority ledger is not an object'
    }
    Assert-ExactKeySet $authority $authorityKeys 'Q7 authority'
    foreach ($key in $authorityKeys) {
        if ($authority[$key] -isnot [bool] -or $authority[$key] -ne $false) {
            Stop-Materializer "retrieved Q7 authority field is not typed false: $key"
        }
    }

    $qualification = $record['qualification']
    if ($qualification -isnot [Collections.IDictionary]) {
        Stop-Materializer 'retrieved Q7 qualification ledger is not an object'
    }
    $namespace = $qualification['qualification_namespace']
    if ($namespace -isnot [Collections.IDictionary]) {
        Stop-Materializer 'retrieved Q7 qualification namespace is not an object'
    }
    Assert-ExactKeySet $namespace @('attempt', 'series') 'Q7 qualification namespace'
    if ($namespace['series'] -cne 'q7') {
        Stop-Materializer 'retrieved Q7 namespace series differs'
    }
    if (
        $namespace['attempt'] -is [bool] -or
        ($namespace['attempt'] -isnot [int] -and $namespace['attempt'] -isnot [long]) -or
        [long] $namespace['attempt'] -ne 8L
    ) {
        Stop-Materializer 'retrieved Q7 namespace attempt differs'
    }
    $tests = $qualification['tests']
    if ($tests -isnot [Collections.IDictionary]) {
        Stop-Materializer 'retrieved Q7 test ledger is not an object'
    }
    Assert-ExactKeySet $tests @('count', 'errors', 'failures', 'skipped') 'Q7 tests'
    foreach ($key in @('count', 'errors', 'failures', 'skipped')) {
        if ($tests[$key] -is [bool] -or ($tests[$key] -isnot [int] -and $tests[$key] -isnot [long])) {
            Stop-Materializer "retrieved Q7 test field is not an integer: $key"
        }
    }
    if (
        [long] $tests['count'] -ne 583L -or
        [long] $tests['errors'] -ne 0L -or
        [long] $tests['failures'] -ne 0L -or
        [long] $tests['skipped'] -ne 0L
    ) {
        Stop-Materializer 'retrieved Q7 exact 583-pass test ledger differs'
    }
    $hostEvidence = $qualification['host_machine_identity_evidence']
    if (
        $hostEvidence -isnot [Collections.IDictionary] -or
        $hostEvidence['path'] -cne $ExpectedHostEvidencePath
    ) {
        Stop-Materializer 'retrieved Q7 host-machine evidence path differs'
    }
    try {
        $hostControl = $qualification['container_bind_contract']['contained_home_mount']['host_home_control']
    }
    catch {
        Stop-Materializer 'retrieved Q7 contained-home control is absent'
    }
    if (
        $hostControl -isnot [Collections.IDictionary] -or
        $hostControl['path'] -cne $ExpectedControlPath
    ) {
        Stop-Materializer 'retrieved Q7 contained-home control path differs'
    }
}

function Assert-SuccessfulRemoteOutput {
    param(
        [Parameter(Mandatory = $true)][byte[]] $StdoutBytes
    )
    if ($StdoutBytes.LongLength -lt 1) {
        Stop-Materializer 'the sole SSH process produced empty stdout'
    }
    foreach ($value in $StdoutBytes) {
        if ($value -eq 0 -or $value -eq 13 -or $value -gt 127) {
            Stop-Materializer 'the sole SSH stdout is not NUL-free, CR-free ASCII'
        }
    }
    try {
        $stdout = $Utf8Strict.GetString($StdoutBytes)
    }
    catch {
        Stop-Materializer "the sole SSH stdout is not strict UTF-8: $($_.Exception.Message)"
    }
    Assert-TextExactlyOnce $stdout $FrameBegin 'Q7 payload begin marker'
    Assert-TextExactlyOnce $stdout $FrameEnd 'Q7 payload end marker'
    Assert-TextExactlyOnce $stdout $SuccessMarker 'remote success marker'
    if (-not $stdout.EndsWith(($SuccessMarker + [string][char] 10), [StringComparison]::Ordinal)) {
        Stop-Materializer 'remote success marker is not the exact final stdout line'
    }
    $lines = $stdout.Split([char] 10)
    if ($lines.Length -lt 7 -or $lines[$lines.Length - 1] -cne '') {
        Stop-Materializer 'remote stdout lacks the exact terminal frame'
    }
    $base = $lines.Length - 7
    if (
        $lines[$base] -cne $FrameBegin -or
        $lines[$base + 4] -cne $FrameEnd -or
        $lines[$base + 5] -cne $SuccessMarker
    ) {
        Stop-Materializer 'remote terminal frame order differs'
    }
    if ($lines[$base + 1] -cnotmatch '^Q7_BYTES=([1-9][0-9]*)$') {
        Stop-Materializer 'remote Q7 byte declaration is not canonical'
    }
    try {
        $declaredBytes = [long]::Parse(
            $Matches[1],
            [Globalization.NumberStyles]::None,
            [Globalization.CultureInfo]::InvariantCulture
        )
    }
    catch {
        Stop-Materializer 'remote Q7 byte declaration cannot be parsed'
    }
    if ($declaredBytes -gt 1000000L) {
        Stop-Materializer 'remote Q7 byte declaration exceeds the frozen safe bound'
    }
    if ($lines[$base + 2] -cnotmatch '^Q7_SHA256=([0-9a-f]{64})$') {
        Stop-Materializer 'remote Q7 SHA-256 declaration is not canonical'
    }
    $declaredSha256 = $Matches[1]
    if (-not $lines[$base + 3].StartsWith('Q7_BASE64=', [StringComparison]::Ordinal)) {
        Stop-Materializer 'remote Q7 base64 declaration is absent'
    }
    $encoded = $lines[$base + 3].Substring('Q7_BASE64='.Length)
    if ($encoded.Length -lt 4 -or ($encoded.Length % 4) -ne 0) {
        Stop-Materializer 'remote Q7 base64 length is not canonical'
    }
    try {
        $decoded = [Convert]::FromBase64String($encoded)
    }
    catch {
        Stop-Materializer "remote Q7 base64 is malformed: $($_.Exception.Message)"
    }
    if ([Convert]::ToBase64String($decoded) -cne $encoded) {
        Stop-Materializer 'remote Q7 base64 is not canonical RFC4648 encoding'
    }
    if ($decoded.LongLength -ne $declaredBytes) {
        Stop-Materializer 'decoded Q7 byte length differs from the remote declaration'
    }
    $observedSha256 = Get-Sha256Hex $decoded
    if ($observedSha256 -cne $declaredSha256) {
        Stop-Materializer 'decoded Q7 SHA-256 differs from the remote declaration'
    }
    $qualifierPattern = (
        '(?m)^QUALIFICATION_COMPLETE root=' +
        [regex]::Escape($ExpectedRoot) +
        ' evidence=' +
        [regex]::Escape($ExpectedEvidence) +
        ' q7_bytes=(?<bytes>[1-9][0-9]*) q7_sha256=(?<sha>[0-9a-f]{64})$'
    )
    $qualifierMatches = [regex]::Matches($stdout, $qualifierPattern)
    if ($qualifierMatches.Count -ne 1) {
        Stop-Materializer 'remote stdout lacks exactly one matching qualifier success line'
    }
    if (
        [long]::Parse(
            $qualifierMatches[0].Groups['bytes'].Value,
            [Globalization.NumberStyles]::None,
            [Globalization.CultureInfo]::InvariantCulture
        ) -ne $declaredBytes -or
        $qualifierMatches[0].Groups['sha'].Value -cne $declaredSha256
    ) {
        Stop-Materializer 'qualifier success identity differs from the terminal Q7 frame'
    }
    Assert-Q7Payload $decoded
    return ,$decoded
}

function Publish-CapturedSshStreams {
    param(
        [Parameter(Mandatory = $true)][byte[]] $StdoutBytes,
        [Parameter(Mandatory = $true)][byte[]] $StderrBytes,
        [Parameter(Mandatory = $true)][long] $InputBytesTotal,
        [Parameter(Mandatory = $true)][long] $InputBytesConfirmed
    )
    [Console]::Error.WriteLine("SSH_STDIN_TOTAL_BYTES=$InputBytesTotal")
    [Console]::Error.WriteLine("SSH_STDIN_CONFIRMED_BYTES=$InputBytesConfirmed")
    [Console]::Error.WriteLine("SSH_STDOUT_BYTES=$($StdoutBytes.LongLength)")
    [Console]::Error.WriteLine("SSH_STDOUT_SHA256=$(Get-Sha256Hex $StdoutBytes)")
    [Console]::Error.WriteLine("SSH_STDOUT_BASE64=$([Convert]::ToBase64String($StdoutBytes))")
    [Console]::Error.WriteLine("SSH_STDERR_BYTES=$($StderrBytes.LongLength)")
    [Console]::Error.WriteLine("SSH_STDERR_SHA256=$(Get-Sha256Hex $StderrBytes)")
    [Console]::Error.WriteLine("SSH_STDERR_BASE64=$([Convert]::ToBase64String($StderrBytes))")
}

function Write-CreateNewAuthenticatedQ7 {
    param([Parameter(Mandatory = $true)][byte[]] $Bytes)
    [void] (Assert-Q7Payload $Bytes)
    if (Test-AnyPathEntry $RetrievedOutputPath) {
        Stop-Materializer "no-clobber retrieved-output collision: $RetrievedOutputPath"
    }
    $expectedSha256 = Get-Sha256Hex $Bytes
    $stream = [IO.File]::Open(
        $RetrievedOutputPath,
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

    [byte[]] $observed = Read-AuthenticatedFile $RetrievedOutputPath $Bytes.LongLength $expectedSha256
    Assert-ByteArraysEqual $Bytes $observed 'new retrieved Q7 staging file'
    [void] (Assert-Q7Payload $observed)
    $attributes = [IO.File]::GetAttributes($RetrievedOutputPath)
    [IO.File]::SetAttributes(
        $RetrievedOutputPath,
        ($attributes -bor [IO.FileAttributes]::ReadOnly)
    )
    Assert-ReadOnlyFile $RetrievedOutputPath
    [byte[]] $finalObserved = Read-AuthenticatedFile $RetrievedOutputPath $Bytes.LongLength $expectedSha256
    Assert-ByteArraysEqual $Bytes $finalObserved 'read-only retrieved Q7 staging file'
    [void] (Assert-Q7Payload $finalObserved)
    return [PSCustomObject]@{
        Path = $RetrievedOutputPath
        Bytes = $finalObserved.LongLength
        Sha256 = $expectedSha256
        ReadOnly = $true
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
    $startInfo.CreateNoWindow = $true

    $process = New-Object Diagnostics.Process
    $process.StartInfo = $startInfo
    $stdoutBuffer = New-Object IO.MemoryStream
    $stderrBuffer = New-Object IO.MemoryStream
    $stdoutTask = $null
    $stderrTask = $null
    [byte[]] $stdoutBytes = @()
    [byte[]] $stderrBytes = @()
    $writeError = $null
    $closeError = $null
    $waitError = $null
    $stdoutError = $null
    $stderrError = $null
    $exitCode = $null
    $confirmedBytes = 0L
    try {
        if (Test-AnyPathEntry $RetrievedOutputPath) {
            Stop-Materializer "retrieved-output collision before sole SSH start: $RetrievedOutputPath"
        }
        # Sole SSH start: no probe, retry, fallback, cleanup, or second call.
        if (-not $process.Start()) {
            Stop-Materializer 'the sole SSH process did not start'
        }
        # Start both asynchronous drains before sending any stdin bytes.
        try {
            $stdoutTask = $process.StandardOutput.BaseStream.CopyToAsync($stdoutBuffer)
        }
        catch {
            $stdoutError = "drain start: $($_.Exception.Message)"
        }
        try {
            $stderrTask = $process.StandardError.BaseStream.CopyToAsync($stderrBuffer)
        }
        catch {
            $stderrError = "drain start: $($_.Exception.Message)"
        }
        try {
            if ($null -eq $stdoutTask -or $null -eq $stderrTask) {
                $writeError = 'stdin withheld because both raw stream drains did not start'
            }
            else {
                $chunkBytes = 64 * 1024
                while ($confirmedBytes -lt $InputBytes.LongLength) {
                    $count = [Math]::Min($chunkBytes, $InputBytes.LongLength - $confirmedBytes)
                    $process.StandardInput.BaseStream.Write($InputBytes, $confirmedBytes, $count)
                    $confirmedBytes += $count
                }
                $process.StandardInput.BaseStream.Flush()
            }
        }
        catch {
            $writeError = $_.Exception.Message
        }
        finally {
            try {
                $process.StandardInput.Close()
            }
            catch {
                $closeError = $_.Exception.Message
            }
        }

        # Even after a stdin failure, close stdin, wait once, and drain both
        # streams before deciding the sole connection's outcome.
        try {
            $process.WaitForExit()
        }
        catch {
            $waitError = $_.Exception.Message
        }
        if ($null -ne $stdoutTask) {
            try {
                [void] $stdoutTask.GetAwaiter().GetResult()
            }
            catch {
                $stdoutError = "drain completion: $($_.Exception.Message)"
            }
        }
        if ($null -ne $stderrTask) {
            try {
                [void] $stderrTask.GetAwaiter().GetResult()
            }
            catch {
                $stderrError = "drain completion: $($_.Exception.Message)"
            }
        }
        try {
            if ($process.HasExited) {
                $exitCode = $process.ExitCode
            }
        }
        catch {
            if ($null -eq $waitError) {
                $waitError = $_.Exception.Message
            }
        }

        $stdoutBytes = $stdoutBuffer.ToArray()
        $stderrBytes = $stderrBuffer.ToArray()
        Publish-CapturedSshStreams $stdoutBytes $stderrBytes $InputBytes.LongLength $confirmedBytes

        $failures = New-Object Collections.Generic.List[string]
        if ($null -ne $writeError) { $failures.Add("stdin write: $writeError") }
        if ($null -ne $closeError) { $failures.Add("stdin close: $closeError") }
        if ($null -ne $waitError) { $failures.Add("process wait: $waitError") }
        if ($null -ne $stdoutError) { $failures.Add("stdout capture: $stdoutError") }
        if ($null -ne $stderrError) { $failures.Add("stderr capture: $stderrError") }
        if ($confirmedBytes -ne $InputBytes.LongLength) {
            $failures.Add("stdin confirmed bytes: $confirmedBytes/$($InputBytes.LongLength)")
        }
        if ($null -eq $exitCode) {
            $failures.Add('exit code unavailable')
        }
        elseif ($exitCode -ne 0) {
            $failures.Add("exit code: $exitCode")
        }
        if ($failures.Count -gt 0) {
            Stop-Materializer (
                'the sole SSH process failed after stream capture (' +
                ([String]::Join('; ', $failures.ToArray())) +
                '); state is preserved and no retry is attempted'
            )
        }
        try {
            [byte[]] $q7Bytes = Assert-SuccessfulRemoteOutput $stdoutBytes
        }
        catch {
            throw
        }
        return [PSCustomObject]@{
            StdoutBytes = $stdoutBytes
            StderrBytes = $stderrBytes
            Q7Bytes = $q7Bytes
            InputBytesTotal = $InputBytes.LongLength
            InputBytesConfirmed = $confirmedBytes
        }
    }
    finally {
        # Deliberately do not kill, retry, or clean up the sole connection;
        # disposal only releases the local Process wrapper.
        $process.Dispose()
        $stdoutBuffer.Dispose()
        $stderrBuffer.Dispose()
    }
}

if ($Mode -ceq 'HarnessDefinitions') {
    return
}

$expectedMaterializedBytes = Get-MaterializedBytes

switch ($Mode) {
    'Materialize' {
        if (Test-AnyPathEntry $RetrievedOutputPath) {
            Stop-Materializer "retrieved-output collision: $RetrievedOutputPath"
        }
        if (Test-AnyPathEntry $OutputPath) {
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
        if (Test-AnyPathEntry $RetrievedOutputPath) {
            Stop-Materializer "retrieved-output collision: $RetrievedOutputPath"
        }
        $identity = Assert-MaterializedFile $expectedMaterializedBytes
        Show-FrozenIdentityAndArgv $identity
        Write-Output 'RETRIEVED_OUTPUT_ABSENT=true'
        Write-Output 'SSH_EXECUTED=false'
    }
    'Launch' {
        if (Test-AnyPathEntry $RetrievedOutputPath) {
            Stop-Materializer "retrieved-output collision: $RetrievedOutputPath"
        }
        $identity = Assert-MaterializedFile $expectedMaterializedBytes
        Show-FrozenIdentityAndArgv $identity
        $captured = Invoke-SingleSsh $expectedMaterializedBytes
        $retrieved = Write-CreateNewAuthenticatedQ7 $captured.Q7Bytes
        Write-Output "RETRIEVED_Q7_PATH=$($retrieved.Path)"
        Write-Output "RETRIEVED_Q7_BYTES=$($retrieved.Bytes)"
        Write-Output "RETRIEVED_Q7_SHA256=$($retrieved.Sha256)"
        Write-Output "RETRIEVED_Q7_READONLY=$($retrieved.ReadOnly.ToString().ToLowerInvariant())"
        Write-Output 'SSH_EXECUTED=true'
        Write-Output 'SSH_INVOCATIONS=1'
        [Console]::Out.Write($Utf8Strict.GetString($captured.StdoutBytes))
    }
}
