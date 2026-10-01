"""Synthetic instrumentation tests and exact parent-fixture pipeline comparison."""
import gc,weakref,time
import numpy as np
from scipy import sparse
from common import *
from telemetry import Meter
import campaign
def main():
    start=time.monotonic();tests=[]
    for p in HERE.glob('*.py'):compile(p.read_bytes(),str(p),'exec')
    for name in ('engines.py','candidate.py','repair_audit.py','io_contract.py','qualify.py'):
        need((HERE/name).read_bytes()==(PARENT/name).read_bytes(),'Exact qualified numerical or input code')
    exec(compile((HERE/'qualify.py').read_text().replace("HERE/'qualification.json'","HERE/'engine-qualification-v2.json'"),'same-engine-qualification','exec'),{'__name__':'qualification','__file__':str(HERE/'qualify.py')})
    m=Meter();m.start();wall={};cpu={}
    class Subject:pass
    s=Subject();ref=weakref.ref(s)
    with m.phase('solve',wall,cpu):
        s.self=s;del s;gc.collect()
    need(ref() is None and m.events and m.events[-1]['scope']=='solve','Observed subject collected within phase')
    need(all(e['wall_ns']>=0 and e['cpu_ns']>=0 for e in m.events),'Nonnegative event clocks')
    need(m.events[-1]['wall_ns']<=wall['solve'],'Nested GC not separately added')
    tests.append('nested-GC-without-subject-retention')
    try:
        with m.phase('evidence',wall,cpu):raise RuntimeError('expected')
    except RuntimeError:pass
    need(m.scope=='orchestration' and wall['evidence']>=0,'Exception ledger restored');tests.append('exception-phase-finalized')
    with m.phase('terminal_cleanup',wall,cpu):gc.collect()
    need(m.events[-1]['scope']=='terminal_cleanup','Terminal GC attribution');tests.append('terminal-collection-paid')
    m.close();need(not m.attached and m.callback not in gc.callbacks,'Observer detached')
    m=Meter();m.start();enabled=gc.isenabled();gc.disable()
    try:
        with m.phase('solve',{},{}):pass
        need(not m.events,'No collection no event')
    finally:
        if enabled:gc.enable()
        m.close()
    tests.append('no-event')
    orders=[method_order(r) for r in range(REPEATS)]
    for a in ARMS:
        for pos in range(5):need(sum(o[pos]==a for o in orders)==2,'Position balance')
    rows=schedule();need(len(rows)==40,'Schedule census')
    for c in CASES:
        first=[r['policy'] for i,r in enumerate(rows) if i%2==0 and r['case']==c]
        need(first.count('legacy')==first.count('release')==5,'Policy-first balance')
    tests.append('prespecified-schedule-balance')
    parent=PARENT/'synthetic-fixture-v1';inp=parent/'inputs-v1/cho';geometry=inp/'geometry.npz'
    frames=[];matrices={}
    for step in range(3):
        p=inp/f'frame-{step}.npz'
        with np.load(p,allow_pickle=False) as z:
            H=sparse.csr_matrix((z['data'].copy(),z['indices'].copy(),z['indptr'].copy()),shape=tuple(z['shape']));chi=z['chi'].copy()
        matrices[step]=(H,chi);frames.append(dict(step=step,path=str(p),sha256=sha(p),nnz=H.nnz))
    info=dict(n=17,frames=frames,geometry_sha256=sha(geometry));arrays=0
    fields=('case','arm','step','status','stop','updates','counts','neutrality_corrections','neutrality_repair','inverse_calls','inverse_initializations','total_H','history_steps','checkpoints','input_sha256','reference_reads')
    for policy in POLICIES:
        outroot=HERE/'synthetic-v2'/policy/'evidence-v1'
        need(campaign.run('cho',0,policy,dict(info=info,outroot=outroot,geometry=geometry,loader=lambda f,n:tuple(v.copy() for v in matrices[f['step']])))==0,'Synthetic pipeline returns')
        term=read(outroot/'cho-r0/terminal.json');need(term['record_count']==15,'Full synthetic census')
        for e in term['frames']:
            r=read(outroot/e['result_path']);old=read(parent/'evidence-v1'/e['result_path'])
            for f in fields:need(r[f]==old[f],'Exact numerical field '+f)
            with np.load(outroot/r['trace_path'],allow_pickle=False) as a,np.load(parent/'evidence-v1'/old['trace_path'],allow_pickle=False) as b:
                need(set(a.files)==set(b.files),'Same trace schema')
                for k in a.files:need(a[k].dtype==b[k].dtype and a[k].shape==b[k].shape and a[k].tobytes()==b[k].tobytes(),'Exact synthetic '+k);arrays+=1
            need(sum(r['components_wall_ns'].values())/1e9==r['method_seconds'],'Exact integer method ledger')
        need(term['complete_paid_wall_ns']==term['phase_wall_ns']+term['terminal_cleanup_wall_ns'],'Terminal cleanup in complete cost')
    save(HERE/'PIPELINE_QUALIFICATION_V2.json',dict(status='PASS_SYNTHETIC_LIFECYCLE_AND_NUMERICAL_EQUIVALENCE',tests=tests,synthetic_endpoints=30,trace_arrays=arrays,engine_tests=15,real_candidate_solves=0,wall_seconds=time.monotonic()-start,files={p.name:sha(p) for p in HERE.glob('*.py')}))
if __name__=='__main__':main()
