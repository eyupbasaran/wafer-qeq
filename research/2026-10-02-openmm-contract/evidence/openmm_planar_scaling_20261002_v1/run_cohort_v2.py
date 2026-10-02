"""Use verified existing binaries; only sanitize guard names, no physics change."""
import hashlib
import importlib.util
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('planned_cohort',ROOT/'run.py');R=importlib.util.module_from_spec(spec);spec.loader.exec_module(R)
G=R.G;BUILD=R.BUILD
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    assert (G.END-G.now()).total_seconds()>6060
    original=json.loads((ROOT/'ADMISSION.json').read_text())
    for name in ['protocol.json','planar.cpp','run.py']:assert sha(ROOT/name)==original['hashes'][name]
    assert not [p for p in ROOT.glob('*.stdout') if not p.name.startswith('compile-')]
    pro=json.loads((ROOT/'protocol.json').read_text());binaries={}
    for variant in pro['grid']['builds']:
        r=json.loads((ROOT/('compile-'+variant+'.json')).read_text());assert r['returncode']==0
        exe=ROOT/('planar-'+variant+'.exe');lib=BUILD/('build-'+variant)/'libOpenMM_static.a'
        binaries[variant]={'path':exe.name,'sha256':sha(exe),'library_sha256':sha(lib)}
    with (ROOT/'COHORT_ADMISSION_V2.json').open('x',encoding='utf-8') as f:json.dump({'utc':G.now().isoformat(),'binaries':binaries,'v1_admission_sha256':sha(ROOT/'ADMISSION.json'),'runner_sha256':sha(Path(__file__)),'remaining_bound_seconds':6060},f,indent=2)
    jobs=[]
    for geometry in pro['geometries']:
        for scale in pro['grid']['half_potential_over_tolerance']:
            u=scale*pro['grid']['cg_tolerance_kj_mol_e']
            for n in pro['grid']['n']:
                for method in (['matrix','cg','pcg'] if n==4 else ['cg','pcg']):
                    for variant in pro['grid']['builds']:
                        name=f"{geometry['id']}-u{scale}-n{n}-{method}-{variant}".replace('.','p')
                        exe=ROOT/binaries[variant]['path'];assert sha(exe)==binaries[variant]['sha256']
                        assert sha(ROOT/'protocol.json')==original['hashes']['protocol.json']
                        seconds=45 if method=='matrix' else pro['bounds']['native_seconds_by_n'][str(n)]
                        args=[exe,name,str(n),format(geometry['lateral_spacing_nm'],'.17g'),format(geometry['plane_gap_nm'],'.17g'),format(geometry['gaussian_width_nm'],'.17g'),format(u,'.17g'),method]
                        G.run(name,args,seconds,cwd=ROOT);jobs.append(name)
    assert len(jobs)==132
    with (ROOT/'COHORT_COMPLETE.json').open('x',encoding='utf-8') as f:json.dump({'utc':G.now().isoformat(),'count':len(jobs),'jobs':jobs,'binaries':binaries,'hashes':original['hashes'],'runner_v2_sha256':sha(Path(__file__))},f,indent=2)
    print('132 PLANAR STATIC CONTEXTS COMPLETE',flush=True)
if __name__=='__main__':main()
