import datetime as dt
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil

ROOT=Path(__file__).resolve().parent
BUILD=ROOT.parent/'openmm_reference_repair_20261002_v1'
spec=importlib.util.spec_from_file_location('bounded_guard',ROOT.parent/'conp_setup_force_repair_20261002_v1/guard.py')
G=importlib.util.module_from_spec(spec);spec.loader.exec_module(G)
G.ROOT=ROOT;G.TC=ROOT/'compiler-cache';G.END=dt.datetime.fromisoformat('2026-10-02T07:30:00+00:00')

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    assert (G.END-G.now()).total_seconds()>6180
    assert shutil.disk_usage(ROOT).free>10*1024**3
    assert G.guard_free()>5*1024**3
    assert json.loads((BUILD/'RESULTS.json').read_text())['all_passed']
    pro=json.loads((ROOT/'protocol.json').read_text())
    hashes={p.name:sha(p) for p in [ROOT/'protocol.json',ROOT/'response.cpp',ROOT/'run.py',BUILD/'RESULTS.json']}
    with (ROOT/'ADMISSION.json').open('x',encoding='utf-8') as f:json.dump({'utc':G.now().isoformat(),'hashes':hashes,'bound_seconds':6180,'remaining_seconds':(G.END-G.now()).total_seconds()},f,indent=2)
    zig=ROOT.parent/'conp_native_reproduction_20261002_v1/toolchain/zig-x86_64-windows-0.16.0/zig.exe'
    binaries={}
    for variant in ['original','repaired']:
        source=BUILD/('source-pristine' if variant=='original' else 'source-repaired')
        lib=BUILD/('build-'+variant)/'libOpenMM_static.a';exe=ROOT/('response-'+variant+'.exe')
        args=[zig,'c++','-O2','-DNDEBUG','-fno-fast-math','-ffp-contract=off','-std=c++11','-Wno-nullability-completeness','-DOPENMM_USE_STATIC_LIBRARIES']
        args+=['-I'+str(source/s) for s in ['openmmapi/include','olla/include','include','serialization/include']]
        args+=[ROOT/'response.cpp',lib,'-pthread','-o',exe]
        G.run('compile-'+variant,args,180,cwd=ROOT)
        binaries[variant]={'path':exe.name,'sha256':sha(exe),'library_sha256':sha(lib)}
    jobs=[]
    for n in pro['grid']['n']:
        for scale in pro['grid']['increment_over_tolerance']:
            for arm in pro['grid']['arms']:
                variant,method=arm.split('-')
                for mode in pro['grid']['modes']:
                    name=f'n{n}-delta{scale}-{arm}-{mode}'
                    exe=ROOT/binaries[variant]['path']
                    assert sha(exe)==binaries[variant]['sha256'] and sha(ROOT/'protocol.json')==hashes['protocol.json']
                    assert G.guard_free()>2*1024**3
                    assert sum(p.stat().st_size for p in ROOT.rglob('*') if p.is_file())<1024**3
                    G.run(name,[exe,name,str(n),str(scale),method,mode],180 if n==128 else 90,cwd=ROOT)
                    jobs.append(name)
    assert len(jobs)==36
    with (ROOT/'COHORT_COMPLETE.json').open('x',encoding='utf-8') as f:json.dump({'utc':G.now().isoformat(),'count':len(jobs),'charge_endpoints':324,'jobs':jobs,'binaries':binaries,'hashes':hashes},f,indent=2)
    print('36 STATIC RESPONSE SEQUENCES COMPLETE',flush=True)

if __name__=='__main__':main()
