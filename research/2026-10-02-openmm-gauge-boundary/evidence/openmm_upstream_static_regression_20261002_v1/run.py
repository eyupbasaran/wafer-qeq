"""Predeclared static upstream groups, bounded independently without reruns."""
import datetime as dt
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil

ROOT=Path(__file__).resolve().parent;W=ROOT.parent
BUILD=W/'openmm_reference_repair_20261002_v1'
spec=importlib.util.spec_from_file_location('bounded_guard',W/'conp_setup_force_repair_20261002_v1/guard.py')
G=importlib.util.module_from_spec(spec);spec.loader.exec_module(G)
G.ROOT=ROOT;G.TC=ROOT/'compiler-cache';G.END=dt.datetime.fromisoformat('2026-10-02T08:15:00+00:00')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    protocol=json.loads((ROOT/'protocol.json').read_text())
    assert (W/'openmm_official_response_challenge_20261002_v1/COHORT_COMPLETE.json').exists(),'No overlapping native cohorts'
    assert (G.END-G.now()).total_seconds()>4560
    assert G.guard_free()>5*1024**3 and shutil.disk_usage(ROOT).free>14*1024**3
    assert sha(BUILD/'guarded-exit.patch')==protocol['patch_sha256']
    source_files=['tests/TestConstantPotentialForce.h','platforms/reference/tests/TestReferenceConstantPotentialForce.cpp',
                  'platforms/reference/tests/ReferenceTests.h','tests/conp_bond_indices.dat','tests/conp_positions.dat',
                  'tests/conp_ref_charges.dat','tests/conp_ref_charges_tf.dat']
    sources={}
    for rel in source_files:
        a=BUILD/'source-pristine'/rel;b=BUILD/'source-repaired'/rel
        assert sha(a)==sha(b);sources[rel]=sha(a)
    hashes={p.name:sha(p) for p in [ROOT/'protocol.json',ROOT/'dispatcher.cpp',ROOT/'run.py']}
    with (ROOT/'ADMISSION.json').open('x',encoding='utf-8') as f:
        json.dump({'utc':G.now().isoformat(),'bound_seconds':4560,'hashes':hashes,'unchanged_test_sources':sources},f,indent=2)
    zig=W/'conp_native_reproduction_20261002_v1/toolchain/zig-x86_64-windows-0.16.0/zig.exe'
    binaries={}
    for variant in protocol['variants']:
        source=BUILD/('source-pristine' if variant=='original' else 'source-repaired')
        lib=BUILD/('build-'+variant)/'libOpenMM_static.a';exe=ROOT/('static-tests-'+variant+'.exe')
        args=[zig,'c++','-O2','-DNDEBUG','-fno-fast-math','-ffp-contract=off','-std=c++11',
              '-Wno-nullability-completeness','-DOPENMM_USE_STATIC_LIBRARIES']
        args+=['-I'+str(source/rel) for rel in ['openmmapi/include','olla/include','include','serialization/include',
                    'platforms/reference/include','platforms/reference/tests','tests','libraries/sfmt/include']]
        args+=[ROOT/'dispatcher.cpp',lib,'-pthread','-o',exe]
        G.run('compile-'+variant,args,180,cwd=ROOT)
        binaries[variant]={'path':exe.name,'sha256':sha(exe),'library_sha256':sha(lib)}
    outcomes=[]
    for variant in protocol['variants']:
        for group in protocol['groups']:
            assert sha(ROOT/'protocol.json')==hashes['protocol.json']
            exe=ROOT/binaries[variant]['path'];assert sha(exe)==binaries[variant]['sha256']
            assert sum(p.stat().st_size for p in ROOT.rglob('*') if p.is_file())<2*1024**3
            name=variant+'-'+group;seconds=120 if group=='common' else 600 if group=='matrix' else 240
            try:
                G.run(name,[exe,group],seconds,cwd=ROOT)
                outcomes.append({'name':name,'status':'completed_pass'})
            except RuntimeError as e:
                receipt=ROOT/(name+'.json')
                if not receipt.exists():raise
                data=json.loads(receipt.read_text())
                if data.get('guard_failure') or data.get('cleanup_incomplete'):raise
                outcomes.append({'name':name,'status':'completed_failure','exception':str(e)})
    result={'utc':G.now().isoformat(),'outcomes':outcomes,'binaries':binaries,'hashes':hashes,'all_groups_passed':all(r['status']=='completed_pass' for r in outcomes),
            'scope':'Restricted static subset with unchanged upstream assertions, not whole suite or production patch validation'}
    with (ROOT/'COHORT_COMPLETE.json').open('x',encoding='utf-8') as f:json.dump(result,f,indent=2)
    print(json.dumps(result),flush=True)
if __name__=='__main__':main()
