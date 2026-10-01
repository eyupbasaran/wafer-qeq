"""Mechanical own-history extension of the qualified gate integration."""
import json,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent;HERE=Path(__file__).resolve().parent
OLD=ROOT/'certified_gate_integration_20261001_v1'
def put(name,s):
    with (HERE/name).open('x',encoding='utf8') as f:f.write(s)
def replace(s,a,b):
    assert s.count(a)==1,a[:100];return s.replace(a,b)
s=(OLD/'common.py').read_text()
s=replace(s,"INPUT_ROOT=ROOT/'matched_projected_controls_20261001_v1'",'INPUT_ROOT=HERE')
s=replace(s,"CASES=('water','cho','AuO','FeOH3','ZnOH2')","CASES=('AuO','FeOH3','ZnOH2')")
s=replace(s,'i=CASES.index(case);','i=CASES.index(case) if case in CASES else 1;')
put('common.py',s)
for name in ('engines.py','telemetry.py','io_contract.py','repair_audit.py','qualify.py'):
    put(name,(OLD/name).read_text())
s=(OLD/'campaign.py').read_text()
start=s.index('                    if synthetic is None:\n                        fixed=')
end=s.index("                with meter.phase('solve'",start)
s=s[:start]+"                    incoming=np.stack(history) if history else np.empty((0,n),dtype=np.float32)\n                    q0=active.predict(history,n);used=steps.copy()\n"+s[end:]
put('campaign.py',s)
s=(OLD/'audit.py').read_text()
s=replace(s,"freeze['references'][f'matched_projected_controls_20261001_v1/references-v1/{case}/INDEX.json']","freeze['references'][(INPUT_ROOT/'references-v1'/case/'INDEX.json').relative_to(ROOT).as_posix()]")
s=replace(s,'            factor_ids=set()','            history=[];steps=[];factor_ids=set()')
start=s.index("                    fixed=HERE/'starts-v1'");end=s.index('                factor_ids.add',start)
s=s[:start]+"                    exact(t['history_incoming'],np.stack(history) if history else np.empty((0,n),dtype=np.float32),'Only own accepted history')\n                    need(r['history_steps']==steps,'History provenance');history=(history+[t['final_q'].copy()])[-4:];steps=(steps+[r['step']])[-4:]\n"+s[end:]
put('audit.py',s)
s=(ROOT/'matched_projected_controls_20261001_v1/prepare_inputs.py').read_text()
s=replace(s,"source=ROOT/'new_chemistry_sources_20261001_v1'","source=ROOT/'prospective_chemistry_sources_20261001_v1'")
put('prepare_inputs.py',s)
s=(OLD/'driver.py').read_text()
s=replace(s,"(5700 if mode=='science' else 3360)","(3360 if mode=='science' else 2280)")
put('driver.py',s)
with (HERE/'GENERATION.json').open('x') as f:json.dump({'parent':str(OLD),'parent_files':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in OLD.glob('*.py')},'changes':['No fixed historical starts; use own committed accepted history','Three prescribed new-seed cases','Audit restores independent own-history provenance check','Separate fresh solver inputs and references','Original engine and gates unchanged'],'candidate_chemistry_runs':0},f,indent=2)
print('GENERATED_OWN_HISTORY')
