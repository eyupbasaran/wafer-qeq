#Requires -Version 5.1

[CmdletBinding()]
param(
    [ValidateSet('Materialize', 'Audit', 'Launch', 'HarnessDefinitions')]
    [string] $Mode = 'Materialize'
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

# Q7 attempt-011 one-connection materializer v3. Materialize and Audit never
# start ssh. Only an explicit Launch can perform the one frozen connection.
$TemplateName = 'q7-attempt011-g14-one-connection-driver-v3.template.sh'
$PackageTarName = 'wafer-qeq-m4-q7-package-dcddfd803a2a-attempt-011-v5.tar'
$KnownHostsName = 'q7-attempt011-known-hosts-v1'
$OutputName = 'q7-attempt011-g14-one-connection-driver-v3.materialized-v3.sh'
$RetrievedOutputName = 'm4_sparse_multicast_run002_preactivation_v7.attempt-011.g14-retrieved-v1.json'

$TemplatePath = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot $TemplateName))
$PackageTarPath = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot $PackageTarName))
$KnownHostsPath = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot $KnownHostsName))
$OutputPath = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot $OutputName))
$RetrievedOutputPath = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot $RetrievedOutputName))

$TemplateBytesExpected = 165917L
$TemplateSha256Expected = '5b37278a986b312124be0f9f78839c26604ec9142d3cf2316aa990baf0969044'
$PackageTarBytesExpected = 4331520L
$PackageTarSha256Expected = '0ded8bd71a9ed93e6b404c7c347556fe2bcc7e651a5465baacbe9d19bde19a14'
$KnownHostsBytesExpected = 94L
$KnownHostsSha256Expected = '1b2480ab098d73b3d8c5729ca57f67d1fdc0c0e91cc16549be97b33661b77df2'
$KnownHostsLineExpected = '13.60.31.131 ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIJ5bcSVyYxaHP6WHqCk8mph+QzwZPh+N1j5HBSYHIzk5' + [string][char] 10
$IdentityBytesExpected = 1674L
$IdentitySha256Expected = '721239576fc543a7053ac5e227571a7a428ab59011b7658a4e8cec817456b3c3'
$MaterializedBytesExpected = 6017227L
$MaterializedSha256Expected = '88d715115c014ed339fba8c99f13c5b39f8c1f3c3388566de8428a8364cb2fd4'

$PackageMarker = '__Q7_G14_ATTEMPT011_PACKAGE_TAR_PAYLOAD__'
$PackageDelimiter = '__Q7_G14_ATTEMPT011_PACKAGE_TAR_BASE64__'
$PackagePayloadStartAnchor = "--keep-old-files --no-same-owner`n"
$DiagnosticFrameBegin = 'ATTEMPT011_DIAGNOSTIC_BEGIN'
$DiagnosticFrameEnd = 'ATTEMPT011_DIAGNOSTIC_END'
$CompletionFrameBegin = 'ATTEMPT011_DIAGNOSTIC_BRACKET_COMPLETE_BEGIN'
$CompletionFrameEnd = 'ATTEMPT011_DIAGNOSTIC_BRACKET_COMPLETE_END'
$FrameBegin = 'ATTEMPT011_Q7_PAYLOAD_BEGIN'
$FrameEnd = 'ATTEMPT011_Q7_PAYLOAD_END'
$SuccessMarker = 'ATTEMPT011_QUALIFICATION_COMPLETE'
$ExpectedGovernance = 'dcddfd803a2a4a79b2e5f34eba4057dc243fb36f'
$ExpectedGovernanceTree = '3880bea4697b3eee88aec33a632a01f5bc4544aa'
$ExpectedPriorGovernance = '4082134d8c6b6a0137ae0dfb898d2bf026eb7d5e'
$ExpectedPublicIpv4 = '13.60.31.131'
$ExpectedPrivateIpv4 = '172.31.47.234'
$ExpectedRemoteHostname = 'ip-172-31-47-234'
$ExpectedRemoteMachineIdBytes = 33L
$ExpectedRemoteMachineIdSha256 = 'b6d0813151d41a470e041e230e23b116bed3b452b88798b0fe7774c8b9acb968'
$ExpectedBundlePath = '/home/ubuntu/wafer-qeq-m4-g12-4082134d8c6b.bundle'
$ExpectedPrior007Scratch = '/home/ubuntu/wafer-qeq-m4-g10-9c920868-q4-attempt-007-scratch'
$ExpectedPrior008Package = '/home/ubuntu/wafer-qeq-m4-q7-package-4082134d8c6b-attempt-008'
$ExpectedPackagePath = '/home/ubuntu/wafer-qeq-m4-q7-package-dcddfd803a2a-attempt-011'
$ExpectedRoot = '/home/ubuntu/wafer-qeq-m4-g14-dcddfd803a2a-q7-attempt-011'
$ExpectedScratch = $ExpectedRoot + '-scratch'
$ExpectedEvidence = $ExpectedRoot + '/results/m4-run002-q7-preactivation-dcddfd803a2a-attempt-011'
$ExpectedHostEvidencePath = 'results/m4-run002-q7-preactivation-dcddfd803a2a-attempt-011/records/host-machine-identity.json'
$ExpectedControlPath = '/home/ubuntu/waferqeq-q7-unbound-control-dcddfd803a2a-attempt-011.txt'
$ExpectedPrior008Root = '/home/ubuntu/wafer-qeq-m4-g12-4082134d8c6b-q7-attempt-008'
$ExpectedPrior008Scratch = $ExpectedPrior008Root + '-scratch'
$ExpectedPrior008Evidence = $ExpectedPrior008Root + '/results/m4-run002-q7-preactivation-4082134d8c6b-attempt-008'
$ExpectedPrior008Control = '/home/ubuntu/waferqeq-q7-unbound-control-4082134d8c6b-attempt-008.txt'
$ExpectedPrior008Q7 = $ExpectedPrior008Root + '/provenance/qualifications/m4_sparse_multicast_run002_preactivation_v7.json'
$ExpectedFailed009Package = '/home/ubuntu/wafer-qeq-m4-q7-package-4082134d8c6b-attempt-009'
$ExpectedFailed009Root = '/home/ubuntu/wafer-qeq-m4-g12-4082134d8c6b-q7-attempt-009'
$ExpectedFailed009Scratch = $ExpectedFailed009Root + '-scratch'
$ExpectedFailed009Evidence = $ExpectedFailed009Root + '/results/m4-run002-q7-preactivation-4082134d8c6b-attempt-009'
$ExpectedFailed009Control = '/home/ubuntu/waferqeq-q7-unbound-control-4082134d8c6b-attempt-009.txt'
$ExpectedFailed009Q7 = $ExpectedFailed009Root + '/provenance/qualifications/m4_sparse_multicast_run002_preactivation_v7.json'
$ExpectedFailed009Run002Results = $ExpectedFailed009Root + '/results/m4-v2-run-002'
$ExpectedFailed009AbsenceDigest = '04bb4fcc3b8a6cd947b5e3b4be93cb78c437b72ba8c8603799d1c0e9eb234de1'
$ExpectedUnlaunched010Package = '/home/ubuntu/wafer-qeq-m4-q7-package-4082134d8c6b-attempt-010'
$ExpectedUnlaunched010Root = '/home/ubuntu/wafer-qeq-m4-g12-4082134d8c6b-q7-attempt-010'
$ExpectedUnlaunched010Scratch = $ExpectedUnlaunched010Root + '-scratch'
$ExpectedUnlaunched010Evidence = $ExpectedUnlaunched010Root + '/results/m4-run002-q7-preactivation-4082134d8c6b-attempt-010'
$ExpectedUnlaunched010Control = '/home/ubuntu/waferqeq-q7-unbound-control-4082134d8c6b-attempt-010.txt'
$ExpectedUnlaunched010Q7 = $ExpectedUnlaunched010Root + '/provenance/qualifications/m4_sparse_multicast_run002_preactivation_v7.json'
$ExpectedUnlaunched010Run002Results = $ExpectedUnlaunched010Root + '/results/m4-v2-run-002'
$ExpectedUnlaunched010AbsenceDigest = 'efc0231a7a22558db677da41d72136c6bf46c9859547925ac2e63f92c984d3a4'
$ExpectedSupersededG13Package = '/home/ubuntu/wafer-qeq-m4-q7-package-63b7b66052e0-attempt-011'
$ExpectedSupersededG13Root = '/home/ubuntu/wafer-qeq-m4-g13-63b7b66052e0-q7-attempt-011'
$ExpectedSupersededG13Scratch = $ExpectedSupersededG13Root + '-scratch'
$ExpectedSupersededG13Evidence = $ExpectedSupersededG13Root + '/results/m4-run002-q7-preactivation-63b7b66052e0-attempt-011'
$ExpectedSupersededG13Control = '/home/ubuntu/waferqeq-q7-unbound-control-63b7b66052e0-attempt-011.txt'
$ExpectedSupersededG13Q7 = $ExpectedSupersededG13Root + '/provenance/qualifications/m4_sparse_multicast_run002_preactivation_v7.json'
$ExpectedSupersededG13Run002Results = $ExpectedSupersededG13Root + '/results/m4-v2-run-002'
$ExpectedSupersededG13AbsenceDigest = '47398bfa9bc8bb86499afc78a199a99f9ff385575d81f82bf68986283db9a5c5'
$ExpectedRun002Claim = '/home/ubuntu/.waferqeq-m4-v2-run-002.claim'
$ExpectedClaimBoundary = 'Compiler-free qualification of repaired run-002 governance only; no CSL compile, simulator/runtime execution, timing, chemistry outcome, performance result, or physical WSE-3 observation.'
$Utf8Strict = New-Object Text.UTF8Encoding($false, $true)

$SshPath = 'C:\Windows\System32\OpenSSH\ssh.exe'
$IdentityPath = 'C:\Users\eyupa\Desktop\crbrs.pem'
$RemoteTarget = 'ubuntu@13.60.31.131'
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
    '-o', 'ConnectTimeout=15',
    '-o', ('UserKnownHostsFile="' + $KnownHostsSshPath + '"'),
    '-o', 'GlobalKnownHostsFile=NUL',
    '-o', 'StrictHostKeyChecking=yes',
    '-o', 'HostKeyAlgorithms=ssh-ed25519',
    '-o', 'HostKeyAlias=13.60.31.131',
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
    throw "ATTEMPT011_MATERIALIZER_ERROR: $Message"
}

if ($RemoteTarget -cne ('ubuntu@' + $ExpectedPublicIpv4)) {
    Stop-Materializer 'public endpoint and remote target are not concordant'
}
if (('ip-' + $ExpectedPrivateIpv4.Replace('.', '-')) -cne $ExpectedRemoteHostname) {
    Stop-Materializer 'private IPv4 and remote hostname are not concordant'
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

function Assert-LocalLaunchUtc {
    param([Parameter(Mandatory = $true)][DateTime] $Utc)
    if ($Utc.Kind -ne [DateTimeKind]::Utc) {
        Stop-Materializer 'local launch time is not explicitly UTC'
    }
    $windowStart = [DateTime]::new(2026, 9, 2, 0, 0, 0, [DateTimeKind]::Utc)
    $windowEnd = [DateTime]::new(2026, 9, 5, 0, 0, 0, [DateTimeKind]::Utc)
    if ($Utc -lt $windowStart -or $Utc -ge $windowEnd) {
        Stop-Materializer 'local UTC is outside the frozen Sep 2-4 launch window'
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
    Assert-FrozenIdentityContract 'known-hosts' $KnownHostsBytesExpected $KnownHostsSha256Expected
    Assert-FrozenIdentityContract 'materialized script' $MaterializedBytesExpected $MaterializedSha256Expected
    $templateBytes = Read-AuthenticatedFile $TemplatePath $TemplateBytesExpected $TemplateSha256Expected
    $packageTarBytes = Read-AuthenticatedFile $PackageTarPath $PackageTarBytesExpected $PackageTarSha256Expected
    [void] (Read-AuthenticatedFile $KnownHostsPath $KnownHostsBytesExpected $KnownHostsSha256Expected)
    Assert-ReadOnlyFile $TemplatePath
    Assert-ReadOnlyFile $PackageTarPath
    Assert-ReadOnlyFile $KnownHostsPath

    $templateText = $Utf8Strict.GetString($templateBytes)
    if ($templateText.Contains("`0") -or $templateText.Contains("`r")) {
        Stop-Materializer 'template is not NUL-free, LF-only UTF-8'
    }
    if (-not $templateText.EndsWith("`n", [StringComparison]::Ordinal)) {
        Stop-Materializer 'template lacks its final LF'
    }
    Assert-TextExactlyOnce $templateText $PackageMarker 'package payload marker'

    $materializedText = $templateText.Replace(
        $PackageMarker,
        (ConvertTo-GnuBase64Payload $packageTarBytes)
    )
    if ($materializedText.Contains($PackageMarker)) {
        Stop-Materializer 'a payload marker survived materialization'
    }
    if ($materializedText.Contains("`0") -or $materializedText.Contains("`r")) {
        Stop-Materializer 'materialized script is not NUL-free, LF-only UTF-8'
    }
    if (-not $materializedText.EndsWith("`n", [StringComparison]::Ordinal)) {
        Stop-Materializer 'materialized script lacks its final LF'
    }

    [void] (Get-ReverseDecodedHeredoc $materializedText $PackageDelimiter $PackagePayloadStartAnchor $packageTarBytes 'package')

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

function ConvertFrom-CanonicalAsciiJsonPayload {
    param(
        [Parameter(Mandatory = $true)][byte[]] $Bytes,
        [Parameter(Mandatory = $true)][long] $MaximumBytes,
        [Parameter(Mandatory = $true)][string] $Label
    )
    if ($Bytes.LongLength -lt 1 -or $Bytes.LongLength -gt $MaximumBytes) {
        Stop-Materializer "$Label byte length is outside the frozen safe bound"
    }
    $lfCount = 0
    foreach ($value in $Bytes) {
        if ($value -eq 0 -or $value -eq 13 -or $value -gt 127) {
            Stop-Materializer "$Label is not NUL-free, CR-free canonical ASCII"
        }
        if ($value -eq 10) {
            $lfCount++
        }
    }
    if ($Bytes[$Bytes.Length - 1] -ne 10 -or $lfCount -ne 1) {
        Stop-Materializer "$Label is not compact JSON plus exactly one final LF"
    }
    try {
        $text = $Utf8Strict.GetString($Bytes)
    }
    catch {
        Stop-Materializer "$Label is not strict UTF-8: $($_.Exception.Message)"
    }
    try {
        Add-Type -AssemblyName System.Web.Extensions
        $serializer = New-Object Web.Script.Serialization.JavaScriptSerializer
        $serializer.MaxJsonLength = [int] $MaximumBytes
        $serializer.RecursionLimit = 256
        $record = $serializer.DeserializeObject($text)
    }
    catch {
        Stop-Materializer "$Label JSON parse failed: $($_.Exception.Message)"
    }
    if ($record -isnot [Collections.IDictionary]) {
        Stop-Materializer "$Label top level is not an object"
    }
    Assert-CanonicalJsonTree $record $Label
    try {
        $rendered = $serializer.Serialize($record)
    }
    catch {
        Stop-Materializer "$Label JSON re-render failed: $($_.Exception.Message)"
    }
    $rendered = $rendered.Replace('\u003e', '>').Replace('\u003c', '<')
    $rendered = $rendered.Replace('\u0026', '&')
    $rendered = $rendered.Replace('\u0027', [string][char] 39)
    if (($rendered + [string][char] 10) -cne $text) {
        Stop-Materializer "$Label is not exact canonical sorted JSON plus LF"
    }
    return $record
}

function Get-CanonicalJsonBytes {
    param(
        [Parameter(Mandatory = $true)] $Value,
        [Parameter(Mandatory = $true)][bool] $AppendLf
    )
    Add-Type -AssemblyName System.Web.Extensions
    $serializer = New-Object Web.Script.Serialization.JavaScriptSerializer
    $serializer.MaxJsonLength = 8000000
    $serializer.RecursionLimit = 256
    $rendered = $serializer.Serialize($Value)
    $rendered = $rendered.Replace('\u003e', '>').Replace('\u003c', '<')
    $rendered = $rendered.Replace('\u0026', '&')
    $rendered = $rendered.Replace('\u0027', [string][char] 39)
    if ($AppendLf) {
        $rendered += [string][char] 10
    }
    return ,$Utf8Strict.GetBytes($rendered)
}

function Assert-IntegerValue {
    param(
        [Parameter(Mandatory = $true)] $Value,
        [Parameter(Mandatory = $true)][long] $Minimum,
        [Parameter(Mandatory = $true)][long] $Maximum,
        [Parameter(Mandatory = $true)][string] $Label
    )
    if (
        $Value -is [bool] -or
        ($Value -isnot [int] -and $Value -isnot [long]) -or
        [long] $Value -lt $Minimum -or
        [long] $Value -gt $Maximum
    ) {
        Stop-Materializer "$Label is not an integer in the frozen range"
    }
}

function Assert-TypedBoolean {
    param(
        [Parameter(Mandatory = $true)] $Value,
        [Parameter(Mandatory = $true)][bool] $Expected,
        [Parameter(Mandatory = $true)][string] $Label
    )
    if ($Value -isnot [bool] -or $Value -ne $Expected) {
        Stop-Materializer "$Label is not typed $($Expected.ToString().ToLowerInvariant())"
    }
}

function Assert-LowerSha256 {
    param(
        [Parameter(Mandatory = $true)] $Value,
        [Parameter(Mandatory = $true)][string] $Label
    )
    if ($Value -isnot [string] -or $Value -cnotmatch '^[0-9a-f]{64}$') {
        Stop-Materializer "$Label is not a lowercase SHA-256"
    }
}

function Assert-ExactString {
    param(
        [Parameter(Mandatory = $true)] $Value,
        [Parameter(Mandatory = $true)][string] $Expected,
        [Parameter(Mandatory = $true)][string] $Label
    )
    if ($Value -isnot [string] -or $Value -cne $Expected) {
        Stop-Materializer "$Label is not the exact frozen string"
    }
}

function ConvertFrom-CanonicalFramePayload {
    param(
        [Parameter(Mandatory = $true)][string] $BytesLine,
        [Parameter(Mandatory = $true)][string] $Sha256Line,
        [Parameter(Mandatory = $true)][string] $Base64Line,
        [Parameter(Mandatory = $true)][string] $Prefix,
        [Parameter(Mandatory = $true)][long] $MaximumBytes,
        [Parameter(Mandatory = $true)][string] $Label
    )
    if ($BytesLine -cnotmatch ('^' + [regex]::Escape($Prefix) + '_BYTES=([1-9][0-9]*)$')) {
        Stop-Materializer "$Label byte declaration is not canonical"
    }
    try {
        $declaredBytes = [long]::Parse(
            $Matches[1],
            [Globalization.NumberStyles]::None,
            [Globalization.CultureInfo]::InvariantCulture
        )
    }
    catch {
        Stop-Materializer "$Label byte declaration cannot be parsed"
    }
    if ($declaredBytes -gt $MaximumBytes) {
        Stop-Materializer "$Label byte declaration exceeds the frozen safe bound"
    }
    if ($Sha256Line -cnotmatch ('^' + [regex]::Escape($Prefix) + '_SHA256=([0-9a-f]{64})$')) {
        Stop-Materializer "$Label SHA-256 declaration is not canonical"
    }
    $declaredSha256 = $Matches[1]
    $base64Prefix = $Prefix + '_BASE64='
    if (-not $Base64Line.StartsWith($base64Prefix, [StringComparison]::Ordinal)) {
        Stop-Materializer "$Label base64 declaration is absent"
    }
    $encoded = $Base64Line.Substring($base64Prefix.Length)
    if ($encoded.Length -lt 4 -or ($encoded.Length % 4) -ne 0) {
        Stop-Materializer "$Label base64 length is not canonical"
    }
    try {
        [byte[]] $decoded = [Convert]::FromBase64String($encoded)
    }
    catch {
        Stop-Materializer "$Label base64 is malformed: $($_.Exception.Message)"
    }
    if ([Convert]::ToBase64String($decoded) -cne $encoded) {
        Stop-Materializer "$Label base64 is not canonical RFC4648 encoding"
    }
    if ($decoded.LongLength -ne $declaredBytes) {
        Stop-Materializer "$Label decoded byte length differs from the declaration"
    }
    if ((Get-Sha256Hex $decoded) -cne $declaredSha256) {
        Stop-Materializer "$Label decoded SHA-256 differs from the declaration"
    }
    return [PSCustomObject]@{
        Bytes = $decoded
        Sha256 = $declaredSha256
    }
}

function Assert-DiagnosticManifest {
    param(
        [Parameter(Mandatory = $true)] $Manifest,
        [Parameter(Mandatory = $true)][string[]] $ExpectedPaths,
        [Parameter(Mandatory = $true)][ValidateSet('Package008', 'Prior007Scratch')][string] $Kind,
        [Parameter(Mandatory = $true)][string] $Label
    )
    if (
        $Manifest -is [string] -or
        $Manifest -is [Collections.IDictionary] -or
        $Manifest -isnot [Collections.IEnumerable]
    ) {
        Stop-Materializer "$Label is not an array"
    }
    [object[]] $entries = @($Manifest)
    if ($entries.Length -ne $ExpectedPaths.Length) {
        Stop-Materializer "$Label cardinality differs"
    }
    for ($index = 0; $index -lt $entries.Length; $index++) {
        $entry = $entries[$index]
        if ($entry -isnot [Collections.IDictionary]) {
            Stop-Materializer "$Label entry $index is not an object"
        }
        $relativePath = $ExpectedPaths[$index]
        Assert-ExactString $entry['relative_path'] $relativePath "$Label path order at index $index"
        $isDirectory = $Kind -ceq 'Prior007Scratch' -and $relativePath -ceq 'logs'
        $commonKeys = @(
            'ctime_ns',
            'device_inode',
            'gid',
            'mode',
            'mtime_ns',
            'nlink',
            'relative_path',
            'size',
            'type',
            'uid'
        )
        if ($isDirectory) {
            Assert-ExactKeySet $entry $commonKeys "$Label.$relativePath"
            Assert-ExactString $entry['type'] 'directory' "$Label.$relativePath.type"
            Assert-ExactString $entry['mode'] '0700' "$Label.$relativePath.mode"
            Assert-IntegerValue $entry['nlink'] 2 ([long]::MaxValue) "$Label.$relativePath.nlink"
        }
        else {
            Assert-ExactKeySet $entry ($commonKeys + 'sha256') "$Label.$relativePath"
            Assert-ExactString $entry['type'] 'regular' "$Label.$relativePath.type"
            $expectedMode = if ($Kind -ceq 'Package008') { '0400' } else { '0600' }
            Assert-ExactString $entry['mode'] $expectedMode "$Label.$relativePath.mode"
            Assert-IntegerValue $entry['nlink'] 1 1 "$Label.$relativePath.nlink"
            Assert-LowerSha256 $entry['sha256'] "$Label.$relativePath.sha256"
        }
        Assert-IntegerValue $entry['uid'] 0 ([long]::MaxValue) "$Label.$relativePath.uid"
        Assert-IntegerValue $entry['gid'] 0 ([long]::MaxValue) "$Label.$relativePath.gid"
        Assert-IntegerValue $entry['size'] 0 8000000 "$Label.$relativePath.size"
        if ($entry['device_inode'] -isnot [string] -or $entry['device_inode'] -cnotmatch '^[0-9]+:[1-9][0-9]*$') {
            Stop-Materializer "$Label device:inode is malformed: $relativePath"
        }
        foreach ($field in @('mtime_ns', 'ctime_ns')) {
            if ($entry[$field] -isnot [string] -or $entry[$field] -cnotmatch '^[1-9][0-9]*$') {
                Stop-Materializer "$Label timestamp is malformed: $relativePath.$field"
            }
        }
    }
}

function Assert-Prior007PostBuilderSemanticRecord {
    param(
        [Parameter(Mandatory = $true)][Collections.IDictionary] $Record,
        [Parameter(Mandatory = $true)][Collections.IDictionary] $ManifestEntry
    )
    Assert-ExactKeySet $Record @('observation', 'scope') 'prior007 post-builder record'
    Assert-ExactString $Record['scope'] 'post-Q4-builder retained host closure; outside the Q4 record' 'prior007 post-builder scope'
    $observation = $Record['observation']
    if ($observation -isnot [Collections.IDictionary]) {
        Stop-Materializer 'prior007 post-builder observation is not an object'
    }
    Assert-ExactKeySet $observation @(
        'observation_scope',
        'observed_date_utc',
        'run001_claim',
        'run002_claim',
        'run002_results_root'
    ) 'prior007 post-builder observation'
    if (
        $observation['observed_date_utc'] -isnot [string] -or
        $observation['observed_date_utc'] -cnotmatch '^2026-08-(?:1[7-9]|2[0-9]|3[01])T(?:[01][0-9]|2[0-3]):[0-5][0-9]:[0-5][0-9]Z$'
    ) {
        Stop-Materializer 'prior007 post-builder observation UTC differs'
    }
    Assert-ExactString $observation['observation_scope'] (
        'Read-only point-in-time filesystem observation on the authorized host; ' +
        'not a global or future-state proof.'
    ) 'prior007 post-builder observation scope'
    $run001 = $observation['run001_claim']
    if ($run001 -isnot [Collections.IDictionary]) {
        Stop-Materializer 'prior007 run001 claim ledger is not an object'
    }
    Assert-ExactKeySet $run001 @('members', 'mode', 'path', 'present', 'symlink') 'prior007 run001 claim'
    Assert-ExactString $run001['mode'] '0500' 'prior007 run001 claim mode'
    Assert-ExactString $run001['path'] '/home/ubuntu/.waferqeq-m4-v2-run-001.claim' 'prior007 run001 claim path'
    Assert-TypedBoolean $run001['present'] $true 'prior007 run001 present'
    Assert-TypedBoolean $run001['symlink'] $false 'prior007 run001 symlink'
    [object[]] $members = @($run001['members'])
    $expectedMembers = @(
        [ordered]@{
            bytes = 2653L
            mode = '0400'
            name = 'activation-gate-initial.json'
            sha256 = '3e658c34489750a19863b3ab23cb954361eaad04b230f99f24e8e2f20a727992'
        },
        [ordered]@{
            bytes = 196L
            mode = '0400'
            name = 'claim.txt'
            sha256 = '6e05d336f8408dded17182d38b6287953a559347db5893e0accdbc4cd3e45346'
        }
    )
    if ($members.Length -ne $expectedMembers.Length) {
        Stop-Materializer 'prior007 run001 claim member count differs'
    }
    for ($index = 0; $index -lt $members.Length; $index++) {
        $member = $members[$index]
        $expected = $expectedMembers[$index]
        if ($member -isnot [Collections.IDictionary]) {
            Stop-Materializer "prior007 run001 member $index is not an object"
        }
        Assert-ExactKeySet $member @('bytes', 'mode', 'name', 'sha256', 'symlink', 'type') "prior007 run001 member $index"
        Assert-IntegerValue $member['bytes'] $expected['bytes'] $expected['bytes'] "prior007 run001 member $index bytes"
        Assert-TypedBoolean $member['symlink'] $false "prior007 run001 member $index symlink"
        Assert-ExactString $member['mode'] $expected['mode'] "prior007 run001 member $index mode"
        Assert-ExactString $member['name'] $expected['name'] "prior007 run001 member $index name"
        Assert-ExactString $member['sha256'] $expected['sha256'] "prior007 run001 member $index sha256"
        Assert-ExactString $member['type'] 'regular' "prior007 run001 member $index type"
    }
    foreach ($specification in @(
        @('run002_claim', '/home/ubuntu/.waferqeq-m4-v2-run-002.claim'),
        @('run002_results_root', 'results/m4-v2-run-002')
    )) {
        $name = $specification[0]
        $expectedPath = $specification[1]
        $value = $observation[$name]
        if ($value -isnot [Collections.IDictionary]) {
            Stop-Materializer "prior007 $name is not an object"
        }
        Assert-ExactKeySet $value @('exists', 'path', 'symlink') "prior007 $name"
        Assert-TypedBoolean $value['exists'] $false "prior007 $name exists"
        Assert-TypedBoolean $value['symlink'] $false "prior007 $name symlink"
        Assert-ExactString $value['path'] $expectedPath "prior007 $name path"
    }
    # The retained attempt-007 file was produced by two shell printf calls. Its
    # byte order is historical producer order, not recursive key sort order.
    # The diagnostic JSON is itself canonical/sorted, so reconstruct the
    # producer-ordered bytes explicitly before binding them to the manifest.
    $producerOrderedRecord = [ordered]@{
        observation = [ordered]@{
            observed_date_utc = $observation['observed_date_utc']
            observation_scope = $observation['observation_scope']
            run001_claim = [ordered]@{
                members = @(
                    foreach ($member in $members) {
                        [ordered]@{
                            bytes = [long] $member['bytes']
                            mode = [string] $member['mode']
                            name = [string] $member['name']
                            sha256 = [string] $member['sha256']
                            symlink = [bool] $member['symlink']
                            type = [string] $member['type']
                        }
                    }
                )
                mode = [string] $run001['mode']
                path = [string] $run001['path']
                present = [bool] $run001['present']
                symlink = [bool] $run001['symlink']
            }
            run002_claim = [ordered]@{
                exists = [bool] $observation['run002_claim']['exists']
                path = [string] $observation['run002_claim']['path']
                symlink = [bool] $observation['run002_claim']['symlink']
            }
            run002_results_root = [ordered]@{
                exists = [bool] $observation['run002_results_root']['exists']
                path = [string] $observation['run002_results_root']['path']
                symlink = [bool] $observation['run002_results_root']['symlink']
            }
        }
        scope = [string] $Record['scope']
    }
    [byte[]] $producerOrderedBytes = Get-CanonicalJsonBytes $producerOrderedRecord $true
    if ($producerOrderedBytes.LongLength -ne 905L) {
        Stop-Materializer 'prior007 post-builder producer-ordered byte length differs'
    }
    if (
        $ManifestEntry['size'] -ne $producerOrderedBytes.LongLength -or
        $ManifestEntry['sha256'] -cne (Get-Sha256Hex $producerOrderedBytes)
    ) {
        Stop-Materializer 'prior007 post-builder producer-ordered record does not match its manifest bytes'
    }
}

function Assert-PrewriteDiagnosticPayload {
    param(
        [Parameter(Mandatory = $true)][byte[]] $Bytes,
        [Parameter(Mandatory = $true)][string] $DeclaredBoundedStateSha256
    )
    $record = ConvertFrom-CanonicalAsciiJsonPayload $Bytes 8000000L 'prewrite diagnostic'
    Assert-ExactKeySet $record @(
        'authority',
        'diagnostic',
        'governance',
        'observation_scope',
        'observed_date_utc',
        'schema',
        'status',
        'version'
    ) 'prewrite diagnostic top level'
    Assert-ExactString $record['schema'] 'waferqeq.m4-run002-q7-attempt011-integrated-readonly-prewrite.v1' 'prewrite diagnostic schema'
    Assert-ExactString $record['status'] 'prewrite-preserved-failure-state-authenticated' 'prewrite diagnostic status'
    Assert-IntegerValue $record['version'] 1 1 'prewrite diagnostic version'
    if (
        $record['observed_date_utc'] -isnot [string] -or
        $record['observed_date_utc'] -cnotmatch '^2026-09-(?:0[2-4])T(?:[01][0-9]|2[0-3]):[0-5][0-9]:[0-5][0-9]Z$'
    ) {
        Stop-Materializer 'prewrite diagnostic observation UTC differs'
    }
    Assert-ExactString $record['observation_scope'] (
        'Point-in-time read-only authentication of the bounded preserved attempt-007 ' +
        'and attempt-008 state, failed attempt-009 namespace absences, unlaunched ' +
        'attempt-010 namespace absences, superseded G13 attempt-011 namespace absences, ' +
        'and fresh G14 attempt-011 namespace absences; not a qualification, scientific, execution, ' +
        'timing, or future-state proof.'
    ) 'prewrite diagnostic observation scope'

    $authority = $record['authority']
    if ($authority -isnot [Collections.IDictionary]) {
        Stop-Materializer 'prewrite diagnostic authority is not an object'
    }
    $authorityKeys = @(
        'compiler_authorized',
        'physical_wse3_execution_authorized',
        'retained_timing_authorized',
        'run002_claim_authorized',
        'simulator_or_runtime_authorized'
    )
    Assert-ExactKeySet $authority $authorityKeys 'prewrite diagnostic authority'
    foreach ($key in $authorityKeys) {
        Assert-TypedBoolean $authority[$key] $false "prewrite diagnostic authority.$key"
    }
    $governance = $record['governance']
    if ($governance -isnot [Collections.IDictionary]) {
        Stop-Materializer 'prewrite diagnostic governance is not an object'
    }
    Assert-ExactKeySet $governance @('commit', 'tree') 'prewrite diagnostic governance'
    Assert-ExactString $governance['commit'] $ExpectedGovernance 'prewrite diagnostic governance commit'
    Assert-ExactString $governance['tree'] $ExpectedGovernanceTree 'prewrite diagnostic governance tree'

    $diagnostic = $record['diagnostic']
    if ($diagnostic -isnot [Collections.IDictionary]) {
        Stop-Materializer 'prewrite diagnostic ledger is not an object'
    }
    Assert-ExactKeySet $diagnostic @(
        'attempt008_broader_state_digest',
        'attempt008_broader_state_digest_only',
        'attempt011_namespace_write_performed_before_observation',
        'bounded_state_basis_sha256',
        'bounded_namespace_absences',
        'failed_attempt009_absence_digest',
        'failed_attempt009_absences_only',
        'g12_bundle',
        'historical_hash_baseline_matched',
        'package008_manifest',
        'package008_manifest_complete',
        'package008_manifest_sha256',
        'postqualification_bracket_pending',
        'prior007_broader_state_digest',
        'prior007_broader_state_digest_only',
        'prior007_post_builder_semantic_record',
        'prior007_scratch_manifest',
        'prior007_scratch_manifest_complete',
        'prior007_scratch_manifest_sha256',
        'process_census',
        'scoped_inventory_deltas_excluded_at_observation',
        'superseded_g13_attempt011_absence_digest',
        'superseded_g13_attempt011_absences',
        'superseded_g13_attempt011_absences_only',
        'unlaunched_attempt010_absence_digest',
        'unlaunched_attempt010_absences',
        'unlaunched_attempt010_absences_only',
        'unscoped_remote_inventory_deltas_excluded'
    ) 'prewrite diagnostic ledger'
    foreach ($field in @(
        'attempt008_broader_state_digest_only',
        'failed_attempt009_absences_only',
        'package008_manifest_complete',
        'postqualification_bracket_pending',
        'prior007_broader_state_digest_only',
        'prior007_scratch_manifest_complete',
        'scoped_inventory_deltas_excluded_at_observation',
        'superseded_g13_attempt011_absences_only',
        'unlaunched_attempt010_absences_only'
    )) {
        Assert-TypedBoolean $diagnostic[$field] $true "prewrite diagnostic.$field"
    }
    foreach ($field in @(
        'attempt011_namespace_write_performed_before_observation',
        'historical_hash_baseline_matched',
        'unscoped_remote_inventory_deltas_excluded'
    )) {
        Assert-TypedBoolean $diagnostic[$field] $false "prewrite diagnostic.$field"
    }
    foreach ($field in @(
        'attempt008_broader_state_digest',
        'bounded_state_basis_sha256',
        'failed_attempt009_absence_digest',
        'package008_manifest_sha256',
        'prior007_broader_state_digest',
        'prior007_scratch_manifest_sha256',
        'superseded_g13_attempt011_absence_digest',
        'unlaunched_attempt010_absence_digest'
    )) {
        Assert-LowerSha256 $diagnostic[$field] "prewrite diagnostic.$field"
    }
    Assert-ExactString $diagnostic['bounded_state_basis_sha256'] $DeclaredBoundedStateSha256 'prewrite diagnostic bounded-state declaration'
    Assert-ExactString `
        $diagnostic['failed_attempt009_absence_digest'] `
        $ExpectedFailed009AbsenceDigest `
        'prewrite diagnostic failed-attempt009 absence digest'
    Assert-ExactString $diagnostic['unlaunched_attempt010_absence_digest'] $ExpectedUnlaunched010AbsenceDigest 'prewrite diagnostic unlaunched-attempt010 absence digest'
    Assert-ExactString $diagnostic['superseded_g13_attempt011_absence_digest'] $ExpectedSupersededG13AbsenceDigest 'prewrite diagnostic superseded-G13-attempt011 absence digest'

    $scratchPaths = @(
        'logs',
        'logs/bundle-verify.exit-status',
        'logs/bundle-verify.stderr',
        'logs/bundle-verify.stdout',
        'logs/clone.exit-status',
        'logs/clone.stderr',
        'logs/clone.stdout',
        'post-builder-one-shot-state.json'
    )
    $packagePaths = @(
        'm4-run002-q7-build-4082134d8c6b-v1.py',
        'm4-run002-q7-qualify-4082134d8c6b-attempt-008-v1.sh',
        'm4_run002_q4_attempt002_mount_probe_failure_closure_v1.json',
        'm4_run002_q4_attempt003_attempt002_replay_failure_closure_v1.json',
        'm4_run002_q4_attempt004_contained_home_mount_failure_closure_v1.json',
        'm4_run002_q4_attempt005_run001_replay_failure_closure_v1.json',
        'm4_run002_q4_attempt006_container_machine_id_failure_closure_v1.json',
        'verify_m4_run002_q4_attempt002_mount_probe_failure_closure_v2.py',
        'verify_m4_run002_q4_attempt003_attempt002_replay_failure_closure.py',
        'verify_m4_run002_q4_attempt004_contained_home_mount_failure_closure.py',
        'verify_m4_run002_q4_attempt005_run001_replay_failure_closure.py',
        'verify_m4_run002_q4_attempt006_container_machine_id_failure_closure.py'
    )
    Assert-DiagnosticManifest $diagnostic['prior007_scratch_manifest'] $scratchPaths 'Prior007Scratch' 'prior007 scratch manifest'
    Assert-DiagnosticManifest $diagnostic['package008_manifest'] $packagePaths 'Package008' 'package008 manifest'
    [object[]] $scratchEntries = @($diagnostic['prior007_scratch_manifest'])
    [object[]] $packageEntries = @($diagnostic['package008_manifest'])

    $packageIdentity = @{
        'm4-run002-q7-build-4082134d8c6b-v1.py' = @(113869L, 'b4efa4d299e6df96566b6924bcf2a8e1b13c977ecc4fc71aeb5600681bdfe6de')
        'm4-run002-q7-qualify-4082134d8c6b-attempt-008-v1.sh' = @(166440L, 'b957a8bf3ecddedb813ab31115b5b310dce7bc12ccfcccf7b87321fc4002f464')
        'm4_run002_q4_attempt002_mount_probe_failure_closure_v1.json' = @(26816L, '133b79012db7a67cc9118337514c05444961d5c63a802bc6c1077d0502e7df48')
        'm4_run002_q4_attempt003_attempt002_replay_failure_closure_v1.json' = @(17802L, '68a662e76457df255cc0ebf2f5f761c27dbf304711c2cb37f62a0f09b97384c1')
        'm4_run002_q4_attempt004_contained_home_mount_failure_closure_v1.json' = @(18933L, '53f01c0565a31714b21fa8fae3fd415a4940901dd62b46fe85f0e5d7e1e00e6b')
        'm4_run002_q4_attempt005_run001_replay_failure_closure_v1.json' = @(29339L, 'e3e0e1c3fb46c293423f1dac8377cefa0958c5b1adf49b2e403c69f42126c46a')
        'm4_run002_q4_attempt006_container_machine_id_failure_closure_v1.json' = @(14582L, '38c94bed7c5fe08464426f890221ba4a1192f060e5d7e4bc0de64a2515148ea8')
        'verify_m4_run002_q4_attempt002_mount_probe_failure_closure_v2.py' = @(6400L, '086d88fb328075555ad6a1d5d74eae32b52eac00ab41838e6ec574e4c172862e')
        'verify_m4_run002_q4_attempt003_attempt002_replay_failure_closure.py' = @(16408L, '095b3accb0349af21a92e7c1886809eee9ce433cf777656499727e37246c0cc0')
        'verify_m4_run002_q4_attempt004_contained_home_mount_failure_closure.py' = @(21189L, '8ebd64521cf12f3a93af8d06e1a691b1ad81453013109d17d83ab01bab0f92c9')
        'verify_m4_run002_q4_attempt005_run001_replay_failure_closure.py' = @(32906L, '04fab6f5cc03d04d902def995adaa6d5341b8f3b38e4b6ad049cd9f2f13539b3')
        'verify_m4_run002_q4_attempt006_container_machine_id_failure_closure.py' = @(26620L, '416cda26dd181ce772a11269ea6d8a5fee0e083766e6f25875acf9b8bbd9bd10')
    }
    foreach ($entry in $packageEntries) {
        $expected = $packageIdentity[[string] $entry['relative_path']]
        if ($null -eq $expected -or $entry['size'] -ne $expected[0] -or $entry['sha256'] -cne $expected[1]) {
            Stop-Materializer "package008 manifest identity differs: $($entry['relative_path'])"
        }
    }
    foreach ($fixedName in @('logs/bundle-verify.exit-status', 'logs/clone.exit-status')) {
        $entry = @($scratchEntries | Where-Object { $_['relative_path'] -ceq $fixedName })
        if (
            $entry.Count -ne 1 -or
            $entry[0]['size'] -ne 2L -or
            $entry[0]['sha256'] -cne '9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa'
        ) {
            Stop-Materializer "prior007 fixed scratch identity differs: $fixedName"
        }
    }
    $remoteUid = $packageEntries[0]['uid']
    $remoteGid = $packageEntries[0]['gid']
    foreach ($entry in @($packageEntries + $scratchEntries)) {
        if ($entry['uid'] -ne $remoteUid -or $entry['gid'] -ne $remoteGid) {
            Stop-Materializer 'diagnostic manifest owner identity is inconsistent'
        }
    }
    [byte[]] $packageManifestBytes = Get-CanonicalJsonBytes -Value $packageEntries -AppendLf $false
    [byte[]] $scratchManifestBytes = Get-CanonicalJsonBytes -Value $scratchEntries -AppendLf $false
    if ((Get-Sha256Hex $packageManifestBytes) -cne $diagnostic['package008_manifest_sha256']) {
        Stop-Materializer 'package008 manifest SHA-256 differs'
    }
    if ((Get-Sha256Hex $scratchManifestBytes) -cne $diagnostic['prior007_scratch_manifest_sha256']) {
        Stop-Materializer 'prior007 scratch manifest SHA-256 differs'
    }

    $postBuilder = $diagnostic['prior007_post_builder_semantic_record']
    if ($postBuilder -isnot [Collections.IDictionary]) {
        Stop-Materializer 'prior007 post-builder semantic record is not an object'
    }
    $postEntry = @($scratchEntries | Where-Object { $_['relative_path'] -ceq 'post-builder-one-shot-state.json' })
    if ($postEntry.Count -ne 1) {
        Stop-Materializer 'prior007 post-builder manifest entry cardinality differs'
    }
    Assert-Prior007PostBuilderSemanticRecord $postBuilder $postEntry[0]

    $bundle = $diagnostic['g12_bundle']
    if ($bundle -isnot [Collections.IDictionary]) {
        Stop-Materializer 'diagnostic G12 bundle is not an object'
    }
    Assert-ExactKeySet $bundle @(
        'complete_history_verified',
        'ctime_ns',
        'device_inode',
        'gid',
        'mode',
        'mtime_ns',
        'nlink',
        'path',
        'sha256',
        'size',
        'sole_ref_commit',
        'sole_ref_name',
        'type',
        'uid'
    ) 'diagnostic G12 bundle'
    Assert-TypedBoolean $bundle['complete_history_verified'] $true 'diagnostic G12 complete-history flag'
    Assert-IntegerValue $bundle['uid'] 0 ([long]::MaxValue) 'diagnostic G12 uid'
    Assert-IntegerValue $bundle['gid'] 0 ([long]::MaxValue) 'diagnostic G12 gid'
    Assert-IntegerValue $bundle['nlink'] 1 1 'diagnostic G12 nlink'
    Assert-IntegerValue $bundle['size'] 3704752 3704752 'diagnostic G12 size'
    Assert-ExactString $bundle['type'] 'regular' 'diagnostic G12 type'
    Assert-ExactString $bundle['mode'] '0400' 'diagnostic G12 mode'
    Assert-ExactString $bundle['path'] $ExpectedBundlePath 'diagnostic G12 path'
    Assert-ExactString $bundle['sha256'] '535b9e56d33893730e11bbb86d7fe7ccda7172fe3946fa3ced6350147bbf4c90' 'diagnostic G12 sha256'
    Assert-ExactString $bundle['sole_ref_commit'] $ExpectedPriorGovernance 'diagnostic G12 sole ref commit'
    Assert-ExactString $bundle['sole_ref_name'] 'refs/heads/agent/m4-sparse-multicast-v2' 'diagnostic G12 sole ref name'
    if ($bundle['uid'] -ne $remoteUid -or $bundle['gid'] -ne $remoteGid) {
        Stop-Materializer 'diagnostic G12 owner identity differs'
    }
    if (
        $bundle['device_inode'] -isnot [string] -or
        $bundle['device_inode'] -cnotmatch '^[0-9]+:[1-9][0-9]*$' -or
        $bundle['mtime_ns'] -isnot [string] -or
        $bundle['mtime_ns'] -cnotmatch '^[1-9][0-9]*$' -or
        $bundle['ctime_ns'] -isnot [string] -or
        $bundle['ctime_ns'] -cnotmatch '^[1-9][0-9]*$'
    ) {
        Stop-Materializer 'diagnostic G12 metadata fields are malformed'
    }

    $expectedAbsencePaths = [ordered]@{
        attempt008_control = $ExpectedPrior008Control
        attempt008_evidence = $ExpectedPrior008Evidence
        attempt008_q7 = $ExpectedPrior008Q7
        attempt008_root = $ExpectedPrior008Root
        attempt008_run002_results = $ExpectedPrior008Root + '/results/m4-v2-run-002'
        attempt008_scratch = $ExpectedPrior008Scratch
        attempt009_control = $ExpectedFailed009Control
        attempt009_evidence = $ExpectedFailed009Evidence
        attempt009_package = $ExpectedFailed009Package
        attempt009_q7 = $ExpectedFailed009Q7
        attempt009_root = $ExpectedFailed009Root
        attempt009_run002_results = $ExpectedFailed009Run002Results
        attempt009_scratch = $ExpectedFailed009Scratch
        attempt010_control = $ExpectedUnlaunched010Control
        attempt010_evidence = $ExpectedUnlaunched010Evidence
        attempt010_package = $ExpectedUnlaunched010Package
        attempt010_q7 = $ExpectedUnlaunched010Q7
        attempt010_root = $ExpectedUnlaunched010Root
        attempt010_run002_results = $ExpectedUnlaunched010Run002Results
        attempt010_scratch = $ExpectedUnlaunched010Scratch
        attempt011_control = $ExpectedControlPath
        attempt011_evidence = $ExpectedEvidence
        attempt011_package = $ExpectedPackagePath
        attempt011_q7 = $ExpectedRoot + '/provenance/qualifications/m4_sparse_multicast_run002_preactivation_v7.json'
        attempt011_root = $ExpectedRoot
        attempt011_run002_results = $ExpectedRoot + '/results/m4-v2-run-002'
        attempt011_scratch = $ExpectedScratch
        run002_claim = $ExpectedRun002Claim
        superseded_g13_attempt011_control = $ExpectedSupersededG13Control
        superseded_g13_attempt011_evidence = $ExpectedSupersededG13Evidence
        superseded_g13_attempt011_package = $ExpectedSupersededG13Package
        superseded_g13_attempt011_q7 = $ExpectedSupersededG13Q7
        superseded_g13_attempt011_root = $ExpectedSupersededG13Root
        superseded_g13_attempt011_run002_results = $ExpectedSupersededG13Run002Results
        superseded_g13_attempt011_scratch = $ExpectedSupersededG13Scratch
    }
    [object[]] $absences = @($diagnostic['bounded_namespace_absences'])
    if ($absences.Length -ne $expectedAbsencePaths.Count) {
        Stop-Materializer 'diagnostic absence ledger cardinality differs'
    }
    [string[]] $expectedRoles = @($expectedAbsencePaths.Keys)
    for ($index = 0; $index -lt $absences.Length; $index++) {
        $absence = $absences[$index]
        $role = $expectedRoles[$index]
        if ($absence -isnot [Collections.IDictionary]) {
            Stop-Materializer "diagnostic absence entry $index is not an object"
        }
        Assert-ExactKeySet $absence @('exists', 'path', 'role', 'symlink') "diagnostic absence.$role"
        Assert-TypedBoolean $absence['exists'] $false "diagnostic absence.$role.exists"
        Assert-TypedBoolean $absence['symlink'] $false "diagnostic absence.$role.symlink"
        Assert-ExactString $absence['role'] $role "diagnostic absence.$role.role"
        Assert-ExactString $absence['path'] $expectedAbsencePaths[$role] "diagnostic absence.$role.path"
    }

    $expectedAttempt010Absences = [ordered]@{
        attempt010_control = $ExpectedUnlaunched010Control
        attempt010_evidence = $ExpectedUnlaunched010Evidence
        attempt010_package = $ExpectedUnlaunched010Package
        attempt010_q7 = $ExpectedUnlaunched010Q7
        attempt010_root = $ExpectedUnlaunched010Root
        attempt010_run002_results = $ExpectedUnlaunched010Run002Results
        attempt010_scratch = $ExpectedUnlaunched010Scratch
    }
    $expectedSupersededG13Absences = [ordered]@{
        superseded_g13_attempt011_control = $ExpectedSupersededG13Control
        superseded_g13_attempt011_evidence = $ExpectedSupersededG13Evidence
        superseded_g13_attempt011_package = $ExpectedSupersededG13Package
        superseded_g13_attempt011_q7 = $ExpectedSupersededG13Q7
        superseded_g13_attempt011_root = $ExpectedSupersededG13Root
        superseded_g13_attempt011_run002_results = $ExpectedSupersededG13Run002Results
        superseded_g13_attempt011_scratch = $ExpectedSupersededG13Scratch
    }
    foreach ($field in @(
        'unlaunched_attempt010_absences',
        'superseded_g13_attempt011_absences'
    )) {
        $expectedMap = if ($field -ceq 'unlaunched_attempt010_absences') {
            $expectedAttempt010Absences
        }
        else {
            $expectedSupersededG13Absences
        }
        [object[]] $observedMap = @($diagnostic[$field])
        if ($observedMap.Length -ne $expectedMap.Count) {
            Stop-Materializer "diagnostic $field cardinality differs"
        }
        [string[]] $mapRoles = @($expectedMap.Keys)
        for ($mapIndex = 0; $mapIndex -lt $observedMap.Length; $mapIndex++) {
            $item = $observedMap[$mapIndex]
            $mapRole = $mapRoles[$mapIndex]
            if ($item -isnot [Collections.IDictionary]) {
                Stop-Materializer "diagnostic $field entry is not an object: $mapRole"
            }
            Assert-ExactKeySet $item @('exists', 'path', 'role', 'symlink') "diagnostic $field.$mapRole"
            Assert-TypedBoolean $item['exists'] $false "diagnostic $field.$mapRole.exists"
            Assert-TypedBoolean $item['symlink'] $false "diagnostic $field.$mapRole.symlink"
            Assert-ExactString $item['role'] $mapRole "diagnostic $field.$mapRole.role"
            Assert-ExactString $item['path'] $expectedMap[$mapRole] "diagnostic $field.$mapRole.path"
        }
    }

    $processCensus = $diagnostic['process_census']
    if ($processCensus -isnot [Collections.IDictionary]) {
        Stop-Materializer 'diagnostic process census is not an object'
    }
    Assert-ExactKeySet $processCensus @(
        'command',
        'observation_scope',
        'relevant_process_count',
        'snapshot_sha256'
    ) 'diagnostic process census'
    Assert-ExactString $processCensus['command'] 'ps -ww -eo pid=,ppid=,args=' 'diagnostic process census command'
    Assert-ExactString $processCensus['observation_scope'] (
        'Strict point-in-time PID/PPID/argv census for frozen compiler, simulator, ' +
        'runtime, wrapper, qualifier, and builder process classes.'
    ) 'diagnostic process census scope'
    Assert-IntegerValue $processCensus['relevant_process_count'] 0 0 'diagnostic relevant process count'
    Assert-LowerSha256 $processCensus['snapshot_sha256'] 'diagnostic process snapshot'

    $stateBasis = [ordered]@{
        attempt008_broader_state_digest = $diagnostic['attempt008_broader_state_digest']
        bounded_namespace_absences = $absences
        failed_attempt009_absence_digest = $diagnostic['failed_attempt009_absence_digest']
        g12_bundle = $bundle
        package008_manifest = $packageEntries
        prior007_broader_state_digest = $diagnostic['prior007_broader_state_digest']
        prior007_post_builder_semantic_record = $postBuilder
        prior007_scratch_manifest = $scratchEntries
        process_census = $processCensus
        superseded_g13_attempt011_absence_digest = $diagnostic['superseded_g13_attempt011_absence_digest']
        superseded_g13_attempt011_absences = @($diagnostic['superseded_g13_attempt011_absences'])
        unlaunched_attempt010_absence_digest = $diagnostic['unlaunched_attempt010_absence_digest']
        unlaunched_attempt010_absences = @($diagnostic['unlaunched_attempt010_absences'])
    }
    [byte[]] $stateBasisBytes = Get-CanonicalJsonBytes -Value $stateBasis -AppendLf $false
    if ((Get-Sha256Hex $stateBasisBytes) -cne $DeclaredBoundedStateSha256) {
        Stop-Materializer 'prewrite diagnostic bounded-state basis SHA-256 differs'
    }
    return $record
}

function Assert-BracketCompletionPayload {
    param(
        [Parameter(Mandatory = $true)][byte[]] $Bytes,
        [Parameter(Mandatory = $true)][string] $DiagnosticPayloadSha256,
        [Parameter(Mandatory = $true)][string] $BoundedStateBasisSha256
    )
    $record = ConvertFrom-CanonicalAsciiJsonPayload $Bytes 1000000L 'diagnostic bracket completion'
    Assert-ExactKeySet $record @(
        'bounded_state_basis_sha256',
        'completed_date_utc',
        'diagnostic_payload_sha256',
        'postqualification_bracket_pending',
        'schema',
        'status',
        'version'
    ) 'diagnostic bracket completion'
    Assert-ExactString $record['schema'] 'waferqeq.m4-run002-q7-attempt011-integrated-readonly-bracket-completion.v1' 'diagnostic completion schema'
    Assert-ExactString $record['status'] 'preserved-failure-state-bracket-complete' 'diagnostic completion status'
    Assert-ExactString $record['diagnostic_payload_sha256'] $DiagnosticPayloadSha256 'diagnostic completion payload SHA-256'
    Assert-ExactString $record['bounded_state_basis_sha256'] $BoundedStateBasisSha256 'diagnostic completion bounded-state SHA-256'
    Assert-IntegerValue $record['version'] 1 1 'diagnostic bracket completion version'
    Assert-TypedBoolean $record['postqualification_bracket_pending'] $false 'diagnostic completion pending flag'
    if (
        $record['completed_date_utc'] -isnot [string] -or
        $record['completed_date_utc'] -cnotmatch '^2026-09-(?:0[2-4])T(?:[01][0-9]|2[0-3]):[0-5][0-9]:[0-5][0-9]Z$'
    ) {
        Stop-Materializer 'diagnostic bracket completion UTC differs'
    }
    return $record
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
    if (
        $record['recorded_date_utc'] -isnot [string] -or
        $record['recorded_date_utc'] -cnotmatch '^2026-09-(?:0[2-4])T(?:[01][0-9]|2[0-3]):[0-5][0-9]:[0-5][0-9]Z$'
    ) {
        Stop-Materializer 'retrieved Q7 recorded UTC differs'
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

    $executionEnvironment = $record['execution_environment']
    if ($executionEnvironment -isnot [Collections.IDictionary]) {
        Stop-Materializer 'retrieved Q7 execution environment is not an object'
    }
    Assert-ExactKeySet $executionEnvironment @(
        'compiler_invoked',
        'cs_python_helper',
        'governance_python_launcher',
        'host',
        'host_machine_identity',
        'host_only_python_launcher',
        'hostname',
        'launcher_sha256',
        'physical_wse3_executed',
        'pytest_addopts_unset',
        'pytest_plugin_autoload_disabled',
        'pytest_plugins_unset',
        'pytest_python_launcher',
        'python_optimize_unset',
        'runtime_materialized',
        'sdk_artifact_path',
        'sdk_artifact_sha256',
        'simulator_invoked',
        'timing_observed',
        'wrapper_outer_env_i'
    ) 'Q7 execution environment'
    Assert-ExactString $executionEnvironment['host'] ('ubuntu@' + $ExpectedPublicIpv4) 'Q7 execution host endpoint'
    Assert-ExactString $executionEnvironment['hostname'] $ExpectedRemoteHostname 'Q7 execution hostname'
    if (('ip-' + $ExpectedPrivateIpv4.Replace('.', '-')) -cne $ExpectedRemoteHostname) {
        Stop-Materializer 'Q7 private IPv4 and hostname contract are not concordant'
    }
    foreach ($falseField in @(
        'compiler_invoked',
        'physical_wse3_executed',
        'runtime_materialized',
        'simulator_invoked',
        'timing_observed'
    )) {
        Assert-TypedBoolean $executionEnvironment[$falseField] $false "Q7 execution environment.$falseField"
    }
    foreach ($trueField in @(
        'pytest_addopts_unset',
        'pytest_plugin_autoload_disabled',
        'pytest_plugins_unset',
        'python_optimize_unset'
    )) {
        Assert-TypedBoolean $executionEnvironment[$trueField] $true "Q7 execution environment.$trueField"
    }
    Assert-ExactString $executionEnvironment['sdk_artifact_path'] '/home/ubuntu/software/cerebras/sdk/cs_sdk/sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif' 'Q7 SDK path'
    Assert-ExactString $executionEnvironment['sdk_artifact_sha256'] '4700f1f4544e0e30b7751840394c517b18ceaf6f35847790ac0bf46f0bfa6b6a' 'Q7 SDK SHA-256'
    Assert-ExactString $executionEnvironment['governance_python_launcher'] 'run_cs_python -I -B' 'Q7 governance Python launcher'
    Assert-ExactString $executionEnvironment['pytest_python_launcher'] 'run_cs_python -B' 'Q7 pytest Python launcher'
    Assert-ExactString $executionEnvironment['host_only_python_launcher'] 'run_cs_python -B' 'Q7 host-only Python launcher'
    $environmentMachine = $executionEnvironment['host_machine_identity']
    if ($environmentMachine -isnot [Collections.IDictionary]) {
        Stop-Materializer 'Q7 execution host machine identity is not an object'
    }
    Assert-ExactKeySet $environmentMachine @(
        'bytes',
        'container_path_equivalence_assumed',
        'path',
        'regular_non_symlink',
        'sha256',
        'symlink'
    ) 'Q7 execution host machine identity'
    Assert-IntegerValue $environmentMachine['bytes'] $ExpectedRemoteMachineIdBytes $ExpectedRemoteMachineIdBytes 'Q7 host machine-id bytes'
    Assert-ExactString $environmentMachine['path'] '/etc/machine-id' 'Q7 host machine-id path'
    Assert-ExactString $environmentMachine['sha256'] $ExpectedRemoteMachineIdSha256 'Q7 host machine-id SHA-256'
    Assert-TypedBoolean $environmentMachine['regular_non_symlink'] $true 'Q7 host machine-id regular flag'
    Assert-TypedBoolean $environmentMachine['symlink'] $false 'Q7 host machine-id symlink flag'
    Assert-TypedBoolean $environmentMachine['container_path_equivalence_assumed'] $false 'Q7 host machine-id container-equivalence flag'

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
        [long] $namespace['attempt'] -ne 11L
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
    if ($hostEvidence -isnot [Collections.IDictionary]) {
        Stop-Materializer 'retrieved Q7 host-machine evidence binding is not an object'
    }
    Assert-ExactKeySet $hostEvidence @('bytes', 'host_rehashed', 'path', 'record', 'sha256') 'Q7 host-machine evidence binding'
    Assert-ExactString $hostEvidence['path'] $ExpectedHostEvidencePath 'Q7 host-machine evidence path'
    Assert-TypedBoolean $hostEvidence['host_rehashed'] $true 'Q7 host-machine evidence rehash flag'
    Assert-IntegerValue $hostEvidence['bytes'] 1 1000000 'Q7 host-machine evidence bytes'
    Assert-LowerSha256 $hostEvidence['sha256'] 'Q7 host-machine evidence SHA-256'
    $hostEvidenceRecord = $hostEvidence['record']
    if ($hostEvidenceRecord -isnot [Collections.IDictionary]) {
        Stop-Materializer 'retrieved Q7 host-machine evidence record is not an object'
    }
    Assert-ExactKeySet $hostEvidenceRecord @(
        'authority',
        'claim_boundary',
        'governance_commit',
        'host_machine_identity',
        'observation_scope',
        'observed_date_utc',
        'schema',
        'status',
        'version'
    ) 'Q7 host-machine evidence record'
    Assert-ExactString $hostEvidenceRecord['schema'] 'waferqeq.m4-run002-q4-host-machine-identity-evidence-v1' 'Q7 host-machine evidence schema'
    Assert-IntegerValue $hostEvidenceRecord['version'] 1 1 'Q7 host-machine evidence version'
    Assert-ExactString $hostEvidenceRecord['status'] 'host-machine-identity-authenticated' 'Q7 host-machine evidence status'
    Assert-ExactString $hostEvidenceRecord['governance_commit'] $ExpectedGovernance 'Q7 host-machine evidence governance'
    Assert-ExactString $hostEvidenceRecord['observation_scope'] 'Read-only point-in-time filesystem observation on the authorized host; not a global or future-state proof.' 'Q7 host-machine evidence scope'
    Assert-ExactString $hostEvidenceRecord['claim_boundary'] 'Host-only machine-identity evidence for compiler-free Q4 qualification; the contained /etc/machine-id path is not treated as host-equivalent and no compilation, simulator/runtime, timing, claim, or physical-WSE authority is granted.' 'Q7 host-machine evidence claim boundary'
    if (
        $hostEvidenceRecord['observed_date_utc'] -isnot [string] -or
        $hostEvidenceRecord['observed_date_utc'] -cnotmatch '^2026-09-(?:0[2-4])T(?:[01][0-9]|2[0-3]):[0-5][0-9]:[0-5][0-9]Z$' -or
        [String]::CompareOrdinal(
            [string] $hostEvidenceRecord['observed_date_utc'],
            [string] $record['recorded_date_utc']
        ) -gt 0
    ) {
        Stop-Materializer 'Q7 host-machine evidence chronology differs'
    }
    $evidenceAuthority = $hostEvidenceRecord['authority']
    if ($evidenceAuthority -isnot [Collections.IDictionary]) {
        Stop-Materializer 'Q7 host-machine evidence authority is not an object'
    }
    Assert-ExactKeySet $evidenceAuthority $authorityKeys 'Q7 host-machine evidence authority'
    foreach ($key in $authorityKeys) {
        Assert-TypedBoolean $evidenceAuthority[$key] $false "Q7 host-machine evidence authority.$key"
    }
    $evidenceMachine = $hostEvidenceRecord['host_machine_identity']
    if ($evidenceMachine -isnot [Collections.IDictionary]) {
        Stop-Materializer 'Q7 evidence machine identity is not an object'
    }
    Assert-ExactKeySet $evidenceMachine @(
        'bytes',
        'container_path_equivalence_assumed',
        'path',
        'regular_non_symlink',
        'sha256',
        'symlink'
    ) 'Q7 evidence machine identity'
    Assert-IntegerValue $evidenceMachine['bytes'] $ExpectedRemoteMachineIdBytes $ExpectedRemoteMachineIdBytes 'Q7 evidence machine-id bytes'
    Assert-ExactString $evidenceMachine['path'] '/etc/machine-id' 'Q7 evidence machine-id path'
    Assert-ExactString $evidenceMachine['sha256'] $ExpectedRemoteMachineIdSha256 'Q7 evidence machine-id SHA-256'
    Assert-TypedBoolean $evidenceMachine['regular_non_symlink'] $true 'Q7 evidence machine-id regular flag'
    Assert-TypedBoolean $evidenceMachine['symlink'] $false 'Q7 evidence machine-id symlink flag'
    Assert-TypedBoolean $evidenceMachine['container_path_equivalence_assumed'] $false 'Q7 evidence machine-id container-equivalence flag'
    [byte[]] $hostEvidenceRecordBytes = Get-CanonicalJsonBytes $hostEvidenceRecord $true
    if (
        $hostEvidenceRecordBytes.LongLength -ne $hostEvidence['bytes'] -or
        (Get-Sha256Hex $hostEvidenceRecordBytes) -cne $hostEvidence['sha256']
    ) {
        Stop-Materializer 'Q7 host-machine evidence binding does not match its record bytes'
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
    return $record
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
    Assert-TextExactlyOnce $stdout $DiagnosticFrameBegin 'prewrite diagnostic begin marker'
    Assert-TextExactlyOnce $stdout $DiagnosticFrameEnd 'prewrite diagnostic end marker'
    Assert-TextExactlyOnce $stdout $CompletionFrameBegin 'diagnostic completion begin marker'
    Assert-TextExactlyOnce $stdout $CompletionFrameEnd 'diagnostic completion end marker'
    Assert-TextExactlyOnce $stdout $FrameBegin 'Q7 payload begin marker'
    Assert-TextExactlyOnce $stdout $FrameEnd 'Q7 payload end marker'
    Assert-TextExactlyOnce $stdout $SuccessMarker 'remote success marker'
    if (-not $stdout.EndsWith(($SuccessMarker + [string][char] 10), [StringComparison]::Ordinal)) {
        Stop-Materializer 'remote success marker is not the exact final stdout line'
    }
    $lines = $stdout.Split([char] 10)
    if ($lines.Length -lt 21 -or $lines[$lines.Length - 1] -cne '') {
        Stop-Materializer 'remote stdout lacks the exact diagnostic and terminal frames'
    }
    $diagnosticBase = [Array]::IndexOf($lines, $DiagnosticFrameBegin)
    $completionBase = $lines.Length - 14
    $q7Base = $lines.Length - 7
    $prelaunchIndex = [Array]::IndexOf($lines, 'ATTEMPT011_PRELAUNCH_OK')
    $utcLinePattern = '^ATTEMPT011_PREFLIGHT_UTC=(?<utc>2026-09-(?:0[2-4])T(?:[01][0-9]|2[0-3]):[0-5][0-9]:[0-5][0-9]Z)$'
    $utcLineIndices = New-Object Collections.Generic.List[int]
    for ($lineIndex = 0; $lineIndex -lt $lines.Length - 1; $lineIndex++) {
        if ($lines[$lineIndex] -cmatch $utcLinePattern) {
            [void] $utcLineIndices.Add($lineIndex)
        }
    }
    if (
        $utcLineIndices.Count -ne 2 -or
        $utcLineIndices[0] -ne 0 -or
        $utcLineIndices[1] + 1 -ne $prelaunchIndex
    ) {
        Stop-Materializer 'remote preflight UTC marker cardinality or chronology differs'
    }
    $expectedPreflight = (
        'ATTEMPT011_PREFLIGHT_OK package_tar_name=' +
        $PackageTarName +
        ' package_tar_bytes=' +
        $PackageTarBytesExpected.ToString([Globalization.CultureInfo]::InvariantCulture) +
        ' package_tar_sha256=' +
        $PackageTarSha256Expected
    )
    Assert-TextExactlyOnce $stdout $expectedPreflight 'exact attempt-011 preflight marker'
    Assert-TextExactlyOnce $stdout 'ATTEMPT011_PRELAUNCH_OK' 'exact attempt-011 prelaunch marker'
    if (
        $diagnosticBase -ne 1 -or
        $diagnosticBase + 6 -ge $lines.Length -or
        $lines[$diagnosticBase + 5] -cne $DiagnosticFrameEnd -or
        $lines[$diagnosticBase + 6] -cne $expectedPreflight
    ) {
        Stop-Materializer 'remote prewrite diagnostic or preflight chronology differs'
    }
    if (
        $lines[$completionBase] -cne $CompletionFrameBegin -or
        $lines[$completionBase + 6] -cne $CompletionFrameEnd -or
        $lines[$completionBase + 7] -cne $FrameBegin -or
        $lines[$q7Base] -cne $FrameBegin -or
        $lines[$q7Base + 4] -cne $FrameEnd -or
        $lines[$q7Base + 5] -cne $SuccessMarker
    ) {
        Stop-Materializer 'remote completion, Q7, and terminal frame order differs'
    }
    $evidenceEnd = [Array]::IndexOf($lines, 'ATTEMPT011_EVIDENCE_MANIFEST_END')
    if ($evidenceEnd -lt 0 -or $evidenceEnd + 1 -ne $completionBase) {
        Stop-Materializer 'remote completion frame is not immediately after final evidence custody'
    }
    Assert-TextExactlyOnce $stdout 'ATTEMPT011_EVIDENCE_MANIFEST_END' 'retained evidence manifest end'

    $diagnosticPayload = ConvertFrom-CanonicalFramePayload `
        $lines[$diagnosticBase + 1] `
        $lines[$diagnosticBase + 2] `
        $lines[$diagnosticBase + 4] `
        'DIAGNOSTIC' `
        8000000L `
        'prewrite diagnostic'
    if ($lines[$diagnosticBase + 3] -cnotmatch '^BOUNDED_STATE_BASIS_SHA256=([0-9a-f]{64})$') {
        Stop-Materializer 'prewrite bounded-state basis declaration is not canonical'
    }
    $boundedStateBasisSha256 = $Matches[1]
    $prewriteRecord = Assert-PrewriteDiagnosticPayload $diagnosticPayload.Bytes $boundedStateBasisSha256

    $completionPayload = ConvertFrom-CanonicalFramePayload `
        $lines[$completionBase + 1] `
        $lines[$completionBase + 2] `
        $lines[$completionBase + 5] `
        'COMPLETION' `
        1000000L `
        'diagnostic bracket completion'
    if ($lines[$completionBase + 3] -cne ('DIAGNOSTIC_SHA256=' + $diagnosticPayload.Sha256)) {
        Stop-Materializer 'completion frame does not echo the exact prewrite diagnostic payload'
    }
    if ($lines[$completionBase + 4] -cne ('BOUNDED_STATE_BASIS_SHA256=' + $boundedStateBasisSha256)) {
        Stop-Materializer 'completion frame does not echo the exact bounded-state basis'
    }
    $completionRecord = Assert-BracketCompletionPayload `
        $completionPayload.Bytes `
        $diagnosticPayload.Sha256 `
        $boundedStateBasisSha256

    $q7Payload = ConvertFrom-CanonicalFramePayload `
        $lines[$q7Base + 1] `
        $lines[$q7Base + 2] `
        $lines[$q7Base + 3] `
        'Q7' `
        1000000L `
        'terminal Q7'
    [byte[]] $decoded = $q7Payload.Bytes
    $q7Record = Assert-Q7Payload $decoded
    $declaredBytes = $decoded.LongLength
    $declaredSha256 = $q7Payload.Sha256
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
    $qualifierIndex = [Array]::IndexOf($lines, $qualifierMatches[0].Value)
    if (
        $prelaunchIndex -le $diagnosticBase + 6 -or
        $qualifierIndex -le $prelaunchIndex -or
        $qualifierIndex -ge $evidenceEnd -or
        $evidenceEnd -ge $completionBase
    ) {
        Stop-Materializer 'remote preflight, prelaunch, qualification, and completion chronology differs'
    }
    $dateFormat = 'yyyy-MM-ddTHH:mm:ssZ'
    $dateStyles = (
        [Globalization.DateTimeStyles]::AssumeUniversal -bor
        [Globalization.DateTimeStyles]::AdjustToUniversal
    )
    try {
        $initialPreflightUtc = [datetime]::ParseExact(
            $lines[$utcLineIndices[0]].Substring('ATTEMPT011_PREFLIGHT_UTC='.Length),
            $dateFormat,
            [Globalization.CultureInfo]::InvariantCulture,
            $dateStyles
        )
        $prewriteUtc = [datetime]::ParseExact(
            [string] $prewriteRecord['observed_date_utc'],
            $dateFormat,
            [Globalization.CultureInfo]::InvariantCulture,
            $dateStyles
        )
        $prelaunchUtc = [datetime]::ParseExact(
            $lines[$utcLineIndices[1]].Substring('ATTEMPT011_PREFLIGHT_UTC='.Length),
            $dateFormat,
            [Globalization.CultureInfo]::InvariantCulture,
            $dateStyles
        )
        $q7Utc = [datetime]::ParseExact(
            [string] $q7Record['recorded_date_utc'],
            $dateFormat,
            [Globalization.CultureInfo]::InvariantCulture,
            $dateStyles
        )
        $completionUtc = [datetime]::ParseExact(
            [string] $completionRecord['completed_date_utc'],
            $dateFormat,
            [Globalization.CultureInfo]::InvariantCulture,
            $dateStyles
        )
    }
    catch {
        Stop-Materializer 'diagnostic chronology UTC parsing failed'
    }
    if (
        $prewriteUtc -lt $initialPreflightUtc -or
        $prelaunchUtc -lt $prewriteUtc -or
        $q7Utc -lt $prelaunchUtc -or
        $completionUtc -lt $q7Utc -or
        $completionUtc -le $prewriteUtc
    ) {
        Stop-Materializer 'diagnostic and preflight UTC chronology is not strictly bracketed'
    }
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
    [void] (Read-AuthenticatedFile $IdentityPath $IdentityBytesExpected $IdentitySha256Expected)
    [byte[]] $knownHostsBytes = Read-AuthenticatedFile $KnownHostsPath $KnownHostsBytesExpected $KnownHostsSha256Expected
    if ($Utf8Strict.GetString($knownHostsBytes) -cne $KnownHostsLineExpected) {
        Stop-Materializer 'known-hosts is not the exact single-line pinned ED25519 key'
    }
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
        # This local UTC rejection is the final operation before Process.Start.
        Assert-LocalLaunchUtc ([DateTime]::UtcNow)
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
        if ($stderrBytes.LongLength -ne 0) {
            $failures.Add("stderr bytes on nominal success path: $($stderrBytes.LongLength)")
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
