param(
    [Parameter(Mandatory=$true)]
    [ValidatePattern('^[0-9a-f]{64}$')]
    [string]$ManifestSha256
)
$ErrorActionPreference = 'Stop'
$workspace = 'C:/Users/eyupa/Documents/Cerebras 2'
$python = 'C:/Users/eyupa/AppData/Local/Programs/Python/Python311/python.exe'
$review = Join-Path $workspace 'continuation_research_20260911/temporal_source_v1/review'
$retrieved = Join-Path $workspace 'continuation_research_20260911/temporal_source_v1/retrieved'
$watchdog = Join-Path $workspace 'continuation_research_20260910/r1_1000_qeq_v1/local_once.py'
$oldDump = Join-Path $workspace 'continuation_research_20260910/heldout_r1_1000_v1/retrieved/run/state.dump'
if ((Get-FileHash -LiteralPath $watchdog -Algorithm SHA256).Hash.ToLowerInvariant() -ne 'ba3bacba7da9ca563376d4fa24f4d67fb0782a1f9932c20e55198ba32f2734a4') {
    throw 'Qualified local watchdog changed'
}
$pins = @{
    'audit_source.py' = '4275e7d6bcb2205eabebd0fb3810c399086b9e22721bab6c41433e179dee9324'
    'source_history.py' = 'ec30f220d31e8fe06e4ff9ad70b333c9a66265aff6893aa2a07021066edbd913'
    'source_state.py' = 'e3491053d28afa1432dbc9a7c260102795e9b4772e7111e90e116b788e198de6'
}
foreach ($name in $pins.Keys) {
    $actual = (Get-FileHash -LiteralPath (Join-Path $review $name) -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($actual -ne $pins[$name]) { throw "Frozen audit source changed: $name" }
}
foreach ($name in @('actual-v1','launch-v1')) {
    if (Test-Path -LiteralPath (Join-Path $review $name)) { throw "Exclusive output already exists: $name" }
}
& $python -B $watchdog --output (Join-Path $review 'launch-v1') --limit 120 `
    (Join-Path $review 'audit_source.py') --root $retrieved `
    --inventory (Join-Path $retrieved 'manifest.json') --inventory-sha256 $ManifestSha256 `
    --old-dump $oldDump --old-dump-sha256 '7c32bd4f090331bb281486832eedf075a0755d9acb214ffe08f17e7db2897699' `
    --output (Join-Path $review 'actual-v1')
exit $LASTEXITCODE
