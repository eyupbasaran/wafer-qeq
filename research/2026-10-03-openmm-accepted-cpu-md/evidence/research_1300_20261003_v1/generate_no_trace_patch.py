"""Export the measured tracing-removal transform without changing old patches."""
import difflib
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
before = HERE/'cpu-projected-build-v1-capture/files/projected-homogeneous.cpp'
after = HERE/'cpu-production-md-build-v1-capture/files/accurate-no-trace.cpp'
upstream = 'platforms/cpu/src/CpuConstantPotentialForce.cpp'
out = HERE/'research-no-trace-patch-v1'
out.mkdir(exist_ok=False)
patch = out/'04-no-hot-path-tracing.patch'
text = ''.join(difflib.unified_diff(before.read_text().splitlines(keepends=True),
    after.read_text().splitlines(keepends=True),fromfile='a/'+upstream,tofile='b/'+upstream,n=3))
assert text and 'traceEndpoint' in text
with patch.open('x',newline='\n') as f:
    f.write(text)
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
manifest = {
    'upstream_revision':'b399af4725573963b46d6c1083fdcf7a37615857',
    'patch':patch.name,'patch_sha256':sha(patch),'source_path':upstream,
    'before_sha256':sha(before),'after_sha256':sha(after),
    'application_order':'01-instrumented-accurate-control.patch, then04. Apply02-exact-zero-work.patch only to the optimized arm. Both arms retain the same safe scatter prerequisite in01.',
    'not_combined_with':'03-deterministic-direct-derivatives.patch was not used in the continuous CPU1/PME1 MD campaign. A combined four-thread/no-trace build is not claimed.',
    'effect':'Remove endpoint tracing, redundant diagnostic derivative evaluation, stderr logging and success-path gradient file writes. Keep all true-native acceptance gates, recurrence, source restoration, caps and failed-q evidence.',
    'tested_build':'cpu-production-md-build-v1-capture/files/build.json',
    'scope':'Exact exported transform used by the measured partial-link research build; not a clean full-tree build qualification or an upstream-reviewed release.',
}
with (out/'MANIFEST.json').open('x') as f:
    json.dump(manifest,f,indent=2)
print(json.dumps(manifest,indent=2))
