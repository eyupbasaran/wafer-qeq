"""One fresh-process numerical-equivalent lifecycle shard; no references."""
import os
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','BLIS_NUM_THREADS','NUMEXPR_NUM_THREADS'):os.environ[k]='1'
import argparse,time,shutil,traceback,sys,gc,weakref
import numpy as np
import scipy
from common import *
import io_contract as io
from engines import ProjectedCG,ConstrainedCG,Inverse,Minres,Direct
from telemetry import Meter
builder=load('lifecycle_dense_builder',ROOT/'fsai_dense_gather_20260930_v1/builder.py')
def packed(path,**arrays):
    with path.open('xb') as f:np.savez_compressed(f,**arrays)
def run(case,rep,policy,synthetic=None):
    need(policy in POLICIES and rep in range(REPEATS),'Prescribed policy and order')
    need(case in CASES or synthetic is not None,'Prescribed case')
    need((DEADLINE-datetime.now(timezone.utc)).total_seconds()>2400,'Per-shard audit and closure reserve')
    need(gc.isenabled(),'Original automatic GC remains enabled')
    if synthetic is None:
        frozen=io.verify();info=io.index(case);outroot=HERE/policy/'evidence-v1'
        geometry=INPUT_ROOT/'inputs-v1'/case/'geometry.npz';loader=io.load_frame
    else:
        frozen=dict(identity='synthetic-only');info=synthetic['info'];outroot=synthetic['outroot']
        geometry=synthetic['geometry'];loader=synthetic['loader']
    n=info['n'];out=outroot/f'{case}-r{rep}';out.mkdir(parents=True)
    active=base.old_candidate('cho')
    gc.collect() # Same pre-measurement process normalization, declared separately.
    meter=Meter();meter.start();start=time.perf_counter_ns();cpu_start=time.process_time_ns()
    rows=[];refs=[];arm_boundaries=[];rss_samples=[];peak=0;written=0;last=-2.;fatal=None
    cleanup_wall={};cleanup_cpu={};paid_wall=paid_cpu=evidence_wall=evidence_cpu=0
    history=[];steps=[];G=inverse=B=w=incoming=q0=None
    def guard():
        nonlocal last,peak
        elapsed=(time.perf_counter_ns()-start)/1e9
        need(elapsed<70 and (DEADLINE-datetime.now(timezone.utc)).total_seconds()>600,'Internal70s and closure margin')
        if elapsed-last>1:
            last=elapsed;rss=active.loader.rss();peak=max(peak,rss);rss_samples.append(dict(elapsed_seconds=elapsed,bytes=rss))
            need(peak<2*1024**3 and written<512*1024**2 and shutil.disk_usage(out).free>8*1024**3,'Resource bounds')
    active.builder.guard=guard;order=method_order(case,rep)
    save(out/'intent.json',dict(case=case,repeat=rep,policy=policy,order=order,planned=len(info['frames'])*5,
        freeze_sha256=frozen['identity'],python=sys.version,numpy=np.__version__,scipy=scipy.__version__,
        gc_enabled=True,gc_threshold=gc.get_threshold(),gc_stats_before=gc.get_stats(),initial_collection_before_measurement=True,
        started_utc=datetime.now(timezone.utc).isoformat(),reference_reads=0,thread_limits={k:os.environ[k] for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS')}))
    try:
        need(sha(geometry)==info['geometry_sha256'],'Geometry identity')
        with np.load(geometry,allow_pickle=False) as z:p=z['permutation'].copy();inv=z['inverse'].copy()
        need(np.array_equal(inv[p],np.arange(n)),'Fixed permutation')
        for arm in order:
            meter.arm=arm;history=[];steps=[];G=None;fp=None;fh=None;inverse=None
            for frame in info['frames']:
                guard();step=frame['step'];meter.step=step;path=out/arm/f'frame-{step}';path.mkdir(parents=True)
                ns={k:0 for k in COMPONENTS};cpus={k:0 for k in COMPONENTS};evns={};evcpu={}
                inverse_before=inverse.counts() if arm=='constrained-fsai' and inverse is not None else dict(B=0,G=0,GT=0,C=0)
                with meter.phase('input_load',ns,cpus):H,chi=loader(frame,n)
                with meter.phase('permutation',ns,cpus):H=H[p,:][:,p].tocsr();H.sort_indices();chi=chi[p].copy()
                with meter.phase('jacobi_inverse_setup',ns,cpus):B=np.divide(np.float32(1),H.diagonal(),dtype=np.float32);w=B.copy()
                if arm=='constrained-fsai' and G is None:
                    with meter.phase('factor_conversion',ns,cpus):H64=H.astype(np.float64)
                    with meter.phase('pattern',ns,cpus):graph=active.builder.mutual_pattern(H64,p,31)
                    with meter.phase('factor_build',ns,cpus):G64,GT64,G,errs,norms=builder.build_factor(H64,graph,guard)
                    with meter.phase('evidence',evns,evcpu):
                        fp=(path/'factor.npz').relative_to(outroot).as_posix()
                        packed(outroot/fp,G_data=G.data,G_indices=G.indices,G_indptr=G.indptr,G64_data=G64.data,
                            graph_indices=graph.indices,graph_indptr=graph.indptr,permutation=p,inverse=inv,local_solve_error=errs,local_normalization=norms)
                        fh=sha(outroot/fp);written+=(outroot/fp).stat().st_size
                    del H64,G64,GT64,graph,errs,norms
                    with meter.phase('inverse_conversion',ns,cpus):inverse=Inverse(G=G)
                    with meter.phase('constraint_setup',ns,cpus):inverse.initialize_constraint()
                elif arm=='constrained-jacobi':
                    with meter.phase('inverse_conversion',ns,cpus):inverse=Inverse(diagonal=1/H.diagonal().astype(np.float64))
                    with meter.phase('constraint_setup',ns,cpus):inverse.initialize_constraint()
                with meter.phase('operator_setup',ns,cpus):
                    op=active.TimedJacobi(H,chi,B,w,'kahan_hq')
                    if arm.startswith('constrained-'):control=ConstrainedCG(op,H,chi,inverse,guard,policy=policy)
                    elif arm=='projected-jacobi':control=ProjectedCG(op,H,chi,guard,policy=policy)
                    elif arm=='minres-kkt':control=Minres(op,H,chi,guard,policy=policy)
                    else:control=Direct(op,H,chi,guard,policy=policy)
                with meter.phase('history_predict',ns,cpus):
                    if synthetic is None:
                        fixed=HERE/'starts-v1'/case/arm/f'frame-{step}.npz'
                        need(sha(fixed)==frozen['files'][fixed.relative_to(ROOT).as_posix()],'Fixed-start identity')
                        with np.load(fixed,allow_pickle=False) as z:
                            need(set(z.files)=={'history_incoming','q_initial','history_steps'},'Solver-only fixed-start schema')
                            incoming=z['history_incoming'].copy();expected=z['q_initial'].copy();used=z['history_steps'].tolist()
                        q0=active.predict(list(incoming),n)
                        need(q0.tobytes()==expected.tobytes(),'Identical recomputed fixed predictor')
                    else:
                        incoming=np.stack(history) if history else np.empty((0,n),dtype=np.float32)
                        q0=active.predict(history,n);used=steps.copy()
                with meter.phase('solve',ns,cpus):q,status=control.solve(q0)
                with meter.phase('history_commit',ns,cpus):
                    if status['status']=='ONLINE_CANDIDATE_RETURNED':history=(history+[q.copy()])[-4:];steps=(steps+[step])[-4:]
                with meter.phase('evidence',evns,evcpu):
                    arrays=control.trace();arrays.update(final_q=q,q_initial=q0,history_incoming=incoming)
                    if arm.startswith('constrained-'):arrays.update(constraint_w=inverse.w.copy(),constraint_den=np.asarray([inverse.den]))
                    packed(path/'trace.npz',**arrays);th=sha(path/'trace.npz');written+=(path/'trace.npz').stat().st_size
                delta={k:inverse.counts()[k]-inverse_before[k] for k in inverse_before} if arm.startswith('constrained-') else dict(B=0,G=0,GT=0,C=0)
                record=dict(case=case,repeat=rep,arm=arm,step=step,policy=policy,status=status['status'],stop=status,updates=control.updates,
                    counts=dict(op.count),neutrality_corrections=control.correction_attempts,neutrality_repair=control.repair_records,neutrality_certificates=control.certificates,
                    inverse_calls=delta,inverse_initializations=int(ns['constraint_setup']>0),total_H=control.h64+op.count['H32_checkpoint']+op.count['H32_krylov'],
                    history_steps=used,trace_path=(path/'trace.npz').relative_to(outroot).as_posix(),trace_sha256=th,factor_path=fp,factor_sha256=fh,
                    checkpoints=control.checkpoints,input_sha256=frame['sha256'],reference_reads=0)
                watched={k:weakref.ref(v) for k,v in dict(controller=control,H64=control.H,fp32_operator=op).items()}
                refs.append((arm,step,watched))
                with meter.phase('controller_release',ns,cpus):
                    control.A=None;control.M=None
                    del arrays,H,chi,op,control,q
                alive={k:ref() is not None for k,ref in watched.items()}
                need(not any(alive.values()),'Released owned objects')
                record.update(components_wall_ns=ns,components_cpu_ns=cpus,components_seconds={k:v/1e9 for k,v in ns.items()},
                    method_seconds=sum(ns.values())/1e9,method_cpu_seconds=sum(cpus.values())/1e9,
                    evidence_seconds=evns['evidence']/1e9,evidence_cpu_seconds=evcpu['evidence']/1e9,lifetime_after_release=alive)
                save(path/'result.json',record);rows.append(dict(result_path=(path/'result.json').relative_to(outroot).as_posix(),result_sha256=sha(path/'result.json')))
                paid_wall+=sum(ns.values());paid_cpu+=sum(cpus.values());evidence_wall+=evns['evidence'];evidence_cpu+=evcpu['evidence']
                need(status['status']=='ONLINE_CANDIDATE_RETURNED','Rejected endpoint stops science')
            arm_boundaries.append(dict(arm=arm,objects=[dict(owner=a,step=s,alive={k:f() is not None for k,f in v.items()}) for a,s,v in refs],
                gc_stats=gc.get_stats(),rss_bytes=active.loader.rss()))
            print(case,rep,policy,arm,'COMPLETE',flush=True)
        if synthetic is None:io.verify()
        guard()
    except BaseException as exc:fatal=dict(error=repr(exc),traceback=traceback.format_exc())
    meter.arm=None;meter.step=None
    with meter.phase('terminal_cleanup',cleanup_wall,cleanup_cpu):
        G=inverse=B=w=incoming=q0=None;history.clear();steps.clear();collected=gc.collect()
    terminal_alive=[dict(arm=a,step=s,alive={k:f() is not None for k,f in v.items()}) for a,s,v in refs]
    if fatal is None and any(any(x['alive'].values()) for x in terminal_alive):fatal=dict(error='Owned objects retained after paid terminal collection')
    meter.close();elapsed=time.perf_counter_ns()-start;cpu_elapsed=time.process_time_ns()-cpu_start
    telemetry=dict(gc_events=meter.events,arm_boundaries=arm_boundaries,terminal_alive=terminal_alive,rss_samples=rss_samples,
        gc_stats_after=gc.get_stats(),terminal_collected=collected,callback_holds_controller=False)
    save(out/'telemetry.json',telemetry)
    terminal=dict(status='COMPLETE' if fatal is None and len(rows)==len(info['frames'])*5 else 'FAILED_OR_PARTIAL',case=case,repeat=rep,policy=policy,
        record_count=len(rows),frames=rows,fatal=fatal,wall_seconds=elapsed/1e9,process_cpu_seconds=cpu_elapsed/1e9,shard_wall_ns=elapsed,shard_cpu_ns=cpu_elapsed,
        phase_wall_ns=paid_wall,phase_cpu_ns=paid_cpu,evidence_wall_ns=evidence_wall,evidence_cpu_ns=evidence_cpu,
        terminal_cleanup_wall_ns=cleanup_wall['terminal_cleanup'],terminal_cleanup_cpu_ns=cleanup_cpu['terminal_cleanup'],
        complete_paid_wall_ns=paid_wall+cleanup_wall['terminal_cleanup'],complete_paid_cpu_ns=paid_cpu+cleanup_cpu['terminal_cleanup'],
        orchestration_wall_ns=elapsed-paid_wall-evidence_wall-cleanup_wall['terminal_cleanup'],
        orchestration_cpu_ns=cpu_elapsed-paid_cpu-evidence_cpu-cleanup_cpu['terminal_cleanup'],
        peak_sampled_rss_bytes=peak,evidence_bytes=written,freeze_sha256=frozen['identity'],reference_reads=0,
        telemetry_sha256=sha(out/'telemetry.json'),finished_utc=datetime.now(timezone.utc).isoformat())
    need(terminal['orchestration_wall_ns']>=0,'Disjoint wall phase accounting')
    save(out/'terminal.json',terminal);print(terminal['status'],len(rows),fatal,flush=True)
    return 0 if terminal['status']=='COMPLETE' else 2
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('case',choices=CASES);p.add_argument('repeat',type=int,choices=range(REPEATS));p.add_argument('policy',choices=POLICIES);a=p.parse_args()
    with np.errstate(over='raise',invalid='raise',divide='raise',under='ignore'):raise SystemExit(run(a.case,a.repeat,a.policy))
