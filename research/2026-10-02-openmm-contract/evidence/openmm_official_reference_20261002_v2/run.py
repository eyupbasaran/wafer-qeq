import datetime as dt
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parent;OLD=ROOT.parent/'openmm_static_control_20261002_v1';PARENT=ROOT.parent/'openmm_official_platforms_20261002_v1'
spec=importlib.util.spec_from_file_location('bounded_guard',ROOT.parent/'conp_setup_force_repair_20261002_v1/guard.py');G=importlib.util.module_from_spec(spec);spec.loader.exec_module(G)
G.ROOT=ROOT;G.END=dt.datetime.fromisoformat('2026-10-02T07:30:00+00:00')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    assert (G.END-G.now()).total_seconds()>4770
    pro=json.loads((ROOT/'protocol.json').read_text());preserved=json.loads((OLD/'PREPARATION.json').read_text())
    for row in preserved['extracted']:assert sha(OLD/'site'/row['path'])==row['sha256']
    (ROOT/'runs').mkdir()
    hashes={'protocol':sha(ROOT/'protocol.json'),'worker_wrapper':sha(ROOT/'worker.py'),'worker_body':sha(PARENT/'worker.py'),'run':sha(ROOT/'run.py'),'parent_protocol':sha(PARENT/'protocol.json'),'parent_terminal':sha(PARENT/'TERMINAL_SCOPE.json')}
    with (ROOT/'ADMISSION.json').open('x',encoding='utf-8') as f:json.dump({'utc':G.now().isoformat(),'bound_seconds':4770,'hashes':hashes,'platform':'Reference','blocked_CPU_not_loaded':True},f,indent=2)
    jobs=[]
    for g in pro['grid']['geometries']:
        for factor in pro['grid']['second_plane_width_factor']:
            for n in [4]+pro['grid']['n']:
                for scale in ([pro['grid']['matrix_u_over_tol']] if n==4 else pro['grid']['u_over_tol']):
                    for method in (['matrix'] if n==4 else pro['grid']['methods']):
                        name=f"{g['id']}-f{factor}-n{n}-u{scale}-{method}-Reference".replace('.','p')
                        (ROOT/'runs'/name).mkdir()
                        assert sha(ROOT/'protocol.json')==hashes['protocol'] and sha(PARENT/'worker.py')==hashes['worker_body']
                        args=[sys.executable,'-B',ROOT/'worker.py',name,'Reference',method,str(n),format(g['a'],'.17g'),format(g['gap'],'.17g'),format(g['width'],'.17g'),format(factor,'.17g'),format(scale*pro['grid']['tol_kj_mol_e'],'.17g')]
                        G.run(name,args,45 if n in [4,32] else 90,cwd=ROOT);jobs.append(name)
    assert len(jobs)==54
    with (ROOT/'COHORT_COMPLETE.json').open('x',encoding='utf-8') as f:json.dump({'utc':G.now().isoformat(),'count':len(jobs),'jobs':jobs,'hashes':hashes},f,indent=2)
    print('54 OFFICIAL REFERENCE CONTEXTS COMPLETE',flush=True)
if __name__=='__main__':main()
