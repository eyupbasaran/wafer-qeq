"""One prospective, bounded static water-snapshot cohort with complete controls."""
import datetime as dt
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import re
import shutil
import time
ROOT=Path(__file__).resolve().parent;W=ROOT.parent
BUILD=W/'openmm_reference_repair_20261002_v1';PREVIOUS=W/'openmm_native_residual_readback_20261002_v1'
spec=importlib.util.spec_from_file_location('bounded_guard',W/'local_log_integrity_20261002_v1/guard_v2.py')
G=importlib.util.module_from_spec(spec);spec.loader.exec_module(G)
G.ROOT=ROOT;G.TC=ROOT/'compiler-cache';G.END=dt.datetime.fromisoformat('2026-10-02T08:15:00+00:00')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    started=time.monotonic()
    assert (PREVIOUS/'COHORT_COMPLETE.json').exists(),'No overlapping native science'
    assert json.loads((PREVIOUS/'QUALIFICATION.json').read_text())['all_passed']
    assert json.loads((W/'openmm_upstream_static_regression_20261002_v1/RESULTS.json').read_text())['all_passed']
    assert (G.END-G.now()).total_seconds()>5070 and shutil.disk_usage(ROOT).free>16*1024**3 and G.guard_free()>5*1024**3
    pro=json.loads((ROOT/'protocol.json').read_text())
    hashes={p.name:sha(p) for p in [ROOT/'protocol.json',ROOT/'response.cpp',ROOT/'run.py']}
    bridge=ROOT/'include';bridge.mkdir(exist_ok=False)
    shutil.copyfile(PREVIOUS/'include/ReferenceConstantPotential.h',bridge/'ReferenceConstantPotential.h')
    test_sources={}
    for relative in ['tests/TestConstantPotentialForce.h','platforms/reference/tests/TestReferenceConstantPotentialForce.cpp',
                     'tests/conp_positions.dat','tests/conp_bond_indices.dat','tests/conp_ref_charges.dat','tests/conp_ref_charges_tf.dat']:
        a=BUILD/'source-pristine'/relative;b=BUILD/'source-repaired'/relative
        assert sha(a)==sha(b);test_sources[relative]=sha(a)
    assert time.monotonic()-started<120
    with (ROOT/'ADMISSION.json').open('x',encoding='utf-8') as f:json.dump({'utc':G.now().isoformat(),'hashes':hashes,'bound_seconds':5070,
        'unchanged_upstream_sources':test_sources,'test_only_friend_header_sha256':sha(bridge/'ReferenceConstantPotential.h')},f,indent=2)
    zig=W/'conp_native_reproduction_20261002_v1/toolchain/zig-x86_64-windows-0.16.0/zig.exe'
    spec_a=importlib.util.spec_from_file_location('archive_payloads',PREVIOUS/'archive_members.py');A=importlib.util.module_from_spec(spec_a);spec_a.loader.exec_module(A)
    deps=ROOT/'repaired-dependencies.a';original_repaired=BUILD/'build-repaired/libOpenMM_static.a'
    shutil.copyfile(original_repaired,deps);before=A.members(original_repaired)
    G.run('derive-repaired-dependencies',[zig,'ar','d',deps,'ReferenceConstantPotential.cpp.obj'],30,cwd=ROOT)
    assert sorted(A.members(deps))==sorted((n,h) for n,h in before if n!='ReferenceConstantPotential.cpp.obj')
    with (ROOT/'DERIVED_ARCHIVE.json').open('x',encoding='utf-8') as f:json.dump({'original_sha256':sha(original_repaired),'derived_sha256':sha(deps),
        'all_other_member_payloads_identical':True,'omitted_duplicate_member':'ReferenceConstantPotential.cpp.obj'},f,indent=2)
    binaries={}
    for variant in ['original','repaired']:
        source=BUILD/('source-pristine' if variant=='original' else 'source-repaired')
        ninja=BUILD/('build-'+variant)/'build.ninja'
        line=next(l for l in ninja.read_text().splitlines() if l.startswith('  INCLUDES ='))
        includes=[Path(p) for p in re.findall(r'-I"([^"]+)"',line)]
        for path in includes:assert path.resolve().is_relative_to(source.resolve())
        includes=[p for p in includes if p.is_dir()]
        includes+=[source/'platforms/reference/tests',source/'tests']
        lib=PREVIOUS/'readback-dependencies-v5.a' if variant=='original' else deps
        exe=ROOT/('water-'+variant+'.exe')
        args=[zig,'c++','-O2','-DNDEBUG','-fno-fast-math','-ffp-contract=off','-std=c++11','-Wno-nullability-completeness','-DOPENMM_USE_STATIC_LIBRARIES','-I'+str(bridge)]
        args+=['-I'+str(path) for path in includes]
        args+=[ROOT/'response.cpp',source/'platforms/reference/src/SimTKReference/ReferenceConstantPotential.cpp',lib,'-pthread','-o',exe]
        G.run('compile-'+variant,args,180,cwd=ROOT)
        binaries[variant]={'path':exe.name,'sha256':sha(exe),'dependency_sha256':sha(lib)}
    qualification=[];jobs=[]
    for fixture in pro['fixtures']:
        for arm in pro['grid']['arms']:
            variant,method=arm.split('-');name='qualification-'+fixture+'-'+arm
            exe=ROOT/binaries[variant]['path'];G.run(name,[exe,name,fixture,method,'qualification','2'],45,cwd=ROOT)
            row=json.loads((ROOT/(name+'.stdout')).read_text());grad=row['gradient'];mean=math.fsum(grad)/300
            rms=math.sqrt(math.fsum((v-mean)**2 for v in grad)/300)
            passed=method!='matrix' or rms<=1e-7
            qualification.append({'name':name,'native_rms':rms,'matrix_gate_passed':passed,'upstream_golden_assertions_passed':True})
    with (ROOT/'QUALIFICATION.json').open('x',encoding='utf-8') as f:json.dump({'rows':qualification,'all_passed':all(r['matrix_gate_passed'] for r in qualification)},f,indent=2)
    assert all(r['matrix_gate_passed'] for r in qualification),'No sequences after failed Matrix qualification'
    for fixture in pro['fixtures']:
        for scale in pro['grid']['half_increment_over_tolerance']:
            for arm in pro['grid']['arms']:
                variant,method=arm.split('-')
                for mode in pro['grid']['modes']:
                    name=f'{fixture}-delta{scale}-{arm}-{mode}';exe=ROOT/binaries[variant]['path']
                    assert sha(exe)==binaries[variant]['sha256'] and sha(ROOT/'protocol.json')==hashes['protocol.json']
                    assert sum(p.stat().st_size for p in ROOT.rglob('*') if p.is_file())<2*1024**3
                    G.run(name,[exe,name,fixture,method,mode,str(scale)],120 if method=='matrix' else 60,cwd=ROOT);jobs.append(name)
    with (ROOT/'COHORT_COMPLETE.json').open('x',encoding='utf-8') as f:json.dump({'utc':G.now().isoformat(),'jobs':jobs,'endpoints':288,
        'base_qualification_endpoints':8,'binaries':binaries,'hashes':hashes,'integration_steps':0},f,indent=2)
    print('288 STATIC WATER RESPONSE ENDPOINTS COMPLETE',flush=True)
if __name__=='__main__':main()
