import datetime as dt
import hashlib
import importlib.util
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parent;BUILD=ROOT.parent/'openmm_reference_repair_20261002_v1'
spec=importlib.util.spec_from_file_location('bounded_guard',ROOT.parent/'conp_setup_force_repair_20261002_v1/guard.py')
G=importlib.util.module_from_spec(spec);spec.loader.exec_module(G)
G.ROOT=ROOT;G.TC=ROOT/'compiler-cache';G.END=dt.datetime.fromisoformat('2026-10-02T07:30:00+00:00')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    assert (G.END-G.now()).total_seconds()>6420
    assert json.loads((BUILD/'RESULTS.json').read_text())['all_passed']
    pro=json.loads((ROOT/'protocol.json').read_text());identities={p.name:sha(p) for p in [ROOT/'protocol.json',ROOT/'planar.cpp',ROOT/'run.py',BUILD/'RESULTS.json']}
    with (ROOT/'ADMISSION.json').open('x',encoding='utf-8') as f:json.dump({'utc':G.now().isoformat(),'hashes':identities,'full_bound_seconds':6420,'remaining_seconds':(G.END-G.now()).total_seconds()},f,indent=2)
    zig=ROOT.parent/'conp_native_reproduction_20261002_v1/toolchain/zig-x86_64-windows-0.16.0/zig.exe'
    binaries={}
    for variant in pro['grid']['builds']:
        source=BUILD/('source-pristine' if variant=='original' else 'source-repaired')
        lib=BUILD/('build-'+variant)/'libOpenMM_static.a';exe=ROOT/('planar-'+variant+'.exe')
        args=[zig,'c++','-O2','-DNDEBUG','-fno-fast-math','-ffp-contract=off','-std=c++11','-DOPENMM_USE_STATIC_LIBRARIES']
        args+=['-I'+str(source/s) for s in ['openmmapi/include','olla/include','include','serialization/include']]
        args+=[ROOT/'planar.cpp',lib,'-pthread','-o',exe]
        G.run('compile-'+variant,args,180,cwd=ROOT);binaries[variant]={'path':exe.name,'sha256':sha(exe),'library_sha256':sha(lib)}
    jobs=[]
    for geometry in pro['geometries']:
        for scale in pro['grid']['half_potential_over_tolerance']:
            u=scale*pro['grid']['cg_tolerance_kj_mol_e']
            for n in pro['grid']['n']:
                methods=['matrix','cg','pcg'] if n==4 else ['cg','pcg']
                for method in methods:
                    for variant in pro['grid']['builds']:
                        name=f"{geometry['id']}-u{scale}-n{n}-{method}-{variant}"
                        exe=ROOT/binaries[variant]['path'];assert sha(exe)==binaries[variant]['sha256']
                        assert sha(ROOT/'protocol.json')==identities['protocol.json']
                        seconds=45 if method=='matrix' else pro['bounds']['native_seconds_by_n'][str(n)]
                        args=[exe,name,str(n),format(geometry['lateral_spacing_nm'],'.17g'),format(geometry['plane_gap_nm'],'.17g'),format(geometry['gaussian_width_nm'],'.17g'),format(u,'.17g'),method]
                        G.run(name,args,seconds,cwd=ROOT)
                        jobs.append(name)
    assert len(jobs)==132
    with (ROOT/'COHORT_COMPLETE.json').open('x',encoding='utf-8') as f:json.dump({'utc':G.now().isoformat(),'count':len(jobs),'jobs':jobs,'binaries':binaries,'hashes':identities},f,indent=2)
    print('132 PLANAR STATIC CONTEXTS COMPLETE',flush=True)
if __name__=='__main__':main()
