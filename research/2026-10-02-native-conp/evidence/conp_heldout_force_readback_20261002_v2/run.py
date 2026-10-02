"""Additive v2 controller; reuse the preserved v1 runner without mutating it."""
import argparse
from fractions import Fraction as F
import importlib.util
import json
import re
from prepare import ROOT,OLD,HELD,sha
from guard import now
from bonded_oracle import forces

DEPENDENCY=ROOT.parent/'conp_heldout_force_readback_20261002_v1/run.py'
spec=importlib.util.spec_from_file_location('preserved_force_runner_v1',DEPENDENCY);V=importlib.util.module_from_spec(spec);spec.loader.exec_module(V)
assert V.ROOT==ROOT
PRO=V.PRO;dump=V.dump;word=V.word;number=V.number
component_mode=False
original_input=V.fixed_input
def fixed_input(case,mesh):
    text=original_input(case,mesh)
    if component_mode:
        lines=text.splitlines();count=0
        for i,line in enumerate(lines):
            z=line.split()
            if z and z[0] in ['bond_coeff','angle_coeff']:
                assert len(z)==4;z[2]='0';lines[i]=' '.join(z);count+=1
        assert count==2;text='\n'.join(lines)+'\n'
    return text
def newrun(name):
    parent=ROOT/'runs';parent.mkdir(exist_ok=True);assert len(list(parent.iterdir()))<29
    d=parent/name;d.mkdir();return d
V.fixed_input=fixed_input;V.newrun=newrun
def observer():
    V.observer();q=json.loads((ROOT/'OBSERVER_QUALIFICATION.json').read_text());checks=[]
    for r in q['cases']:
        txt=(ROOT/('observer-'+r['case']+'.stdout')).read_text();values=re.findall(r'^EWALD_WORD (\S+)$',txt,re.M);assert len(values)==1
        equal=word(float.fromhex(values[0]))==word(float(r['gewald_decimal']))
        checks.append({'case':r['case'],'decimal':r['gewald_decimal'],'hexadecimal':values[0],'word':word(float.fromhex(values[0])),'equal':equal})
    out={'checks':checks,'qualified':all(r['equal'] for r in checks),'runner_dependency_sha256':sha(DEPENDENCY)}
    with (ROOT/'OBSERVER_PRECISION_PROOF.json').open('x',encoding='utf-8') as f:json.dump(out,f,indent=2)
    print(json.dumps(out),flush=True);assert out['qualified']
def qualify():
    global component_mode
    assert json.loads((ROOT/'OBSERVER_PRECISION_PROOF.json').read_text())['qualified']
    outcomes=[]
    for case in PRO['cases']:
        _,full=V.one('qual-'+case,case)
        component_mode=True
        try:_,nonbond=V.one('component-'+case,case)
        finally:component_mode=False
        ref=dump(V.reference(case),case)
        energy=[abs(F(r['ep'])-F(ref[i]['ep']))/max(F(1),abs(F(ref[i]['ep']))) for collection in [full,nonbond] for i,r in collection.items()]
        nonbond_error=[abs(F(x)-F(y))/max(F(1),abs(F(y))) for i,r in nonbond.items() for x,y in zip(r['force'],ref[i]['force'])]
        bonded,counts=forces(HELD/'inputs'/case/'data.lammpsdata',HELD/'inputs'/case/'input.in',full,PRO['cases'][case]['boundary'])
        discrepancy=[];maximum_missing=F(0)
        for i in full:
            for j in range(3):
                f,nb,b=map(F,[full[i]['force'][j],nonbond[i]['force'][j],bonded[i][j]])
                discrepancy.append(abs(f-nb-b)/max(F(1),abs(f),abs(b)))
                maximum_missing=max(maximum_missing,abs(f-F(ref[i]['force'][j])))
        outcomes.append({'case':case,'q_xyz_words_preserved':True,**counts,'max_scaled_electrostatic_energy_difference':float(max(energy)),'max_scaled_native_vs_nonbond_force_difference':float(max(nonbond_error)),'max_scaled_bonded_recomposition_error':float(max(discrepancy)),'max_native_vs_full_force_difference':float(maximum_missing),'native_force_is_only_nonbonded':max(nonbond_error)<=F(1e-10) and max(discrepancy)<=F(1e-10),'qualified':max(energy)<=F(1e-10) and max(nonbond_error)<=F(1e-10) and max(discrepancy)<=F(1e-10)})
    result={'created_utc':now().isoformat(),'cases':outcomes,'qualified':all(r['qualified'] for r in outcomes),'protocol_sha256':sha(ROOT/'protocol.json'),'bonded_oracle_sha256':sha(ROOT/'bonded_oracle.py'),'runner_dependency_sha256':sha(DEPENDENCY),'scope':'Only this serial run-0 setup path is tested. No MD, SHAKE, future-step or trajectory inference. All primary readbacks retain full original force field.'}
    with (ROOT/'QUALIFICATION.json').open('x',encoding='utf-8') as f:json.dump(result,f,indent=2)
    print(json.dumps(result),flush=True);assert result['qualified']
def cohort():
    assert not component_mode and json.loads((ROOT/'OBSERVER_PRECISION_PROOF.json').read_text())['qualified']
    V.cohort()
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('action',choices=['observer','qualify','cohort']);a=ap.parse_args();globals()[a.action]()
