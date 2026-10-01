"""Local representative harness tests; not a remote fault-injection certificate."""
import ast,hashlib,json,subprocess,signal,types
from pathlib import Path,PurePosixPath
HERE=Path(__file__).resolve().parent
tests=[]
for p in HERE.glob('*.py'):
    compile(p.read_bytes(),str(p),'exec');tests.append('compile:'+p.name)
def functions(file,names,env):
    tree=ast.parse((HERE/file).read_text());nodes=[x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name in names]
    assert len(nodes)==len(names);exec(compile(ast.Module(body=nodes,type_ignores=[]),file,'exec'),env)
env=dict(PurePosixPath=PurePosixPath)
functions('remote_custody.py',{'need','safe'},env)
for name in ['operation.json','stock/owner.json','exporter-a/raw/waferqeq_qeq_0.wqeq']:env['safe'](name)
for name in ['', '../outside','stock/../../outside','/absolute','C:/absolute','a\\b','a//b']:
    try:env['safe'](name)
    except ValueError:tests.append('unsafe-path:'+repr(name))
    else:raise AssertionError(name)
identity=dict(pid=410,pgid=410,sid=410,start_ticks=81,state='R')
signals=[]
class Child:
    pid=410;returncode=None
    def poll(self):return self.returncode
    def wait(self,timeout):self.returncode=-15;return -15
env=dict(subprocess=subprocess,signal=signal,os=types.SimpleNamespace(killpg=lambda g,s:signals.append((g,s))),
         owner=lambda pid:dict(identity),group_members=lambda pgid:[])
functions('remote_run.py',{'need','terminate'},env)
c=Child();assert env['terminate'](c,identity)['known_terminated'] and signals==[(410,signal.SIGTERM)]
tests.append('owned-child-term-and-full-group-check')
signals.clear();c=Child();env['owner']=lambda pid:dict(identity,start_ticks=99)
try:env['terminate'](c,identity)
except ValueError:assert not signals;tests.append('reused-pid-refuses-signal')
else:raise AssertionError('Reused PID signaled')
c=Child();c.returncode=0;env['group_members']=lambda pgid:[411]
try:env['terminate'](c,identity)
except ValueError:tests.append('surviving-descendant-refuses-terminal-claim')
else:raise AssertionError('Descendant ignored')
source=(HERE/'remote_run.py').read_text()
assert "signal.alarm(580)" in source and 'int(650-(time.monotonic()-START))' in source
assert source.index('REQUESTED+=1')<source.index('CURRENT=subprocess.Popen')
assert 'source_calls_requested=REQUESTED' in source
tests.append('whole-phase-bounds-and-conservative-dispatch-count')
protocol=json.loads((HERE/'PROTOCOL.json').read_bytes());l=protocol['limits']
assert 3*(l['child_wall_seconds']+l['termination_seconds'])==570<580
assert 580+10+l['publication_seconds']==l['case_operation_seconds']<l['remote_transport_seconds']
assert 3*(l['remote_transport_seconds']+l['retrieval_seconds']+l['ack_seconds']+l['local_validation_reserve_seconds'])<=l['all_case_and_closure_admission_seconds']
tests.append('complete-campaign-reservation-arithmetic')
import validate_source as vs
import numpy as np
H=np.asarray([[4.0,1.0],[1.0,3.0]])
L,pivot=vs.chol(H);oldL,oldpivot=vs.vt._cholesky(H.tolist())
assert np.array_equal(L,np.asarray(oldL)) and pivot==oldpivot
w,r=vs.mineig(H,L);assert abs(w-float(np.linalg.eigvalsh(H)[0]))<1e-14 and r<1e-14
q,res=vs.solve_q(H,np.asarray([2.0,1.0]));assert np.allclose(q,[-.2,.2],atol=1e-15,rtol=0) and res<1e-14
tests.append('scipy-source-kernel-substitution-small-SPD-reference')
try:vs.chol([[1.0,2.0],[2.0,1.0]])
except np.linalg.LinAlgError:tests.append('non-SPD-source-refused')
else:raise AssertionError('Non-SPD accepted')
with (HERE/'QUALIFICATION.json').open('x') as f:json.dump(dict(status='PASS_LOCAL_HARNESS_TESTS',tests=tests,
    code_sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in HERE.glob('*.py')},
    limitations=['No new source execution yet','No remote failure injection','OS/PID Linux behavior relies on inspected existing proc contract']),f,indent=2)
print(json.dumps(dict(status='PASS_LOCAL_HARNESS_TESTS',tests=len(tests))))
