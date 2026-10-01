"""Root-only sequential single dispatch; no retry after any uncertain stage."""
import importlib.util,json,subprocess,sys,time
from pathlib import Path
from datetime import datetime,timezone
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;SRC=ROOT/'prospective_chemistry_sources_20261001_v1'
sys.path.insert(0,str(SRC));import control
DEADLINE=datetime(2026,10,1,9,tzinfo=timezone.utc)
out=HERE/'source-driver-v1';out.mkdir();start=time.monotonic();rows=[];failure=None
jobs=['AuO','FeOH3','ZnOH2']
with (out/'intent.json').open('x') as f:json.dump({'utc':datetime.now(timezone.utc).isoformat(),'cases':jobs,'retry':False,'remaining_solver_audit_publication_closure_seconds':3360},f,indent=2)
try:
    for i,case in enumerate(jobs):
        assert (DEADLINE-datetime.now(timezone.utc)).total_seconds()>1150*(3-i)+3360,'Full remaining bounds fit'
        control.run(case)
        cap=SRC/f'validation-capture-{case}-v1'
        cmd=[sys.executable,'-B',str(ROOT/'continuation_research_20260910/r1_1000_qeq_v1/local_once.py'),'--output',str(cap),'--limit','180',str(SRC/'validate_source.py'),case]
        r=subprocess.run(cmd,check=False);receipt=json.loads((cap/'result.json').read_bytes())
        rows.append({'case':case,'validation':receipt});assert r.returncode==0 and receipt['passed'] and receipt['known_terminated']
        print('QUALIFIED_SOURCE',case,flush=True)
except BaseException as exc:failure=repr(exc)
with (out/'result.json').open('x') as f:json.dump({'status':'COMPLETE' if failure is None else 'FAILED_OR_PARTIAL','rows':rows,'failure':failure,'wall_seconds':time.monotonic()-start},f,indent=2)
raise SystemExit(0 if failure is None else 2)
