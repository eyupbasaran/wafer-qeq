"""Matched baseline / zero-contribution builds, preserving the frozen solver."""
import hashlib
import json
from pathlib import Path
import subprocess
import time
import zipfile

P = Path
ROOT = P('/run/qeq-openmm-20261003-v2')
BUILD = ROOT/'cpu-build-v2'
PROJECTED = ROOT/'cpu-projected-build-v1'
records = []

def run(command, label, bound=60):
    start = time.monotonic()
    r = subprocess.run(command, capture_output=True, text=True, timeout=bound)
    rec = {'label':label,'command':command,'returncode':r.returncode,
           'seconds':time.monotonic()-start,'stdout':r.stdout,'stderr':r.stderr}
    with P(label+'-command.json').open('x') as f:
        json.dump(rec, f, indent=2)
    assert r.returncode == 0, r.stderr
    records.append(rec)

with zipfile.ZipFile('pme-source-v1.zip') as z:
    manifest = json.loads(z.read('MANIFEST.json'))
    for name, sha in manifest.items():
        assert hashlib.sha256(z.read(name)).hexdigest() == sha
    z.extractall('source')

original = (BUILD/'source/platforms/cpu/include/CpuConstantPotentialForceFvec.h').read_text()
needle = '        derivatives[4 * iiArray[k]] += blockAtomDerivativesArray[k];'
assert original.count(needle) == 1
safe = original.replace(needle, '        if (iiArray[k] >= 0)\n    '+needle)
zero = safe
needle = '    bool iiIncludeAny = any(iiInclude);'
assert zero.count(needle) == 1
zero = zero.replace(needle, needle+'''
    const bool blockChargeAny = any(blockAtomCharge != FVEC(0.0f));
    if (!iiIncludeAny && !blockChargeAny)
        return;
''')
needle = '''        int atom = neighbors.getNeighbor();

        FVEC dx, dy, dz, r2;'''
# The same neighborhood pattern exists in force and derivative code. Restrict
# this replacement to the derivative implementation, leaving physical forces unchanged.
offset = zero.index('void CpuConstantPotentialForceFvec<FVEC, IVEC>::getDerivativesBlockImpl')
prefix, body = zero[:offset], zero[offset:]
assert body.count(needle) == 1
body = body.replace(needle, '''        int atom = neighbors.getNeighbor();
        const bool neighborIsElectrode = sysToElec[atom] != -1;
        if ((!iiIncludeAny || posq[4*atom+3] == 0.0f) &&
            (!neighborIsElectrode || !blockChargeAny))
            continue;

        FVEC dx, dy, dz, r2;''')
zero = prefix+body
cpu_objects = {}
for name, header in [('safe', safe), ('direct-zero', zero)]:
    directory = P(name)
    directory.mkdir()
    (directory/'CpuConstantPotentialForceFvec.h').write_text(header)
    selected = {}
    for stem in ['CpuConstantPotentialForceVec4','CpuConstantPotentialForceAvx','CpuConstantPotentialForceAvx2','CpuConstantPotentialForceFvec']:
        cmd = json.loads((BUILD/(stem+'-compile.json')).read_text())['command']
        cmd = [('-I'+str(BUILD/a[2:])) if a.startswith('-I') and not P(a[2:]).is_absolute() else a for a in cmd]
        cmd.insert(1, '-I'+str(directory.resolve()))
        output = directory/(stem+'.o')
        cmd[-3:] = [str(BUILD/'source/platforms/cpu/src'/(stem+'.cpp')), '-o', str(output)]
        run(cmd, name+'-'+stem)
        selected[stem] = str(output.resolve())
    link = next(r for r in json.loads((PROJECTED/'build.json').read_text()) if r['variant']=='projected-homogeneous')['link']
    link = [(selected[P(a).stem] if P(a).stem in selected else str(PROJECTED/a) if a=='projected-homogeneous.o' else a) for a in link]
    link[-1] = str(directory/'libOpenMMCPU.so')
    run(link, name+'-link')
    cpu_objects[name] = directory/'libOpenMMCPU.so'

site = ROOT/'site/OpenMM.libs'
pme_source = P('source/plugins/cpupme/src')
common = ['g++','-c','-fPIC','-O3','-DNDEBUG','-pthread','-std=c++17','-msse4.1',
          '-fno-fast-math','-ffp-contract=off','-DOPENMM_PME_BUILDING_SHARED_LIBRARY',
          '-I'+str(site/'include'),'-I'+str(site/'include/openmm/reference'),
          '-I'+str(pme_source),'-Isource/plugins/cpupme/include','-Isource/libraries/pocketfft/include']
factory = P('pme-factory.o')
run(common+[str(pme_source/'CpuPmeKernelFactory.cpp'),'-o',str(factory)], 'pme-factory')
pme_libraries = {}
for name in ['original','zero']:
    text = (pme_source/'CpuPmeKernels.cpp').read_text()
    if name == 'zero':
        needle = '''        for (int i = start; i < end; ++i) {
            // Find the position relative to the nearest grid point.'''
        assert text.count(needle) == 1
        text = text.replace(needle, '''        for (int i = start; i < end; ++i) {
            // Exact zero sources contribute nothing to charge spreading. Retain
            // the original nonfinite-coordinate path rather than hiding it.
            if (posq[4*i+3] == 0.0f && std::isfinite(posq[4*i]) &&
                std::isfinite(posq[4*i+1]) && std::isfinite(posq[4*i+2]))
                continue;
            // Find the position relative to the nearest grid point.''')
    source = P('pme-'+name+'.cpp')
    source.write_text(text)
    output = P('pme-'+name+'.o')
    run(common+[str(source),'-o',str(output)], 'pme-'+name, 90)
    target = P('pme-'+name+'.so')
    run(['g++','-shared','-pthread',str(factory),str(output),'-L'+str(site/'lib'),'-lOpenMM',
         '-Wl,-rpath,'+str(site/'lib'),'-o',str(target)], 'pme-'+name+'-link')
    pme_libraries[name] = target

methods = {}
for name, cpu, pme in [('baseline','safe','original'),('direct-zero','direct-zero','original'),('all-zero','direct-zero','zero')]:
    directory = P('plugins')/name
    directory.mkdir(parents=True)
    for filename, path in [('libOpenMMCPU.so',cpu_objects[cpu]),('libOpenMMPME.so',pme_libraries[pme])]:
        (directory/filename).symlink_to(path.resolve())
    methods[name] = {'plugin_directory':str(directory.resolve()),
        'cpu_sha256':hashlib.sha256(cpu_objects[cpu].read_bytes()).hexdigest(),
        'pme_sha256':hashlib.sha256(pme_libraries[pme].read_bytes()).hexdigest()}
with P('build.json').open('x') as f:
    json.dump({'methods':methods,'commands':records,'source_manifest':manifest,
        'frozen_solver_source_sha256':hashlib.sha256((PROJECTED/'projected-homogeneous.cpp').read_bytes()).hexdigest()}, f, indent=2)
print(json.dumps(methods), flush=True)
