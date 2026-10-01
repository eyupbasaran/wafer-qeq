"""Auditable mechanical adaptation; preserves both numerical engines."""
import json,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
OLD=ROOT/'prospective_neutrality_20261001_v1'
TIMING=ROOT/'certified_gate_timing_20261001_v1'
def put(name,s):
    with (HERE/name).open('x',encoding='utf8') as f:f.write(s)
def change(s,a,b):
    assert s.count(a)==1,(a[:100],s.count(a));return s.replace(a,b)
s=(OLD/'common.py').read_text()
s=change(s,'Closed fixed-start, two-gate integration qualification.','Closed own-accepted-history, two-gate propagation qualification.')
s=change(s,'INPUT_ROOT=HERE',"INPUT_ROOT=ROOT/'matched_projected_controls_20261001_v1'")
s=change(s,"CASES=('AuO','FeOH3','ZnOH2')","CASES=('water','cho','AuO','FeOH3','ZnOH2')")
put('common.py',s)
for name in ('engines.py','telemetry.py','io_contract.py','repair_audit.py','qualify.py','audit.py'):
    put(name,(OLD/name).read_text())
s=(OLD/'campaign.py').read_text()
s=change(s,"elapsed<150 and",'elapsed<70 and')
s=change(s,'Internal150s and closure margin','Internal70s and closure margin')
put('campaign.py',s)
s=(OLD/'driver.py').read_text()
s=change(s,"(3360 if mode=='science' else 2280)","(4440 if mode=='science' else 3540)")
s=change(s,"limit_seconds=180,retry=False","limit_seconds=(90 if mode=='science' else 180),retry=False")
s=change(s,"'--limit','180'","'--limit',('90' if mode=='science' else '180')")
put('driver.py',s)
s=(TIMING/'prepare.py').read_text()
s=change(s,'Extract solver-only fixed starts and freeze before any integration outcomes.','Pin existing inputs and parent evidence before any own-history outcomes.')
s=change(s,"    q=read(HERE/'QUALIFICATION.json');", "    need((DEADLINE-datetime.now(timezone.utc)).total_seconds()>4440,'All science, audits, publication and closure fit')\n    q=read(HERE/'QUALIFICATION.json');")
start=s.index("            dst=HERE/'starts-v1'");end=s.index("    for p in [",start)
s=s[:start]+"    need(len(parents)==845,'Five parent terminals and 420 record/trace pairs')\n"+s[end:]
s=s.replace(",HERE/'STARTS.json'",'').replace(",HERE/'TIMING_PLAN.json'",'')
s=change(s,"schema='certified-fixed-start-integration-v1'","schema='certified-own-history-integration-v1'")
s=change(s,'planned_endpoints=2520','planned_endpoints=840')
s=change(s,"All chemistry inputs and parent starts previously exposed; no holdout","All 84 source frames previously exposed; each policy commits only its own accepted last-four charge history; no new MD feedback or holdout")
put('prepare.py',s)
s=(TIMING/'reconcile.py').read_text()
s=change(s,'Reconcile all repeated endpoints, exact historical arrays and paid ledgers.','Reconcile own-history propagation, exact historical legacy and paid ledgers.')
s=s.replace('2520','840').replace('REPEATED_FIXED_START','OWN_HISTORY')
s=change(s,"                    need(same(a['q_initial'],d['q_initial']) and same(a['history_incoming'],d['history_incoming']),'Same fixed starts')\n",'')
s=change(s,"                        if name=='final_q':continue\n",'')
s=change(s,"                        if name.startswith('checkpoint_'):x=x[:min(2,len(x))];y=y[:min(2,len(y))]\n",'')
s=change(s,'method_order(case,rep)','method_order(case)')
s=change(s,"performance_claim='Descriptive instrumented host repetitions only; no general speedup'","performance_claim='One descriptive own-history pair per exposed case, all five methods aggregated; no replicated timing superiority or general speedup'")
s=change(s,"full_library_recurrence_replayed=False","full_library_recurrence_replayed=False,source_MD_feedback=False,own_accepted_history=True")
put('reconcile.py',s)
put('GENERATION.json',json.dumps(dict(parent=str(OLD),parent_files={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in OLD.glob('*.py')},timing_helpers={n:hashlib.sha256((TIMING/n).read_bytes()).hexdigest() for n in ('prepare.py','reconcile.py')},changes=['All five existing sequences, 84 frames, five controls, two policies, one repeat','No historical fixed-start injection; commit own accepted charge history only','Identical engines, numerical gates, caps and factor policy','90-second science supervisor with 70-second internal bound; unchanged resource floors','Complete own-history independent audit; preserve every trajectory divergence'],real_solves=0),indent=2))
print('GENERATED_OWN_HISTORY_FIVE_CASES')
