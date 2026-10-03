"""Matched original/diagnostic CPU plugins; only the stopping exit differs."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import subprocess
import time
import zipfile
import openmm as mm

started=time.monotonic();P=Path
with zipfile.ZipFile('cpu-source-v1.zip') as z:
    manifest=json.loads(z.read('MANIFEST.json'))
    for name,sha in manifest.items():assert hashlib.sha256(z.read(name)).hexdigest()==sha
    z.extractall('source')
site=P(mm.__file__).parent.parent;inc=site/'OpenMM.libs/include';lib=site/'OpenMM.libs/lib'
source=P('source/platforms/cpu/src');obj=P('objects');obj.mkdir()
original=source/'CpuConstantPotentialForce.cpp'
text=original.read_text()
needle='''        if (error <= errorTarget) {
            converged = true;
            break;
        }

        // Evaluate the scalar 1 / (qStep^T A qStep).'''
replacement='''        // Diagnostic repair: a small A*p is not a residual certificate.
        // A degenerate step is failure, never successful convergence.
        if (!(error > 0.0f) || !std::isfinite(error)) {
            break;
        }

        // Evaluate the scalar 1 / (qStep^T A qStep).'''
assert text.count(needle)==1
text=text.replace(needle,replacement)
needle2='''        paramScale = 1.0f / paramScale;'''
assert text.count(needle2)==1
text=text.replace(needle2,'''        if (!(paramScale > 0.0f) || !std::isfinite(paramScale)) {
            break;
        }
        paramScale = 1.0f / paramScale;''')
fixed=P('CpuConstantPotentialForce-fixed.cpp');fixed.write_text(text)
common=['g++','-c','-fPIC','-O3','-DNDEBUG','-pthread','-std=c++17','-fno-fast-math','-ffp-contract=off',
        '-DOPENMM_CPU_BUILDING_SHARED_LIBRARY','-I.','-I'+str(inc),'-I'+str(inc/'openmm/reference'),
        '-I'+str(P('source/platforms/cpu/include')),'-I'+str(source),'-Isource/libraries/jama/include']
jobs=[]
for p in sorted(source.glob('*.cpp'))+[fixed]:
    flags=['-msse4.1']
    if p.stem.endswith('Avx2'):flags=['-mavx2','-mfma']
    elif p.stem.endswith('Avx'):flags=['-mavx']
    output=obj/(p.stem+'.o')
    jobs.append((p,output,common+flags+[str(p),'-o',str(output)]))

def compile_one(job):
    p,out,command=job
    start=time.monotonic()
    r=subprocess.run(command,capture_output=True,text=True,timeout=120)
    record={'source':str(p),'command':command,'returncode':r.returncode,'seconds':time.monotonic()-start,
            'stdout':r.stdout,'stderr':r.stderr}
    with P(p.stem+'-compile.json').open('x') as f:json.dump(record,f,indent=2)
    if r.returncode:raise RuntimeError(p.name+': '+r.stderr[-3000:])
    print(json.dumps({'compiled':p.name,'seconds':record['seconds']}),flush=True)
    return out

with ThreadPoolExecutor(max_workers=2) as pool:outputs=list(pool.map(compile_one,jobs))
links=[]
for variant in ['original','fixed']:
    chosen=[o for o in outputs if o.stem not in ['CpuConstantPotentialForce','CpuConstantPotentialForce-fixed']]
    chosen.append(obj/('CpuConstantPotentialForce.o' if variant=='original' else 'CpuConstantPotentialForce-fixed.o'))
    plugin=P(variant);plugin.mkdir()
    target=plugin/'libOpenMMCPU.so'
    cmd=['g++','-shared','-pthread',*map(str,chosen),'-L'+str(lib),'-lOpenMM','-Wl,-rpath,'+str(lib),'-o',str(target)]
    r=subprocess.run(cmd,capture_output=True,text=True,timeout=30)
    assert r.returncode==0,r.stderr
    links.append({'variant':variant,'command':cmd,'sha256':hashlib.sha256(target.read_bytes()).hexdigest(),
                  'bytes':target.stat().st_size})
    # Unmodified official PME plugin, needed by CPU platform's reciprocal kernel.
    pme=lib/'plugins/libOpenMMPME.so'
    (plugin/'libOpenMMPME.so').symlink_to(pme)
with P('build.json').open('x') as f:json.dump({'links':links,'seconds':time.monotonic()-started,
     'patch_scope':'Only the secondary A*p convergence exit and denominator breakdown check; no claim of full production validation',
     'source_sha256':manifest[str(original.relative_to('source')).replace('\\','/')],
     'patched_source_sha256':hashlib.sha256(fixed.read_bytes()).hexdigest()},f,indent=2)
print(json.dumps({'seconds':time.monotonic()-started,'links':links}),flush=True)
