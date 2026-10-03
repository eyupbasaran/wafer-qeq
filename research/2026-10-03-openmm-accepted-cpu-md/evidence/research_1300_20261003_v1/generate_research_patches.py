"""Mechanical source diffs separating numerical repair, work elision and scheduling."""
import difflib
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
PRISTINE = HERE.parent/'openmm_reference_repair_20261002_v1/source-pristine'
ZERO = HERE/'cpu-zero-work-build-v1-capture/files'
PROJECTED = HERE/'cpu-projected-build-v1-capture/files'
DET = HERE/'cpu-deterministic-build-v1-capture/files'
out = HERE/'research-patches-v1'
out.mkdir(exist_ok=False)
names = {
    'cpp':'platforms/cpu/src/CpuConstantPotentialForce.cpp',
    'header':'platforms/cpu/include/CpuConstantPotentialForceFvec.h',
    'pme':'plugins/cpupme/src/CpuPmeKernels.cpp',
}
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
def diff(before,after,path):
    return ''.join(difflib.unified_diff(before.read_text().splitlines(keepends=True),
        after.read_text().splitlines(keepends=True),fromfile='a/'+path,tofile='b/'+path,n=3))
patches = [
    ('01-instrumented-accurate-control.patch',[
        (PRISTINE/names['cpp'],PROJECTED/'projected-homogeneous.cpp',names['cpp']),
        (PRISTINE/names['header'],ZERO/'safe/CpuConstantPotentialForceFvec.h',names['header'])]),
    ('02-exact-zero-work.patch',[
        (ZERO/'safe/CpuConstantPotentialForceFvec.h',ZERO/'direct-zero/CpuConstantPotentialForceFvec.h',names['header']),
        (ZERO/'pme-original.cpp',ZERO/'pme-zero.cpp',names['pme'])]),
    ('03-deterministic-direct-derivatives.patch',[
        (PROJECTED/'projected-homogeneous.cpp',DET/'deterministic-operator.cpp',names['cpp'])]),
]
manifest = {
    'upstream_revision':'b399af4725573963b46d6c1083fdcf7a37615857',
    'kind':'Instrumented research patch stack, not a reviewed production release or public upstream submission',
    'application_order':['01-instrumented-accurate-control.patch','02-exact-zero-work.patch','03-deterministic-direct-derivatives.patch (optional fixed-thread reproducibility)'],
    'control_definition':'For exact-zero performance comparisons, both arms apply01; only the candidate applies02. Deterministic comparisons apply03 to both arms and pass Context DeterministicForces=true.',
    'unchanged_contracts':['float32 engine/charge arithmetic','PME model/grid/alpha and cutoff','native projected-gradient RMS tolerance1e-4','same force field and charge constraint'],
    'research_limitations':['Trace readback writes native-gradient-NNN.f32 and stderr diagnostics in current directory',
        'Repair caps iterations at256 and false-recursive-gate replacements at16; failed endpoints are not accepted timings',
        'Builds were tested by relinking pinned compatible objects, not a new clean portable full-tree build',
        'Third-party OpenMM copyright/license headers are preserved',
        'No guarantee of bitwise equality for arbitrary models, compilers, hardware or thread counts',
        'Matrix solver may be a faster alternative for small fixed-electrode systems; global fastest-solver claim is not made'],
    'patches':[],
}
assert sha(PRISTINE/names['pme']) == sha(ZERO/'pme-original.cpp')
for filename,changes in patches:
    text = ''.join(diff(before,after,path) for before,after,path in changes)
    assert text
    target = out/filename
    with target.open('x',newline='\n') as f:
        f.write(text)
    manifest['patches'].append({'file':filename,'sha256':sha(target),
        'transforms':[{'path':path,'before_sha256':sha(before),'after_sha256':sha(after)} for before,after,path in changes]})
with (out/'MANIFEST.json').open('x') as f:
    json.dump(manifest,f,indent=2)
print(json.dumps({'out':str(out),'patches':[(p['file'],p['sha256']) for p in manifest['patches']]},indent=2))
