"""Copy unchanged exact witnesses and test a self-contained public-API artifact."""
import datetime as dt
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import sys
R=Path(__file__).resolve().parent;W=R.parent
s=importlib.util.spec_from_file_location('guard_v2',W/'local_log_integrity_20261002_v1/guard_v2.py')
G=importlib.util.module_from_spec(s);s.loader.exec_module(G);G.ROOT=R;G.END=dt.datetime.fromisoformat('2026-10-02T08:00:00+00:00')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    assert (G.END-G.now()).total_seconds()>2700 and G.guard_free()>5*1024**3
    copies=[]
    for name in ['contracts.py','test_contracts.py']:
        source=W/'openmm_contract_artifact_20261002_v1'/name;target=R/name;assert not target.exists()
        shutil.copyfile(source,target);assert sha(source)==sha(target)
        copies.append({'file':name,'source':str(source.relative_to(W)),'sha256':sha(target)})
    with (R/'ADMISSION.json').open('x',encoding='utf-8') as f:json.dump({'utc':G.now().isoformat(),'copies':copies,
        'reproducer_sha256':sha(R/'reproduce.py'),'scope':'Artifact qualification only, two exposed sizes, 10 calls in six Reference Contexts; no new independent research endpoints.',
        'bounds_seconds':{'unit_tests':30,'two_processes':360,'verification':60,'preservation_publication_closure':2250}},f,indent=2)
    G.run('unit-tests',[sys.executable,'-B',R/'test_contracts.py'],30,cwd=R)
    records=[]
    for n in [100,96]:
        output=R/f'n{n}-result.json'
        G.run(f'official-n{n}',[sys.executable,'-B',R/'reproduce.py','--n',str(n),'--site',W/'openmm_static_control_20261002_v1/site','--output',output],180,cwd=R)
        value=json.loads(output.read_text());assert value['version']=='8.6.1' and value['contexts']==3 and value['charge_solver_calls']==5 and value['integration_steps']==0
        expected='proven_inconsistent_pair' if n==100 else 'not_applicable_different_charges'
        assert value['findings']['pcg-warm']['verdict']==expected and value['findings']['cg-warm']['verdict']=='not_applicable_different_charges'
        assert value['controls']['both_within_predeclared_1e_minus7_gate']
        records.append({'n':n,'pcg_witness':expected,'controls':value['controls'],'output_sha256':sha(output)})
    with (R/'QUALIFICATION.json').open('x',encoding='utf-8') as f:json.dump({'utc':G.now().isoformat(),'same_host_public_api_qualification_passed':True,
        'records':records,'independent_machine_reproduction':False,'local_source_tree_or_compiler_used_by_reproducer':False,
        'scope':'Existing official wheel on the same Windows host. No download or fresh dependency installation. Archive restoration is separately assessed.'},f,indent=2)
    print(json.dumps({'same_host_public_api_qualification_passed':True,'records':records}),flush=True)
if __name__=='__main__':main()
