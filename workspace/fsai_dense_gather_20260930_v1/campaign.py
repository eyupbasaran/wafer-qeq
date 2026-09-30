"""One matched three-arm campaign, unchanged operators, no reference reads."""
import os
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','BLIS_NUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[k]='1'
import argparse
from datetime import datetime,timezone
from pathlib import Path
import shutil
import sys
import time
import traceback
import numpy as np
import scipy
import builder
from common import HERE,ROOT,ARMS,COMPONENTS,need,read,save,sha,case_info,old_candidate

def freeze_check():
    f=read(HERE/'CAMPAIGN_FREEZE.json')
    for rel,pin in f['files'].items():need(sha(ROOT/rel)==pin,'Campaign identity '+rel)
    return f

def run(out):
    need(datetime.now(timezone.utc)<datetime(2026,9,30,4,5,tzinfo=timezone.utc),'Latest launch04:05')
    out.mkdir();began=time.perf_counter();cpu=time.process_time();freeze_check()
    need(read(HERE/'qualification-capture-v1/result.json')['passed'],'Qualification child passed')
    frames=[];fatal=None;peak=0;written=0;last=-10;active=None;sample=[];path=None;state={};op=None
    def guard():
        nonlocal peak,last
        elapsed=time.perf_counter()-began
        need(elapsed<540,'540s internal campaign boundary')
        need(datetime.now(timezone.utc)<datetime(2026,9,30,4,30,tzinfo=timezone.utc),'Absolute science boundary')
        if elapsed-last>1 and active is not None:
            peak=max(peak,active.loader.rss());last=elapsed
            need(peak<2*1024**3 and written<2*1024**3 and shutil.disk_usage(out).free>=4*1024**3,'Resource bounds')
    save(out/'intent.json',dict(planned=324,orders=[list(ARMS[i:]+ARMS[:i]) for i in range(3)],
        source_freeze_sha256=sha(HERE/'CAMPAIGN_FREEZE.json'),reference_reads=0,
        began_utc=datetime.now(timezone.utc).isoformat(),python=sys.version,numpy=np.__version__,scipy=scipy.__version__,
        thread_limits={k:os.environ[k] for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS')},
        bounds=dict(internal_seconds=540,outer_seconds=600,rss_bytes=2*1024**3,evidence_bytes=2*1024**3)))
    try:
        for case in ('water','cho'):
            info=case_info(case);active=old_candidate(case);active.builder.guard=guard
            oldfreeze=read(info['base']/'FREEZE.json')
            sequence=active.loader.load_sequence(info['inputs']/'solver-sequence.json',oldfreeze['sequence_sha256'])
            if case=='water':active.loader.pins()
            with np.load(info['init'],allow_pickle=False) as z:
                p=z['permutation_new_to_old'].copy();inv=z['permutation_old_to_new'].copy()
            need(np.array_equal(np.sort(p),np.arange(info['n'])) and np.array_equal(inv[p],np.arange(info['n'])),'Permutation bijection')
            for repeat in range(3):
                for arm in ARMS[repeat:]+ARMS[:repeat]:
                    history=[];history_steps=[];G=None;factor_path=None;factor_sha=None
                    block_start=time.perf_counter();block_cpu=time.process_time();block_rss=active.loader.rss()
                    for frame in sequence['frames']:
                        state={};op=None;guard();step=frame['step'];path=out/case/f'r{repeat}'/arm/f'frame-{step}';path.mkdir(parents=True)
                        c={k:0. for k in COMPONENTS};ev=0.
                        t=time.perf_counter();H,z,_=active.loader.load_bundle(info['inputs']/f'frame-{step}'/'solver-only',frame['manifest_sha256'],step);c['input_load']=time.perf_counter()-t
                        t=time.perf_counter();H=H[p,:][:,p].tocsr();H.sort_indices();chi=z['chi'][p].copy();bs=z['B'][p];ws=z['w'][p];c['permutation']=time.perf_counter()-t
                        t=time.perf_counter();B=np.divide(np.float32(1),H.diagonal(),dtype=np.float32);w=B.copy()
                        need(np.array_equal(B.view('u4'),bs.view('u4')) and np.array_equal(w.view('u4'),ws.view('u4')),'Exact reciprocal')
                        c['jacobi_inverse_setup']=time.perf_counter()-t
                        if arm!='jacobi-cubic' and G is None:
                            t=time.perf_counter();H64=H.astype(np.float64);c['factor_conversion']=time.perf_counter()-t
                            t=time.perf_counter();graph=active.builder.mutual_pattern(H64,p,31);c['pattern']=time.perf_counter()-t
                            t=time.perf_counter()
                            G64,GT64,G,errs,norms=(builder.build_factor(H64,graph,guard) if arm=='dense-fixed-cubic' else active.builder.build_factor(H64,graph))
                            c['factor_build']=time.perf_counter()-t
                            factor_path=(path/'factor.npz').relative_to(out).as_posix();t=time.perf_counter()
                            active.packed(out/factor_path,G_data=G.data,G_indices=G.indices,G_indptr=G.indptr,G64_data=G64.data,
                                graph_indices=graph.indices,graph_indptr=graph.indptr,permutation=p,inverse=inv,
                                local_solve_error=errs,local_normalization=norms)
                            factor_sha=sha(out/factor_path);written+=(out/factor_path).stat().st_size;ev+=time.perf_counter()-t
                            del H64,G64,GT64,graph,errs,norms
                        t=time.perf_counter();op=(active.TimedJacobi(H,chi,B,w,'kahan_hq') if arm=='jacobi-cubic' else active.TimedFSAI(H,chi,B,w,G));c['operator_setup']=time.perf_counter()-t
                        t=time.perf_counter();incoming=np.stack(history) if history else np.empty((0,info['n']),dtype=np.float32)
                        q0=active.predict(history,info['n']);used_steps=history_steps.copy();c['history_predict']=time.perf_counter()-t
                        state={};t=time.perf_counter()
                        def solve_guard():
                            guard();need(op.count['H32_krylov']+op.count['H32_checkpoint']<400,'Actual Hcap400')
                        q,status,state=active.ops.run_with_operator(op,q0,state=state,guard=solve_guard)
                        c['solve']=time.perf_counter()-t
                        t=time.perf_counter()
                        if status['status']=='ONLINE_CANDIDATE_RETURNED':
                            history.append(q.copy());history_steps.append(step);history=history[-4:];history_steps=history_steps[-4:]
                        c['history_commit']=time.perf_counter()-t
                        t=time.perf_counter();arrays=active.ops.core.arrays(state);arrays.update(active.ops.factor_trace(op))
                        arrays.update(final_q=q,q_initial=q0,history_incoming=incoming)
                        active.packed(path/'trace.npz',**arrays);trace_sha=sha(path/'trace.npz');written+=(path/'trace.npz').stat().st_size;ev+=time.perf_counter()-t
                        rec=dict(case=case,repeat=repeat,arm=arm,step=step,status=status['status'],stop=status,
                            total_H=op.count['H32_krylov']+op.count['H32_checkpoint'],updates=op.count['completed_updates'],
                            counts=dict(op.count),steps=state.get('steps',[]),checkpoints=state.get('checkpoints',[]),
                            preconditioners=state.get('preconditioners',[]),endpoint_online=state.get('endpoint_online'),
                            history_steps=used_steps,trace_path=(path/'trace.npz').relative_to(out).as_posix(),trace_sha256=trace_sha,
                            factor_path=factor_path,factor_sha256=factor_sha,input_manifest_sha256=frame['manifest_sha256'],
                            components_seconds=c,method_seconds=sum(c.values()),evidence_seconds=ev,nested_seconds=dict(op.nested),
                            dense_temporary_bytes=8*info['n']**2 if arm=='dense-fixed-cubic' and step==info['steps'][0] else 0,
                            reference_reads=0)
                        save(path/'result.json',rec);written+=(path/'result.json').stat().st_size
                        frames.append(dict(case=case,repeat=repeat,arm=arm,step=step,result_path=(path/'result.json').relative_to(out).as_posix(),result_sha256=sha(path/'result.json')))
                        need(status['status']=='ONLINE_CANDIDATE_RETURNED','Stop failed sequence; no retry or replacement')
                        del arrays,q,H,z,incoming
                        state={};op=None
                    sample.append(dict(case=case,repeat=repeat,arm=arm,start_offset=block_start-began,
                        wall_seconds=time.perf_counter()-block_start,process_cpu_seconds=time.process_time()-block_cpu,
                        rss_start=block_rss,rss_end=active.loader.rss()))
                    print(case,repeat,arm,'COMPLETE',flush=True)
        freeze_check();guard()
    except BaseException as exc:
        fatal=dict(error=repr(exc),traceback=traceback.format_exc())
        if path is not None and state and not (path/'trace.npz').exists():
            try:
                partial=active.ops.core.arrays(state)
                if op is not None:partial.update(active.ops.factor_trace(op))
                active.packed(path/'partial-trace.npz',**partial)
                fatal['partial_trace_path']=(path/'partial-trace.npz').relative_to(out).as_posix()
                fatal['partial_trace_sha256']=sha(path/'partial-trace.npz')
            except BaseException as inner:fatal['partial_capture_error']=repr(inner)
    terminal=dict(status='COMPLETE_ONLINE_CAMPAIGN' if fatal is None and len(frames)==324 else 'PARTIAL_OR_FAILED',
        frames=frames,planned=324,record_count=len(frames),fatal=fatal,reference_reads=0,
        wall_seconds=time.perf_counter()-began,process_cpu_seconds=time.process_time()-cpu,
        peak_sampled_rss_bytes=peak,evidence_bytes=written,blocks=sample,
        freeze_sha256=sha(HERE/'CAMPAIGN_FREEZE.json'),finished_utc=datetime.now(timezone.utc).isoformat(),native_result=False)
    save(out/'candidates-terminal.json',terminal);print(terminal['status'],len(frames),fatal,flush=True)
    return 0 if fatal is None and len(frames)==324 else 2

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True)
    with np.errstate(over='raise',invalid='raise',divide='raise',under='ignore'):raise SystemExit(run(p.parse_args().output))
