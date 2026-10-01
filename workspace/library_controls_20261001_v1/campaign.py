import os
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','BLIS_NUM_THREADS','NUMEXPR_NUM_THREADS'):os.environ[k]='1'
import argparse,time,traceback,shutil,sys
from datetime import datetime,timezone
import numpy as np
import scipy
from common import *
from engines import Minres,Direct,ProjectedCG,PreparedPCG
builder=load('equal_stop_dense_builder',ROOT/'fsai_dense_gather_20260930_v1/builder.py')

def run(case,rep):
    need(case in ('water','cho') and rep in range(REPEATS),'Closed shard')
    need(datetime.now(timezone.utc)<datetime(2026,10,1,8,0,tzinfo=timezone.utc),'Prospective admission bound')
    verify();need(read(HERE/'qualification.json')['status']=='PASS_SYNTHETIC_ONLY','Qualified')
    out=OUT/f'{case}-r{rep}';out.mkdir(parents=True,exist_ok=False)
    start=time.perf_counter();cpu=time.process_time();rows=[];fatal=None;written=0;peak=0;last=-10
    active=old_candidate(case)
    def guard():
        nonlocal peak,last
        elapsed=time.perf_counter()-start
        need(elapsed<150 and (DEADLINE-datetime.now(timezone.utc)).total_seconds()>600,'Internal/absolute bound')
        if elapsed-last>1:
            last=elapsed;peak=max(peak,active.loader.rss())
            need(peak<2*1024**3 and written<2*1024**3 and shutil.disk_usage(out).free>=8*1024**3,'Resource bounds')
    order=ARMS[rep:]+ARMS[:rep]
    save(out/'intent.json',dict(case=case,repeat=rep,order=order,planned=len(case_info(case)['steps'])*len(ARMS),
        freeze_sha256=sha(HERE/'FREEZE.json'),started_utc=datetime.now(timezone.utc).isoformat(),
        python=sys.version,numpy=np.__version__,scipy=scipy.__version__,reference_reads=0))
    try:
        info=case_info(case);active.builder.guard=guard
        seq=active.loader.load_sequence(info['inputs']/'solver-sequence.json',read(info['base']/'FREEZE.json')['sequence_sha256'])
        if case=='water':active.loader.pins()
        with np.load(info['init'],allow_pickle=False) as z:p=z['permutation_new_to_old'].copy();inv=z['permutation_old_to_new'].copy()
        need(np.array_equal(inv[p],np.arange(info['n'])),'Permutation')
        for arm in order:
            history=[];steps=[];G=None;fp=None;fh=None;prepared=None
            for frame in seq['frames']:
                guard();step=frame['step'];path=out/arm/f'frame-{step}';path.mkdir(parents=True)
                costs={k:0. for k in COMPONENTS};ev=0.
                t=time.perf_counter();H,z,_=active.loader.load_bundle(info['inputs']/f'frame-{step}'/'solver-only',frame['manifest_sha256'],step);costs['input_load']=time.perf_counter()-t
                t=time.perf_counter();H=H[p,:][:,p].tocsr();H.sort_indices();chi=z['chi'][p].copy();bs=z['B'][p];ws=z['w'][p];costs['permutation']=time.perf_counter()-t
                t=time.perf_counter();B=np.divide(np.float32(1),H.diagonal(),dtype=np.float32);w=B.copy();need(np.array_equal(B.view('u4'),bs.view('u4')) and np.array_equal(w.view('u4'),ws.view('u4')),'Reciprocal');costs['jacobi_inverse_setup']=time.perf_counter()-t
                if arm=='fsai-pcg' and G is None:
                    t=time.perf_counter();H64=H.astype(np.float64);costs['factor_conversion']=time.perf_counter()-t
                    t=time.perf_counter();graph=active.builder.mutual_pattern(H64,p,31);costs['pattern']=time.perf_counter()-t
                    t=time.perf_counter();G64,GT64,G,errs,norms=builder.build_factor(H64,graph,guard);costs['factor_build']=time.perf_counter()-t
                    t=time.perf_counter();fp=(path/'factor.npz').relative_to(OUT).as_posix()
                    active.packed(OUT/fp,G_data=G.data,G_indices=G.indices,G_indptr=G.indptr,G64_data=G64.data,
                        graph_indices=graph.indices,graph_indptr=graph.indptr,permutation=p,inverse=inv,local_solve_error=errs,local_normalization=norms)
                    fh=sha(OUT/fp);written+=(OUT/fp).stat().st_size;ev+=time.perf_counter()-t
                    del H64,G64,GT64,graph,errs,norms
                t=time.perf_counter()
                op=active.TimedFSAI(H,chi,B,w,G) if arm=='fsai-pcg' else active.TimedJacobi(H,chi,B,w,'kahan_hq')
                control=Minres(op,H,chi,guard) if arm=='minres-kkt' else Direct(op,H,chi,guard) if arm=='direct-cholesky' else ProjectedCG(op,H,chi,guard) if arm=='projected-cg' else None
                costs['operator_setup']=time.perf_counter()-t
                if arm.endswith('pcg') and prepared is None:
                    t=time.perf_counter();prepared=PreparedPCG(active.ops);costs['solver_prepare']=time.perf_counter()-t
                t=time.perf_counter();incoming=np.stack(history) if history else np.empty((0,info['n']),dtype=np.float32);q0=active.predict(history,info['n']);used=steps.copy();costs['history_predict']=time.perf_counter()-t
                t=time.perf_counter();state={}
                def g():
                    guard();need(op.count['H32_krylov']+op.count['H32_checkpoint']<400,'Actual H cap')
                if control:q,status=control.solve(q0)
                else:q,status,state=prepared.solve(op,q0,guard=g,state=state)
                costs['solve']=time.perf_counter()-t
                t=time.perf_counter()
                if status['status']=='ONLINE_CANDIDATE_RETURNED':history.append(q.copy());steps.append(step);history=history[-4:];steps=steps[-4:]
                costs['history_commit']=time.perf_counter()-t
                t=time.perf_counter()
                if control:arrays=control.trace()
                else:arrays=active.ops.core.arrays(state);arrays.update(active.ops.factor_trace(op))
                arrays.update(final_q=q,q_initial=q0,history_incoming=incoming);active.packed(path/'trace.npz',**arrays)
                th=sha(path/'trace.npz');written+=(path/'trace.npz').stat().st_size;ev+=time.perf_counter()-t
                rec=dict(case=case,repeat=rep,arm=arm,step=step,status=status['status'],stop=status,counts=dict(op.count),
                    total_H=op.count['H32_krylov']+op.count['H32_checkpoint']+(control.h64 if control else 0),
                    updates=control.updates if control else op.count['completed_updates'],history_steps=used,
                    trace_path=(path/'trace.npz').relative_to(OUT).as_posix(),trace_sha256=th,factor_path=fp,factor_sha256=fh,
                    checkpoints=control.checkpoints if control else state.get('checkpoints',[]),input_manifest_sha256=frame['manifest_sha256'],
                    components_seconds=costs,method_seconds=sum(costs.values()),evidence_seconds=ev,reference_reads=0)
                save(path/'result.json',rec);rows.append(dict(result_path=(path/'result.json').relative_to(OUT).as_posix(),result_sha256=sha(path/'result.json')))
                need(status['status']=='ONLINE_CANDIDATE_RETURNED','Rejected endpoint; no fallback/retry')
                del arrays,H,z,q,op,control;state={}
            print(case,rep,arm,'COMPLETE',flush=True)
        verify();guard()
    except BaseException as exc:fatal=dict(error=repr(exc),traceback=traceback.format_exc())
    terminal=dict(status='COMPLETE' if fatal is None and len(rows)==len(case_info(case)['steps'])*len(ARMS) else 'FAILED_OR_PARTIAL',
        frames=rows,record_count=len(rows),fatal=fatal,case=case,repeat=rep,wall_seconds=time.perf_counter()-start,
        process_cpu_seconds=time.process_time()-cpu,peak_sampled_rss_bytes=peak,evidence_bytes=written,
        freeze_sha256=sha(HERE/'FREEZE.json'),finished_utc=datetime.now(timezone.utc).isoformat(),reference_reads=0)
    save(out/'terminal.json',terminal);print(terminal['status'],len(rows),fatal,flush=True)
    return 0 if terminal['status']=='COMPLETE' else 2
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('case');a.add_argument('repeat',type=int);args=a.parse_args()
    with np.errstate(over='raise',invalid='raise',divide='raise',under='ignore'):raise SystemExit(run(args.case,args.repeat))
