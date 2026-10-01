"""Bounded saved-checkpoint gate diagnostic; no reference access or recurrence."""
import argparse,ctypes,shutil,traceback
from ctypes import wintypes
from common import *
from proposals import propose
ops=load('simple_controls_frozen_ops',ROOT/'continuation_research_20260928/research_redteam_v1/fsai_fp32_v1/ops.py')
def rss():
    class Counters(ctypes.Structure):
        _fields_=[('cb',wintypes.DWORD),('PageFaultCount',wintypes.DWORD)]+[(k,ctypes.c_size_t) for k in
            ('PeakWorkingSetSize','WorkingSetSize','QuotaPeakPagedPoolUsage','QuotaPagedPoolUsage','QuotaPeakNonPagedPoolUsage','QuotaNonPagedPoolUsage','PagefileUsage','PeakPagefileUsage')]
    c=Counters();c.cb=ctypes.sizeof(c)
    get=ctypes.WinDLL('kernel32').GetCurrentProcess;get.restype=wintypes.HANDLE
    api=ctypes.WinDLL('psapi').GetProcessMemoryInfo;api.argtypes=[wintypes.HANDLE,ctypes.POINTER(Counters),wintypes.DWORD];api.restype=wintypes.BOOL
    need(api(get(),ctypes.byref(c),c.cb),'RSS read');return c.WorkingSetSize
def make_op(H,chi):
    b=np.divide(np.float32(1),H.diagonal(),dtype=np.float32)
    op=ops.QualifiedOps(H,chi,b,b.copy(),'kahan_hq')
    den=op.norm(-op.project(chi,'initial_denominator',2),'recursive_denominator')
    return op,den
def evaluate(op,den,q):
    hp,raw,r,eta,charge,l1,xi=op.online(q,den)
    return dict(eta=float(eta),xi=float(xi),charge=float(charge),l1=float(l1),
        accepted=bool(eta<=np.float32(5e-7) and xi<=np.float32(2**-24))),dict(q=q.copy(),Hq=hp,raw=raw,r=r)
def endpoint(op,den,q,guard=lambda:None):
    arrays={};t=time.perf_counter_ns();c=time.process_time_ns();gate,a=evaluate(op,den,q)
    baseline_wall=time.perf_counter_ns()-t;baseline_cpu=time.process_time_ns()-c
    arrays.update({'baseline_'+k:v for k,v in a.items()})
    eligible=not gate['accepted'] and gate['eta']<=float(np.float32(5e-7)) and gate['xi']>2**-24
    rows=[]
    for rule in RULES:
        guard();row=dict(rule=rule,eligible=eligible,proposal_wall_ns=0,proposal_cpu_ns=0,gate_wall_ns=0,gate_cpu_ns=0,H_products=0,proposal=None)
        if not eligible:
            row.update(status='UNCHANGED_ACCEPTED' if gate['accepted'] else 'UNCHANGED_REJECTED',gate=gate,array_prefix='baseline')
        else:
            t=time.perf_counter_ns();c=time.process_time_ns();v,rec=propose(q,rule,guard)
            row.update(proposal_wall_ns=time.perf_counter_ns()-t,proposal_cpu_ns=time.process_time_ns()-c,proposal=rec)
            if v is None:row.update(status='NO_PROPOSAL',gate=None,array_prefix=None)
            else:
                arrays[rule+'_q']=v.copy();h0=op.count['H32_checkpoint'];t=time.perf_counter_ns();c=time.process_time_ns()
                try:
                    g,aa=evaluate(op,den,v);arrays.update({rule+'_'+k:x for k,x in aa.items()})
                    row.update(status='PROPOSED_ACCEPTED' if g['accepted'] else 'PROPOSED_REJECTED',gate=g,array_prefix=rule)
                except (ops.core.NumericalBreakdown,FloatingPointError) as exc:
                    row.update(status='NUMERIC_GATE_FAILURE',gate=None,array_prefix=rule,error=repr(exc))
                row.update(gate_wall_ns=time.perf_counter_ns()-t,gate_cpu_ns=time.process_time_ns()-c,H_products=op.count['H32_checkpoint']-h0)
                need(row['H_products']==1,'One original H gate for each finite proposal')
        rows.append(row)
    return dict(baseline=gate,eligible=eligible,rules=rows,baseline_wall_ns=baseline_wall,baseline_cpu_ns=baseline_cpu),arrays
def run(case,part):
    f=verify();out=HERE/f'evidence-{case}-p{part}-v1';out.mkdir();start=time.perf_counter();peak=written=0;rows=[];failure=None
    save(out/'intent.json',dict(case=case,part=part,freeze_sha256=sha(HERE/'FREEZE.json'),reference_reads=0,utc=datetime.now(timezone.utc).isoformat()))
    def guard():
        nonlocal peak
        need(time.perf_counter()-start<150 and (DEADLINE-datetime.now(timezone.utc)).total_seconds()>600,'Worker finite bound')
        peak=max(peak,rss());need(peak<2*1024**3 and written<128*1024**2 and shutil.disk_usage(HERE).free>8*1024**3,'Worker resource caps')
    try:
        p,inv=geometry(case)
        for frame in frames(case,part):
            guard();H,chi=matrix(frame);H=H[p,:][:,p].tocsr();H.sort_indices();chi=chi[p].copy()
            for arm in ARMS:
                guard();path,parent,tp=parent_record(case,arm,frame['step']);idx=baseline_index(parent)
                with np.load(tp,allow_pickle=False) as z:
                    q=z['checkpoint_q'][idx].copy();old={k:z['checkpoint_'+v][idx].copy() for k,v in (('Hq','Hq'),('raw','raw'),('r','r'))}
                op,den=make_op(H,chi);r,arrays=endpoint(op,den,q,guard)
                for k,v in old.items():exact(arrays['baseline_'+k],v,'Exact parent baseline '+k)
                g=parent['checkpoints'][idx]
                need(r['baseline']=={k:g[k] for k in r['baseline']},'Exact original scalar gate')
                need(op.count['H32_checkpoint']==1+sum(x['H_products'] for x in r['rules']),'Complete checkpoint H count')
                d=out/arm/f"frame-{frame['step']}";d.mkdir(parents=True);packed(d/'arrays.npz',**arrays);written+=(d/'arrays.npz').stat().st_size
                r.update(case=case,arm=arm,step=frame['step'],baseline_index=idx,parent_record=path.relative_to(ROOT).as_posix(),parent_record_sha256=sha(path),parent_trace_sha256=sha(tp),input_sha256=frame['sha256'],arrays_sha256=sha(d/'arrays.npz'),H_products=op.count['H32_checkpoint'],reference_reads=0)
                save(d/'result.json',r);rows.append(dict(path=(d/'result.json').relative_to(HERE).as_posix(),sha256=sha(d/'result.json')))
                del op,arrays
        guard();need(len(rows)==len(frames(case,part))*5,'Complete fixed endpoint count')
    except BaseException as exc:failure=dict(error=repr(exc),traceback=traceback.format_exc())
    result=dict(status='COMPLETE' if failure is None else 'FAILED_OR_PARTIAL',records=rows,failure=failure,wall_seconds=time.perf_counter()-start,peak_sampled_rss_bytes=peak,evidence_bytes=written,reference_reads=0,freeze_sha256=sha(HERE/'FREEZE.json'))
    save(out/'terminal.json',result);print(result['status'],case,part,len(rows),flush=True)
    return 0 if failure is None else 2
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('case',choices=CASES);ap.add_argument('part',type=int);a=ap.parse_args()
    with np.errstate(over='raise',invalid='raise',divide='raise',under='ignore'):raise SystemExit(run(a.case,a.part))
