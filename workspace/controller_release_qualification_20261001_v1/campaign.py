"""One serial bounded matched-engine shard; no reference loader or fallback."""
import os
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','BLIS_NUM_THREADS','NUMEXPR_NUM_THREADS'):os.environ[k]='1'
import argparse,time,shutil,traceback,sys,weakref
import numpy as np
import scipy
from common import *
import io_contract as io
from engines import ProjectedCG,ConstrainedCG,Inverse,Minres,Direct
OUT=HERE/'evidence-v1'
builder=load('matched_dense_gather_builder',ROOT/'fsai_dense_gather_20260930_v1/builder.py')
def packed(p,**arrays):
    with p.open('xb') as f:np.savez_compressed(f,**arrays)
def run(case,rep):
    need(case in CASES and rep in range(REPEATS),'Prescribed shard')
    need(datetime.now(timezone.utc)<datetime(2026,10,1,6,tzinfo=timezone.utc),'Whole campaign admission cutoff')
    frozen=io.verify();info=io.index(case);n=info['n'];out=OUT/f'{case}-r{rep}';out.mkdir(parents=True)
    started=time.perf_counter();cpu=time.process_time();last=-2;peak=0;written=0;rows=[];fatal=None
    active=base.old_candidate('cho')
    def guard():
        nonlocal last,peak
        wall=time.perf_counter()-started
        need(wall<150 and (DEADLINE-datetime.now(timezone.utc)).total_seconds()>600,'Bounded active campaign')
        if wall-last>1:
            last=wall;peak=max(peak,active.loader.rss())
            need(peak<2*1024**3 and written<2*1024**3 and shutil.disk_usage(out).free>8*1024**3,'Resource limits')
    active.builder.guard=guard
    order=ARMS[rep:]+ARMS[:rep]
    save(out/'intent.json',dict(case=case,repeat=rep,order=order,planned=len(info['frames'])*len(ARMS),
        freeze_sha256=frozen['identity'],numpy=np.__version__,scipy=scipy.__version__,python=sys.version,
        started_utc=datetime.now(timezone.utc).isoformat(),reference_reads=0,thread_limits={k:os.environ.get(k) for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS')}))
    try:
        geometry=INPUT_ROOT/'inputs-v1'/case/'geometry.npz';need(sha(geometry)==info['geometry_sha256'],'Geometry')
        with np.load(geometry,allow_pickle=False) as z:p=z['permutation'].copy();inv=z['inverse'].copy()
        need(np.array_equal(inv[p],np.arange(n)),'Fixed permutation')
        for arm in order:
            history=[];steps=[];G=None;fp=None;fh=None;inverse=None
            for frame in info['frames']:
                guard();step=frame['step'];path=out/arm/f'frame-{step}';path.mkdir(parents=True)
                costs={k:0. for k in COMPONENTS};ev=0.;inverse_before=inverse.counts() if arm=='constrained-fsai' and inverse is not None else dict(B=0,G=0,GT=0,C=0)
                t=time.perf_counter();H,chi=io.load_frame(frame,n);costs['input_load']=time.perf_counter()-t
                t=time.perf_counter();H=H[p,:][:,p].tocsr();H.sort_indices();chi=chi[p].copy();costs['permutation']=time.perf_counter()-t
                t=time.perf_counter();B=np.divide(np.float32(1),H.diagonal(),dtype=np.float32);w=B.copy();costs['jacobi_inverse_setup']=time.perf_counter()-t
                if arm=='constrained-fsai' and G is None:
                    t=time.perf_counter();H64=H.astype(np.float64);costs['factor_conversion']=time.perf_counter()-t
                    t=time.perf_counter();graph=active.builder.mutual_pattern(H64,p,31);costs['pattern']=time.perf_counter()-t
                    t=time.perf_counter();G64,GT64,G,errs,norms=builder.build_factor(H64,graph,guard);costs['factor_build']=time.perf_counter()-t
                    t=time.perf_counter();fp=(path/'factor.npz').relative_to(OUT).as_posix()
                    packed(OUT/fp,G_data=G.data,G_indices=G.indices,G_indptr=G.indptr,G64_data=G64.data,
                        graph_indices=graph.indices,graph_indptr=graph.indptr,permutation=p,inverse=inv,local_solve_error=errs,local_normalization=norms)
                    fh=sha(OUT/fp);written+=(OUT/fp).stat().st_size;ev+=time.perf_counter()-t
                    del H64,G64,GT64,graph,errs,norms
                    t=time.perf_counter();inverse=Inverse(G=G);costs['inverse_conversion']=time.perf_counter()-t
                    t=time.perf_counter();inverse.initialize_constraint();costs['constraint_setup']=time.perf_counter()-t
                elif arm=='constrained-jacobi':
                    t=time.perf_counter();inverse=Inverse(diagonal=1/H.diagonal().astype(np.float64));costs['inverse_conversion']=time.perf_counter()-t
                    t=time.perf_counter();inverse.initialize_constraint();costs['constraint_setup']=time.perf_counter()-t
                t=time.perf_counter();op=active.TimedJacobi(H,chi,B,w,'kahan_hq')
                if arm.startswith('constrained-'):control=ConstrainedCG(op,H,chi,inverse,guard)
                elif arm=='projected-jacobi':control=ProjectedCG(op,H,chi,guard)
                elif arm=='minres-kkt':control=Minres(op,H,chi,guard)
                else:control=Direct(op,H,chi,guard)
                costs['operator_setup']=time.perf_counter()-t
                t=time.perf_counter();incoming=np.stack(history) if history else np.empty((0,n),dtype=np.float32);q0=active.predict(history,n);used=steps.copy();costs['history_predict']=time.perf_counter()-t
                t=time.perf_counter();q,status=control.solve(q0);costs['solve']=time.perf_counter()-t
                t=time.perf_counter()
                if status['status']=='ONLINE_CANDIDATE_RETURNED':history=(history+[q.copy()])[-4:];steps=(steps+[step])[-4:]
                costs['history_commit']=time.perf_counter()-t
                t=time.perf_counter();arrays=control.trace();arrays.update(final_q=q,q_initial=q0,history_incoming=incoming)
                if arm.startswith('constrained-'):arrays.update(constraint_w=inverse.w.copy(),constraint_den=np.asarray([inverse.den]))
                packed(path/'trace.npz',**arrays);th=sha(path/'trace.npz');written+=(path/'trace.npz').stat().st_size;ev+=time.perf_counter()-t
                delta={k:inverse.counts()[k]-inverse_before[k] for k in inverse_before} if arm.startswith('constrained-') else dict(B=0,G=0,GT=0,C=0)
                record=dict(case=case,repeat=rep,arm=arm,step=step,status=status['status'],stop=status,updates=control.updates,
                    counts=dict(op.count),neutrality_corrections=control.correction_attempts,neutrality_repair=control.repair_records,inverse_calls=delta,inverse_initializations=int(costs['constraint_setup']>0),
                    total_H=control.h64+op.count['H32_checkpoint']+op.count['H32_krylov'],history_steps=used,
                    trace_path=(path/'trace.npz').relative_to(OUT).as_posix(),trace_sha256=th,factor_path=fp,factor_sha256=fh,
                    checkpoints=control.checkpoints,input_sha256=frame['sha256'],components_seconds=costs,method_seconds=sum(costs.values()),evidence_seconds=ev,reference_reads=0)
                # The numerical result and raw trace are already captured. This
                # common release boundary does not touch any recurrence or gate.
                lifetime_refs={key:weakref.ref(value) for key,value in dict(controller=control,H64=control.H,fp32_operator=op).items()}
                t=time.perf_counter();control.A=None;control.M=None
                del arrays,H,chi,op,control,q
                costs['controller_release']=time.perf_counter()-t
                record['method_seconds']=sum(costs.values())
                record['lifetime_after_release']={key:ref() is not None for key,ref in lifetime_refs.items()}
                need(not any(record['lifetime_after_release'].values()),'All owned controller objects released at the paid boundary')
                save(path/'result.json',record);rows.append(dict(result_path=(path/'result.json').relative_to(OUT).as_posix(),result_sha256=sha(path/'result.json')))
                need(status['status']=='ONLINE_CANDIDATE_RETURNED','Rejected endpoint, no fallback or retry')
            print(case,rep,arm,'COMPLETE',flush=True)
        io.verify();guard()
    except BaseException as exc:fatal=dict(error=repr(exc),traceback=traceback.format_exc())
    terminal=dict(status='COMPLETE' if fatal is None and len(rows)==len(info['frames'])*len(ARMS) else 'FAILED_OR_PARTIAL',
        case=case,repeat=rep,record_count=len(rows),frames=rows,fatal=fatal,wall_seconds=time.perf_counter()-started,
        process_cpu_seconds=time.process_time()-cpu,peak_sampled_rss_bytes=peak,evidence_bytes=written,freeze_sha256=frozen['identity'],reference_reads=0,
        finished_utc=datetime.now(timezone.utc).isoformat())
    save(out/'terminal.json',terminal);print(terminal['status'],len(rows),fatal,flush=True)
    return 0 if terminal['status']=='COMPLETE' else 2
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('case',choices=CASES);p.add_argument('repeat',type=int,choices=range(REPEATS));a=p.parse_args()
    with np.errstate(over='raise',invalid='raise',divide='raise',under='ignore'):raise SystemExit(run(a.case,a.repeat))
