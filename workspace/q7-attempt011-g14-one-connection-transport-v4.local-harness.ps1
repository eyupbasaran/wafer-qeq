#Requires -Version 5.1

[CmdletBinding()]
param()

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

# Zero-network static/deterministic audit for the frozen G14 Attempt011
# transport.  It never selects Materialize, Audit, or Launch and never starts
# any child process.
$HarnessControllerName = 'q7-attempt011-g14-materialize-launch-v4.ps1'
$HarnessTemplateName = 'q7-attempt011-g14-one-connection-driver-v4.template.sh'
$HarnessMaterializedName = 'q7-attempt011-g14-one-connection-driver-v4.materialized-v4.sh'
$HarnessPackageName = 'wafer-qeq-m4-q7-package-dcddfd803a2a-attempt-011-v5.tar'
$HarnessKnownHostsName = 'q7-attempt011-known-hosts-v1'
$HarnessControllerPath = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot $HarnessControllerName))
$HarnessTemplatePath = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot $HarnessTemplateName))
$HarnessMaterializedPath = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot $HarnessMaterializedName))
$HarnessPackagePath = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot $HarnessPackageName))
$HarnessKnownHostsPath = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot $HarnessKnownHostsName))
$HarnessSelfPath = [IO.Path]::GetFullPath($PSCommandPath)
$HarnessUtf8 = New-Object Text.UTF8Encoding($false, $true)

function Stop-TransportHarness {
    param([Parameter(Mandatory = $true)][string] $Message)
    throw "Q7_ATTEMPT011_G14_TRANSPORT_HARNESS_ERROR: $Message"
}

function Get-TransportHarnessSha256 {
    param([Parameter(Mandatory = $true)][byte[]] $Bytes)
    $algorithm = [Security.Cryptography.SHA256]::Create()
    try {
        return ([BitConverter]::ToString($algorithm.ComputeHash($Bytes))).Replace('-', '').ToLowerInvariant()
    }
    finally {
        $algorithm.Dispose()
    }
}

function Read-TransportHarnessFile {
    param(
        [Parameter(Mandatory = $true)][string] $LiteralPath,
        [Parameter(Mandatory = $true)][long] $ExpectedBytes,
        [Parameter(Mandatory = $true)][string] $ExpectedSha256,
        [Parameter(Mandatory = $true)][string] $Label
    )
    if (-not [IO.File]::Exists($LiteralPath)) {
        Stop-TransportHarness "$Label is absent"
    }
    $attributes = [IO.File]::GetAttributes($LiteralPath)
    if (
        ($attributes -band [IO.FileAttributes]::Directory) -ne 0 -or
        ($attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0 -or
        ($attributes -band [IO.FileAttributes]::ReadOnly) -eq 0
    ) {
        Stop-TransportHarness "$Label custody attributes differ"
    }
    [byte[]] $bytes = [IO.File]::ReadAllBytes($LiteralPath)
    if (
        $bytes.LongLength -ne $ExpectedBytes -or
        (Get-TransportHarnessSha256 $bytes) -cne $ExpectedSha256
    ) {
        Stop-TransportHarness "$Label authenticated identity differs"
    }
    return ,$bytes
}

function Assert-TransportHarnessBytesEqual {
    param(
        [Parameter(Mandatory = $true)][byte[]] $Expected,
        [Parameter(Mandatory = $true)][byte[]] $Observed,
        [Parameter(Mandatory = $true)][string] $Label
    )
    if ($Expected.LongLength -ne $Observed.LongLength) {
        Stop-TransportHarness "$Label byte length differs"
    }
    if (-not [System.Linq.Enumerable]::SequenceEqual([byte[]]$Expected, [byte[]]$Observed)) {
        Stop-TransportHarness "$Label byte content differs"
    }
}

function Assert-TransportHarnessCount {
    param(
        [Parameter(Mandatory = $true)][string] $Text,
        [Parameter(Mandatory = $true)][string] $Needle,
        [Parameter(Mandatory = $true)][int] $Expected,
        [Parameter(Mandatory = $true)][string] $Label
    )
    $count = 0
    $offset = 0
    while ($true) {
        $found = $Text.IndexOf($Needle, $offset, [StringComparison]::Ordinal)
        if ($found -lt 0) { break }
        $count++
        $offset = $found + $Needle.Length
    }
    if ($count -ne $Expected) {
        Stop-TransportHarness "$Label cardinality differs: $count/$Expected"
    }
}

[byte[]] $harnessSelfBefore = [IO.File]::ReadAllBytes($HarnessSelfPath)
$harnessSelfShaBefore = Get-TransportHarnessSha256 $harnessSelfBefore
[byte[]] $controllerBytes = Read-TransportHarnessFile $HarnessControllerPath 98946L '47a7d65165534a8d142d80a604d446e30af959d3459c9d1a77805c4a0c1769e8' 'controller'
[byte[]] $templateBytes = Read-TransportHarnessFile $HarnessTemplatePath 165917L '5b37278a986b312124be0f9f78839c26604ec9142d3cf2316aa990baf0969044' 'template'
[byte[]] $materializedBytes = Read-TransportHarnessFile $HarnessMaterializedPath 6017227L '88d715115c014ed339fba8c99f13c5b39f8c1f3c3388566de8428a8364cb2fd4' 'materialized driver'
[byte[]] $packageBytes = Read-TransportHarnessFile $HarnessPackagePath 4331520L '0ded8bd71a9ed93e6b404c7c347556fe2bcc7e651a5465baacbe9d19bde19a14' 'package tar'
[byte[]] $knownHostsBytes = Read-TransportHarnessFile $HarnessKnownHostsPath 94L '1b2480ab098d73b3d8c5729ca57f67d1fdc0c0e91cc16549be97b33661b77df2' 'known-hosts pin'
$expectedKnownHosts = '13.60.31.131 ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIJ5bcSVyYxaHP6WHqCk8mph+QzwZPh+N1j5HBSYHIzk5' + [string][char] 10
if ($HarnessUtf8.GetString($knownHostsBytes) -cne $expectedKnownHosts) {
    Stop-TransportHarness 'known-hosts bytes are not the exact single-line ED25519 pin'
}

$controllerText = $HarnessUtf8.GetString($controllerBytes)
$templateText = $HarnessUtf8.GetString($templateBytes)
$materializedText = $HarnessUtf8.GetString($materializedBytes)
foreach ($contract in @(
    [PSCustomObject]@{ Text = $controllerText; Label = 'controller' },
    [PSCustomObject]@{ Text = $templateText; Label = 'template' },
    [PSCustomObject]@{ Text = $materializedText; Label = 'materialized driver' }
)) {
    if ($contract.Text.IndexOf([char] 0) -ge 0 -or $contract.Text.Contains("`r") -or -not $contract.Text.EndsWith("`n")) {
        Stop-TransportHarness "$($contract.Label) text framing differs"
    }
}

$tokens = $null
$parseErrors = $null
$controllerAst = [Management.Automation.Language.Parser]::ParseFile(
    $HarnessControllerPath,
    [ref] $tokens,
    [ref] $parseErrors
)
if ($parseErrors.Count -ne 0) {
    Stop-TransportHarness "controller parse failed: $($parseErrors[0])"
}
$harnessTokens = $null
$harnessParseErrors = $null
$harnessAst = [Management.Automation.Language.Parser]::ParseFile(
    $HarnessSelfPath,
    [ref] $harnessTokens,
    [ref] $harnessParseErrors
)
if ($harnessParseErrors.Count -ne 0) {
    Stop-TransportHarness "harness self-parse failed: $($harnessParseErrors[0])"
}
Assert-TransportHarnessCount $controllerText '$process.Start()' 1 'sole Process.Start'
Assert-TransportHarnessCount $controllerText '$process.WaitForExit()' 1 'sole WaitForExit'
Assert-TransportHarnessCount $controllerText '.CopyToAsync(' 2 'raw stream drains'
Assert-TransportHarnessCount $controllerText 'ReadToEndAsync' 0 'decoded stream capture'
Assert-TransportHarnessCount $controllerText '[IO.FileMode]::CreateNew' 2 'no-clobber publications'
Assert-TransportHarnessCount $controllerText "'-o', 'ConnectionAttempts=1'" 1 'one connection attempt'
Assert-TransportHarnessCount $controllerText "'-o', 'ConnectTimeout=15'" 1 'bounded connect timeout'
Assert-TransportHarnessCount $controllerText "'-o', 'HostKeyAlias=13.60.31.131'" 1 'pinned host-key alias'
Assert-TransportHarnessCount $controllerText "'ubuntu@13.60.31.131'" 1 'frozen public endpoint'
Assert-TransportHarnessCount $controllerText 'Assert-LocalLaunchUtc ([DateTime]::UtcNow)' 1 'local UTC gate call'
Assert-TransportHarnessCount $controllerText 'Invoke-SingleSsh $expectedMaterializedBytes' 1 'sole SSH invocation site'
Assert-TransportHarnessCount $controllerText 'SSH_INVOCATIONS=1' 1 'sole SSH result declaration'
Assert-TransportHarnessCount $controllerText '[System.Linq.Enumerable]::SequenceEqual([byte[]]$Expected, [byte[]]$Observed)' 1 'cross-runtime fast byte equality'

$zeroArgumentProcessStartPredicate = {
    param($node)
    $node -is [Management.Automation.Language.InvokeMemberExpressionAst] -and
        $node.Expression.Extent.Text -ceq '$process' -and
        $node.Member.Extent.Text -ceq 'Start' -and
        ($null -eq $node.Arguments -or @($node.Arguments).Count -eq 0)
}
$startAsts = @($controllerAst.FindAll($zeroArgumentProcessStartPredicate, $true))
$invokeFunctions = @(
    $controllerAst.FindAll(
        {
            param($node)
            $node -is [Management.Automation.Language.FunctionDefinitionAst] -and
                $node.Name -ceq 'Invoke-SingleSsh'
        },
        $true
    )
)
if (
    $startAsts.Count -ne 1 -or
    $startAsts[0].Extent.Text -cne '$process.Start()' -or
    $invokeFunctions.Count -ne 1 -or
    $startAsts[0].Extent.StartOffset -lt $invokeFunctions[0].Extent.StartOffset -or
    $startAsts[0].Extent.EndOffset -gt $invokeFunctions[0].Extent.EndOffset
) {
    Stop-TransportHarness 'controller AST does not confine exactly one zero-argument Process.Start to Invoke-SingleSsh'
}
$zeroStartTokens = $null
$zeroStartErrors = $null
$zeroStartVectorAst = [Management.Automation.Language.Parser]::ParseInput(
    '$process.Start()',
    [ref] $zeroStartTokens,
    [ref] $zeroStartErrors
)
$oneStartTokens = $null
$oneStartErrors = $null
$oneStartVectorAst = [Management.Automation.Language.Parser]::ParseInput(
    '$process.Start($true)',
    [ref] $oneStartTokens,
    [ref] $oneStartErrors
)
$zeroStartVectorMatches = @(
    $zeroStartVectorAst.FindAll($zeroArgumentProcessStartPredicate, $true)
)
$oneStartVectorMatches = @(
    $oneStartVectorAst.FindAll($zeroArgumentProcessStartPredicate, $true)
)
if (
    $zeroStartErrors.Count -ne 0 -or
    $oneStartErrors.Count -ne 0 -or
    $zeroStartVectorMatches.Count -ne 1 -or
    $zeroStartVectorMatches[0].Extent.Text -cne '$process.Start()' -or
    $oneStartVectorMatches.Count -ne 0
) {
    Stop-TransportHarness 'cross-runtime zero-argument Process.Start AST predicate vectors differ'
}
$invokeCommandAsts = @(
    $controllerAst.FindAll(
        {
            param($node)
            $node -is [Management.Automation.Language.CommandAst] -and
                $node.GetCommandName() -ceq 'Invoke-SingleSsh'
        },
        $true
    )
)
if ($invokeCommandAsts.Count -ne 1) {
    Stop-TransportHarness 'controller AST Invoke-SingleSsh call cardinality differs from one'
}

$equalityFunctions = @(
    $controllerAst.FindAll(
        {
            param($node)
            $node -is [Management.Automation.Language.FunctionDefinitionAst] -and
                $node.Name -ceq 'Assert-ByteArraysEqual'
        },
        $true
    )
)
$sequenceEqualAsts = @(
    $controllerAst.FindAll(
        {
            param($node)
            $node -is [Management.Automation.Language.InvokeMemberExpressionAst] -and
                $node.Static -and
                $node.Expression.Extent.Text -ceq '[System.Linq.Enumerable]' -and
                $node.Member.Extent.Text -ceq 'SequenceEqual' -and
                @($node.Arguments).Count -eq 2 -and
                $node.Arguments[0].Extent.Text -ceq '[byte[]]$Expected' -and
                $node.Arguments[1].Extent.Text -ceq '[byte[]]$Observed'
        },
        $true
    )
)
if (
    $equalityFunctions.Count -ne 1 -or
    $sequenceEqualAsts.Count -ne 1 -or
    $sequenceEqualAsts[0].Extent.StartOffset -lt $equalityFunctions[0].Extent.StartOffset -or
    $sequenceEqualAsts[0].Extent.EndOffset -gt $equalityFunctions[0].Extent.EndOffset
) {
    Stop-TransportHarness 'controller AST does not confine one exact Enumerable.SequenceEqual call to Assert-ByteArraysEqual'
}
$equalityLoops = @(
    $equalityFunctions[0].FindAll(
        { param($node) $node -is [Management.Automation.Language.ForStatementAst] },
        $true
    )
)
if ($equalityLoops.Count -ne 0) {
    Stop-TransportHarness 'controller byte equality retains a PowerShell per-byte for loop'
}
$harnessEqualityFunctions = @(
    $harnessAst.FindAll(
        {
            param($node)
            $node -is [Management.Automation.Language.FunctionDefinitionAst] -and
                $node.Name -ceq 'Assert-TransportHarnessBytesEqual'
        },
        $true
    )
)
$harnessSequenceEqualAsts = @(
    $harnessAst.FindAll(
        {
            param($node)
            $node -is [Management.Automation.Language.InvokeMemberExpressionAst] -and
                $node.Static -and
                $node.Expression.Extent.Text -ceq '[System.Linq.Enumerable]' -and
                $node.Member.Extent.Text -ceq 'SequenceEqual' -and
                @($node.Arguments).Count -eq 2 -and
                $node.Arguments[0].Extent.Text -ceq '[byte[]]$Expected' -and
                $node.Arguments[1].Extent.Text -ceq '[byte[]]$Observed'
        },
        $true
    )
)
if (
    $harnessEqualityFunctions.Count -ne 1 -or
    $harnessSequenceEqualAsts.Count -ne 1 -or
    $harnessSequenceEqualAsts[0].Extent.StartOffset -lt $harnessEqualityFunctions[0].Extent.StartOffset -or
    $harnessSequenceEqualAsts[0].Extent.EndOffset -gt $harnessEqualityFunctions[0].Extent.EndOffset
) {
    Stop-TransportHarness 'harness AST does not confine one exact Enumerable.SequenceEqual call to its byte-equality function'
}
$harnessEqualityLoops = @(
    $harnessEqualityFunctions[0].FindAll(
        { param($node) $node -is [Management.Automation.Language.ForStatementAst] },
        $true
    )
)
if ($harnessEqualityLoops.Count -ne 0) {
    Stop-TransportHarness 'harness byte equality retains a PowerShell per-byte for loop'
}

$utcOffset = $controllerText.IndexOf('Assert-LocalLaunchUtc ([DateTime]::UtcNow)', [StringComparison]::Ordinal)
$startOffset = $controllerText.IndexOf('$process.Start()', [StringComparison]::Ordinal)
if ($utcOffset -lt 0 -or $startOffset -le $utcOffset) {
    Stop-TransportHarness 'local UTC gate does not precede Process.Start'
}
$betweenUtcAndStart = $controllerText.Substring(
    $utcOffset + 'Assert-LocalLaunchUtc ([DateTime]::UtcNow)'.Length,
    $startOffset - ($utcOffset + 'Assert-LocalLaunchUtc ([DateTime]::UtcNow)'.Length)
)
if ($betweenUtcAndStart.Trim() -cne 'if (-not') {
    Stop-TransportHarness 'local UTC gate is not immediately before the sole Process.Start'
}

foreach ($requiredOption in @(
    "'-F', 'NUL'",
    "'IdentitiesOnly=yes'",
    "'IdentityAgent=none'",
    "'BatchMode=yes'",
    "'PasswordAuthentication=no'",
    "'KbdInteractiveAuthentication=no'",
    "'PreferredAuthentications=publickey'",
    "'NumberOfPasswordPrompts=0'",
    "'GlobalKnownHostsFile=NUL'",
    "'StrictHostKeyChecking=yes'",
    "'HostKeyAlgorithms=ssh-ed25519'",
    "'CheckHostIP=yes'",
    "'CanonicalizeHostname=no'",
    "'UpdateHostKeys=no'",
    "'VerifyHostKeyDNS=no'",
    "'ProxyCommand=none'",
    "'ProxyJump=none'",
    "'ProxyUseFdpass=no'",
    "'ControlMaster=no'",
    "'ControlPath=none'",
    "'ControlPersist=no'",
    "'ClearAllForwardings=yes'",
    "'ExitOnForwardFailure=yes'",
    "'ForwardAgent=no'",
    "'ForwardX11=no'",
    "'ForwardX11Trusted=no'",
    "'Tunnel=no'",
    "'PermitLocalCommand=no'",
    "'KnownHostsCommand=none'",
    "'RequestTTY=no'"
)) {
    Assert-TransportHarnessCount $controllerText $requiredOption 1 "SSH option $requiredOption"
}
foreach ($forbidden in @(
    'Start-Process',
    'Invoke-WebRequest',
    'Invoke-RestMethod',
    'Test-NetConnection',
    'ssh-keyscan',
    'scp.exe',
    'sftp.exe',
    'curl.exe',
    'wget.exe',
    '.Kill(',
    'Start-Sleep',
    'Remove-Item',
    '[IO.File]::Delete'
)) {
    Assert-TransportHarnessCount $controllerText $forbidden 0 "forbidden controller surface $forbidden"
}

$launchStart = $controllerText.IndexOf("    'Launch' {", [StringComparison]::Ordinal)
$launchEnd = $controllerText.IndexOf("`n    }`n}", $launchStart, [StringComparison]::Ordinal)
$materializeStart = $controllerText.IndexOf("    'Materialize' {", [StringComparison]::Ordinal)
$auditStart = $controllerText.IndexOf("    'Audit' {", [StringComparison]::Ordinal)
if ($launchStart -lt 0 -or $launchEnd -le $launchStart -or $materializeStart -lt 0 -or $auditStart -lt 0) {
    Stop-TransportHarness 'controller mode switch boundaries differ'
}
$launchText = $controllerText.Substring($launchStart, $launchEnd - $launchStart)
Assert-TransportHarnessCount $launchText 'Invoke-SingleSsh $expectedMaterializedBytes' 1 'Launch-only SSH call'
$preLaunchModes = $controllerText.Substring($materializeStart, $launchStart - $materializeStart)
Assert-TransportHarnessCount $preLaunchModes 'Invoke-SingleSsh' 0 'Materialize/Audit SSH calls'
if (
    $invokeCommandAsts[0].Extent.StartOffset -lt $launchStart -or
    $invokeCommandAsts[0].Extent.EndOffset -gt $launchEnd
) {
    Stop-TransportHarness 'controller AST does not confine the sole Invoke-SingleSsh call to Launch'
}

$marker = '__Q7_G14_ATTEMPT011_PACKAGE_TAR_PAYLOAD__'
$delimiter = '__Q7_G14_ATTEMPT011_PACKAGE_TAR_BASE64__'
Assert-TransportHarnessCount $templateText $marker 1 'template package marker'
Assert-TransportHarnessCount $materializedText $marker 0 'materialized package marker'
$flat = [Convert]::ToBase64String($packageBytes)
$builder = New-Object Text.StringBuilder
for ($offset = 0; $offset -lt $flat.Length; $offset += 76) {
    if ($offset -gt 0) { [void] $builder.Append("`n") }
    [void] $builder.Append($flat, $offset, [Math]::Min(76, $flat.Length - $offset))
}
$expectedMaterializedText = $templateText.Replace($marker, $builder.ToString())
if ($expectedMaterializedText -cne $materializedText) {
    Stop-TransportHarness 'materialized driver is not the exact template/package composition'
}
$opening = "<<'$delimiter'"
$anchor = "--keep-old-files --no-same-owner`n"
$openingOffset = $materializedText.IndexOf($opening, [StringComparison]::Ordinal)
$payloadOffset = $materializedText.IndexOf($anchor, [StringComparison]::Ordinal) + $anchor.Length
$closingOffset = $materializedText.IndexOf("`n$delimiter`n", $payloadOffset, [StringComparison]::Ordinal)
if ($openingOffset -lt 0 -or $payloadOffset -lt $anchor.Length -or $closingOffset -le $payloadOffset) {
    Stop-TransportHarness 'materialized heredoc boundaries differ'
}
$embeddedBase64 = $materializedText.Substring($payloadOffset, $closingOffset - $payloadOffset).Replace("`n", '')
try {
    [byte[]] $reverseDecoded = [Convert]::FromBase64String($embeddedBase64)
}
catch {
    Stop-TransportHarness "embedded package base64 is invalid: $($_.Exception.Message)"
}
Assert-TransportHarnessBytesEqual $packageBytes $reverseDecoded 'reverse-decoded package tar'

foreach ($requiredTemplateSurface in @(
    "readonly EXPECTED_PUBLIC_IPV4='13.60.31.131'",
    "readonly EXPECTED_PRIVATE_IPV4='172.31.47.234'",
    "readonly EXPECTED_HOST='ip-172-31-47-234'",
    "readonly EXPECTED_ATTEMPT010_ABSENCE_SHA256='efc0231a7a22558db677da41d72136c6bf46c9859547925ac2e63f92c984d3a4'",
    "readonly EXPECTED_SUPERSEDED_G13_ATTEMPT011_ABSENCE_SHA256='47398bfa9bc8bb86499afc78a199a99f9ff385575d81f82bf68986283db9a5c5'",
    "readonly G14='dcddfd803a2a4a79b2e5f34eba4057dc243fb36f'",
    "readonly G13='63b7b66052e047fbe867e852560dc030b9d99f19'",
    "readonly ROOT='/home/ubuntu/wafer-qeq-m4-g14-dcddfd803a2a-q7-attempt-011'",
    'verify_remote_host_identity() {',
    'verify_unlaunched_attempt010_absences() {',
    'verify_superseded_g13_attempt011_absences() {',
    'unlaunched_attempt010_absence_digest() {',
    'superseded_g13_attempt011_absence_digest() {',
    'unlaunched_attempt010_absences_only',
    'superseded_g13_attempt011_absences_only',
    'verify_g14_bundle',
    'verify_prior_g12_bundle',
    'ATTEMPT011_PREFLIGHT_OK',
    'ATTEMPT011_PRELAUNCH_OK',
    'ATTEMPT011_QUALIFICATION_COMPLETE'
)) {
    if (-not $templateText.Contains($requiredTemplateSurface)) {
        Stop-TransportHarness "template lacks required surface: $requiredTemplateSurface"
    }
}
$absenceDigestContracts = @(
    [PSCustomObject]@{
        Label = 'Attempt010'
        Expected = 'efc0231a7a22558db677da41d72136c6bf46c9859547925ac2e63f92c984d3a4'
        Paths = [string[]] @(
            '/home/ubuntu/wafer-qeq-m4-q7-package-4082134d8c6b-attempt-010',
            '/home/ubuntu/wafer-qeq-m4-g12-4082134d8c6b-q7-attempt-010',
            '/home/ubuntu/wafer-qeq-m4-g12-4082134d8c6b-q7-attempt-010/results/m4-run002-q7-preactivation-4082134d8c6b-attempt-010',
            '/home/ubuntu/wafer-qeq-m4-g12-4082134d8c6b-q7-attempt-010-scratch',
            '/home/ubuntu/waferqeq-q7-unbound-control-4082134d8c6b-attempt-010.txt',
            '/home/ubuntu/wafer-qeq-m4-g12-4082134d8c6b-q7-attempt-010/provenance/qualifications/m4_sparse_multicast_run002_preactivation_v7.json',
            '/home/ubuntu/wafer-qeq-m4-g12-4082134d8c6b-q7-attempt-010/results/m4-v2-run-002'
        )
    },
    [PSCustomObject]@{
        Label = 'superseded G13 Attempt011'
        Expected = '47398bfa9bc8bb86499afc78a199a99f9ff385575d81f82bf68986283db9a5c5'
        Paths = [string[]] @(
            '/home/ubuntu/wafer-qeq-m4-q7-package-63b7b66052e0-attempt-011',
            '/home/ubuntu/wafer-qeq-m4-g13-63b7b66052e0-q7-attempt-011',
            '/home/ubuntu/wafer-qeq-m4-g13-63b7b66052e0-q7-attempt-011/results/m4-run002-q7-preactivation-63b7b66052e0-attempt-011',
            '/home/ubuntu/wafer-qeq-m4-g13-63b7b66052e0-q7-attempt-011-scratch',
            '/home/ubuntu/waferqeq-q7-unbound-control-63b7b66052e0-attempt-011.txt',
            '/home/ubuntu/wafer-qeq-m4-g13-63b7b66052e0-q7-attempt-011/provenance/qualifications/m4_sparse_multicast_run002_preactivation_v7.json',
            '/home/ubuntu/wafer-qeq-m4-g13-63b7b66052e0-q7-attempt-011/results/m4-v2-run-002'
        )
    }
)
foreach ($contract in $absenceDigestContracts) {
    $digestPayload = New-Object Text.StringBuilder
    foreach ($path in $contract.Paths) {
        [void] $digestPayload.Append("absent|true|$path`n")
    }
    $observedDigest = Get-TransportHarnessSha256 ($HarnessUtf8.GetBytes($digestPayload.ToString()))
    if ($observedDigest -cne $contract.Expected) {
        Stop-TransportHarness "$($contract.Label) exact shell-order absence digest self-test differs"
    }
}
$attempt010DigestRoleNeedle = @'
        [
            "attempt010_package",
            "attempt010_root",
            "attempt010_evidence",
            "attempt010_scratch",
            "attempt010_control",
            "attempt010_q7",
            "attempt010_run002_results",
        ],
'@
$g13DigestRoleNeedle = @'
        [
            "superseded_g13_attempt011_package",
            "superseded_g13_attempt011_root",
            "superseded_g13_attempt011_evidence",
            "superseded_g13_attempt011_scratch",
            "superseded_g13_attempt011_control",
            "superseded_g13_attempt011_q7",
            "superseded_g13_attempt011_run002_results",
        ],
'@
Assert-TransportHarnessCount $templateText $attempt010DigestRoleNeedle 1 'Attempt010 exact shell-order digest roles'
Assert-TransportHarnessCount $templateText $g13DigestRoleNeedle 1 'G13 exact shell-order digest roles'
Assert-TransportHarnessCount $templateText '"attempt011_namespace_write_performed_before_observation": False,' 1 'current Attempt011 namespace-write authority key'
Assert-TransportHarnessCount $templateText '"schema": "waferqeq.m4-run002-q7-attempt011-integrated-readonly-prewrite.v1",' 1 'current Attempt011 prewrite schema'
Assert-TransportHarnessCount $templateText '"schema": "waferqeq.m4-run002-q7-attempt011-integrated-readonly-bracket-completion.v1",' 1 'current Attempt011 completion schema'
Assert-TransportHarnessCount $templateText '"qualification_namespace":{"attempt":11,"series":"q7"}' 1 'current Attempt011 post-success namespace grep'
Assert-TransportHarnessCount $templateText 'namespace.get("attempt") != 11' 1 'current Attempt011 terminal namespace scalar'
Assert-TransportHarnessCount $controllerText '[long] $namespace[''attempt''] -ne 11L' 1 'controller Attempt011 namespace scalar'
Assert-TransportHarnessCount $controllerText "`$namespace['series'] -cne 'q7'" 1 'controller Q7 namespace series'
foreach ($staleCurrentSurface in @(
    '"attempt010_namespace_write_performed_before_observation": False,',
    '"schema": "waferqeq.m4-run002-q7-attempt010-integrated-readonly-prewrite.v1",',
    '"schema": "waferqeq.m4-run002-q7-attempt010-integrated-readonly-bracket-completion.v1",',
    '"qualification_namespace":{"attempt":10,"series":"q7"}',
    'namespace.get("attempt") != 10'
)) {
    Assert-TransportHarnessCount $templateText $staleCurrentSurface 0 "stale current template surface $staleCurrentSurface"
}
Assert-TransportHarnessCount $controllerText '[long] $namespace[''attempt''] -ne 10L' 0 'stale controller namespace scalar'
foreach ($activeTemplateBinding in @(
    "readonly PACKAGE='/home/ubuntu/wafer-qeq-m4-q7-package-dcddfd803a2a-attempt-011'",
    "readonly ROOT='/home/ubuntu/wafer-qeq-m4-g14-dcddfd803a2a-q7-attempt-011'",
    'readonly EVIDENCE="${ROOT}/results/m4-run002-q7-preactivation-dcddfd803a2a-attempt-011"',
    "readonly UNBOUND='/home/ubuntu/waferqeq-q7-unbound-control-dcddfd803a2a-attempt-011.txt'"
)) {
    Assert-TransportHarnessCount $templateText $activeTemplateBinding 1 "active template namespace binding $activeTemplateBinding"
}
foreach ($activeControllerBinding in @(
    "`$RetrievedOutputName = 'm4_sparse_multicast_run002_preactivation_v7.attempt-011.g14-retrieved-v1.json'",
    "`$ExpectedPackagePath = '/home/ubuntu/wafer-qeq-m4-q7-package-dcddfd803a2a-attempt-011'",
    "`$ExpectedRoot = '/home/ubuntu/wafer-qeq-m4-g14-dcddfd803a2a-q7-attempt-011'",
    "`$ExpectedEvidence = `$ExpectedRoot + '/results/m4-run002-q7-preactivation-dcddfd803a2a-attempt-011'",
    "`$ExpectedHostEvidencePath = 'results/m4-run002-q7-preactivation-dcddfd803a2a-attempt-011/records/host-machine-identity.json'",
    "`$ExpectedControlPath = '/home/ubuntu/waferqeq-q7-unbound-control-dcddfd803a2a-attempt-011.txt'"
)) {
    Assert-TransportHarnessCount $controllerText $activeControllerBinding 1 "active controller namespace binding $activeControllerBinding"
}
Assert-TransportHarnessCount $templateText '/usr/bin/bash --noprofile --norc "${QUALIFIER}" "${BUILDER}"' 1 'sole qualifier call'
Assert-TransportHarnessCount $templateText 'verify_remote_host_identity' 5 'identity verifier definition/calls'
Assert-TransportHarnessCount $templateText 'verify_unlaunched_attempt010_absences' 5 'Attempt010 absence verifier definition/calls'
Assert-TransportHarnessCount $templateText 'verify_superseded_g13_attempt011_absences' 5 'G13 absence verifier definition/calls'

$firstWriteOffset = $templateText.IndexOf('/usr/bin/mkdir -m 700 -- "${PACKAGE}"', [StringComparison]::Ordinal)
$firstIdentityOffset = $templateText.IndexOf('[[ "$(/usr/bin/id -un)" == ''ubuntu'' ]]', [StringComparison]::Ordinal)
$firstRemoteIdentityOffset = $templateText.IndexOf("`nverify_remote_host_identity`n", $firstIdentityOffset, [StringComparison]::Ordinal)
$attempt010BeforeOffset = $templateText.IndexOf('UNLAUNCHED_ATTEMPT010_ABSENCE_BEFORE=', [StringComparison]::Ordinal)
$g13BeforeOffset = $templateText.IndexOf('SUPERSEDED_G13_ATTEMPT011_ABSENCE_BEFORE=', [StringComparison]::Ordinal)
if (
    $firstIdentityOffset -lt 0 -or
    $firstRemoteIdentityOffset -le $firstIdentityOffset -or
    $attempt010BeforeOffset -le $firstRemoteIdentityOffset -or
    $g13BeforeOffset -le $attempt010BeforeOffset -or
    $firstWriteOffset -le $g13BeforeOffset
) {
    Stop-TransportHarness 'prewrite identity/absence/first-write chronology differs'
}

$qualifierOffset = $templateText.IndexOf('/usr/bin/bash --noprofile --norc "${QUALIFIER}" "${BUILDER}"', [StringComparison]::Ordinal)
$prelaunchOffset = $templateText.LastIndexOf("/usr/bin/printf 'ATTEMPT011_PRELAUNCH_OK", [StringComparison]::Ordinal)
$secondIdentityOffset = $templateText.LastIndexOf("`nverify_remote_host_identity`n", $qualifierOffset, [StringComparison]::Ordinal)
$secondAttempt010Offset = $templateText.LastIndexOf("`nverify_unlaunched_attempt010_absences`n", $qualifierOffset, [StringComparison]::Ordinal)
$secondG13Offset = $templateText.LastIndexOf("`nverify_superseded_g13_attempt011_absences`n", $qualifierOffset, [StringComparison]::Ordinal)
$secondProcessOffset = $templateText.LastIndexOf("`nverify_no_prohibited_processes`n", $qualifierOffset, [StringComparison]::Ordinal)
$secondUtcOffset = $templateText.LastIndexOf("`nverify_utc_window`n", $qualifierOffset, [StringComparison]::Ordinal)
if (
    $qualifierOffset -lt 0 -or
    $secondIdentityOffset -lt $firstWriteOffset -or
    $secondAttempt010Offset -le $secondIdentityOffset -or
    $secondG13Offset -le $secondAttempt010Offset -or
    $secondProcessOffset -le $secondG13Offset -or
    $secondUtcOffset -le $secondProcessOffset -or
    $prelaunchOffset -le $secondUtcOffset -or
    $qualifierOffset -le $prelaunchOffset
) {
    Stop-TransportHarness 'immediate prequalifier identity/absence/process/time chronology differs'
}
$postAttempt010Offset = $templateText.IndexOf('UNLAUNCHED_ATTEMPT010_ABSENCE_AFTER=', $qualifierOffset, [StringComparison]::Ordinal)
$postG13Offset = $templateText.IndexOf('SUPERSEDED_G13_ATTEMPT011_ABSENCE_AFTER=', $qualifierOffset, [StringComparison]::Ordinal)
if ($postAttempt010Offset -le $qualifierOffset -or $postG13Offset -le $postAttempt010Offset) {
    Stop-TransportHarness 'postqualification historical absence checks differ'
}
foreach ($forbiddenMutation in @(
    '/usr/bin/mkdir -m 700 -- "${SUPERSEDED_G13_ATTEMPT011',
    '/usr/bin/rm ',
    'rm -',
    'scp ',
    'sftp ',
    'ssh '
)) {
    if ($templateText.Contains($forbiddenMutation)) {
        Stop-TransportHarness "template contains forbidden mutation/transport: $forbiddenMutation"
    }
}

# Dot-source definitions only. HarnessDefinitions returns before materialize,
# audit, Launch, file publication, or any Process.Start path.
. $HarnessControllerPath -Mode HarnessDefinitions

[byte[]] $equalityReference = [byte[]] (0..32)
[byte[]] $equalityCopy = $equalityReference.Clone()
Assert-TransportHarnessBytesEqual $equalityReference $equalityCopy 'harness equal-array acceptance'
Assert-ByteArraysEqual $equalityReference $equalityCopy 'controller equal-array acceptance'
$equalityImplementations = @(
    [PSCustomObject]@{
        Name = 'harness'
        Call = { param([byte[]] $Expected, [byte[]] $Observed, [string] $Label) Assert-TransportHarnessBytesEqual $Expected $Observed $Label }
        ContentError = 'byte content differs'
        LengthError = 'byte length differs'
    },
    [PSCustomObject]@{
        Name = 'controller'
        Call = { param([byte[]] $Expected, [byte[]] $Observed, [string] $Label) Assert-ByteArraysEqual $Expected $Observed $Label }
        ContentError = 'byte content differs'
        LengthError = 'length differs'
    }
)
foreach ($implementation in $equalityImplementations) {
    $rejectedContent = 0
    foreach ($target in @(0, 16, 32)) {
        [byte[]] $candidate = $equalityReference.Clone()
        $candidate[$target] = [byte] ($candidate[$target] -bxor 0xff)
        try {
            & $implementation.Call $equalityReference $candidate "$($implementation.Name) adversarial byte $target"
        }
        catch {
            if ($_.Exception.Message.IndexOf($implementation.ContentError, [StringComparison]::Ordinal) -lt 0) {
                Stop-TransportHarness "$($implementation.Name) unexpected content-mismatch failure: $($_.Exception.Message)"
            }
            $rejectedContent++
        }
    }
    if ($rejectedContent -ne 3) {
        Stop-TransportHarness "$($implementation.Name) did not reject first/middle/last byte changes"
    }
    [byte[]] $shortCandidate = $equalityReference[0..31]
    $rejectedLength = $false
    try {
        & $implementation.Call $equalityReference $shortCandidate "$($implementation.Name) adversarial length"
    }
    catch {
        if ($_.Exception.Message.IndexOf($implementation.LengthError, [StringComparison]::Ordinal) -lt 0) {
            Stop-TransportHarness "$($implementation.Name) unexpected length-mismatch failure: $($_.Exception.Message)"
        }
        $rejectedLength = $true
    }
    if (-not $rejectedLength) {
        Stop-TransportHarness "$($implementation.Name) did not reject a length mismatch"
    }
}
foreach ($accepted in @(
    [DateTime]::new(2026, 9, 2, 0, 0, 0, [DateTimeKind]::Utc),
    [DateTime]::new(2026, 9, 4, 23, 59, 59, [DateTimeKind]::Utc)
)) {
    Assert-LocalLaunchUtc $accepted
}
$rejected = 0
foreach ($rejectedValue in @(
    [DateTime]::new(2026, 9, 1, 23, 59, 59, [DateTimeKind]::Utc),
    [DateTime]::new(2026, 9, 5, 0, 0, 0, [DateTimeKind]::Utc),
    [DateTime]::new(2026, 9, 3, 12, 0, 0, [DateTimeKind]::Local),
    [DateTime]::new(2026, 9, 3, 12, 0, 0, [DateTimeKind]::Unspecified)
)) {
    try {
        Assert-LocalLaunchUtc $rejectedValue
    }
    catch {
        $rejected++
    }
}
if ($rejected -ne 4) {
    Stop-TransportHarness 'local UTC rejection matrix differs'
}

Assert-TransportHarnessBytesEqual $harnessSelfBefore ([IO.File]::ReadAllBytes($HarnessSelfPath)) 'harness self-custody'
if ((Get-TransportHarnessSha256 ([IO.File]::ReadAllBytes($HarnessSelfPath))) -cne $harnessSelfShaBefore) {
    Stop-TransportHarness 'harness self hash changed'
}
Assert-TransportHarnessBytesEqual $controllerBytes ([IO.File]::ReadAllBytes($HarnessControllerPath)) 'controller post-audit custody'
Assert-TransportHarnessBytesEqual $templateBytes ([IO.File]::ReadAllBytes($HarnessTemplatePath)) 'template post-audit custody'
Assert-TransportHarnessBytesEqual $materializedBytes ([IO.File]::ReadAllBytes($HarnessMaterializedPath)) 'materialized post-audit custody'
Assert-TransportHarnessBytesEqual $packageBytes ([IO.File]::ReadAllBytes($HarnessPackagePath)) 'package post-audit custody'
Assert-TransportHarnessBytesEqual $knownHostsBytes ([IO.File]::ReadAllBytes($HarnessKnownHostsPath)) 'known-hosts post-audit custody'

Write-Output 'Q7_ATTEMPT011_G14_TRANSPORT_LOCAL_HARNESS_PASS'
Write-Output 'SEQUENCE_EQUAL_BYTE_EQUALITY_ADVERSARIAL_PASS'
Write-Output 'ZERO_ARGUMENT_PROCESS_START_AST_ADVERSARIAL_PASS'
Write-Output 'NETWORK_ACCESSED=false'
Write-Output 'SSH_EXECUTED=false'
Write-Output 'PROCESS_STARTED=false'
