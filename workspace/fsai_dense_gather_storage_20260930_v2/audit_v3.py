"""Independent saved-output audit; never imports candidate or solver."""
import os
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','BLIS_NUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[k]='1'
import argparse
import ctypes
from ctypes import wintypes
from collections import defaultdict
from datetime import datetime,timezone
from decimal import Decimal
from pathlib import Path
import statistics
import shutil
import time
import numpy as np
from common import HERE,ROOT,ARMS,COMPONENTS,need,read,save,sha,case_info,load

SCALARS=('status','stop','total_H','updates','counts','steps','checkpoints','preconditioners','endpoint_online','history_steps')
PRIOR_REPLAY=ROOT/'host_recurrence_replay_20260930_v1/replay-v1/result.json'
PRIOR_PIN='3b0cbc94166d593d38297dce05ad46e741e998080ca6e4cf3973cfa7f392942d'
EXTERNAL=Path('D:/CodexResearch/wafer-qeq/fsai_dense_gather_20260930_v2')

def source_key(path):
    path=path.resolve()
    if path.is_relative_to(ROOT.resolve()):return path.relative_to(ROOT).as_posix()
    need(path.is_relative_to(EXTERNAL.resolve()),'Only the admitted external evidence directory')
    return '@external/'+path.relative_to(EXTERNAL).as_posix()

def source_path(key):
    return EXTERNAL/key[len('@external/'):] if key.startswith('@external/') else ROOT/key

def exact(a,b,label):
    need(a.dtype==b.dtype and a.shape==b.shape and a.tobytes()==b.tobytes(),'Byte equality '+label)
def same_archive(left,right):
    with np.load(left,allow_pickle=False) as a,np.load(right,allow_pickle=False) as b:
        need(set(a.files)==set(b.files),'All archive fields match')
        for name in a.files:exact(a[name],b[name],name)
        return len(a.files)
def gate(candidate,baseline):
    saving=100*(1-statistics.median(candidate)/statistics.median(baseline))
    paired=[100*(1-c/b) for c,b in zip(candidate,baseline)]
    return dict(candidate=candidate,baseline=baseline,paired_savings_percent=paired,
        reduction_of_medians_percent=saving,all_paired_faster=all(c<b for c,b in zip(candidate,baseline)),
        ranges_separated=max(candidate)<min(baseline),
        robust_gate=all(c<b for c,b in zip(candidate,baseline)) and max(candidate)<min(baseline) and saving>=10)

def run(out):
    out.mkdir();start=time.perf_counter();campaign=EXTERNAL/'evidence-v1';sources={};records=[];peak=0;last=-10
    class PMC(ctypes.Structure):
        _fields_=[('cb',wintypes.DWORD),('PageFaultCount',wintypes.DWORD)]+[(n,ctypes.c_size_t) for n in
            ('PeakWorkingSetSize','WorkingSetSize','QuotaPeakPagedPoolUsage','QuotaPagedPoolUsage','QuotaPeakNonPagedPoolUsage','QuotaNonPagedPoolUsage','PagefileUsage','PeakPagefileUsage')]
    kernel=ctypes.WinDLL('kernel32',use_last_error=True);kernel.GetCurrentProcess.restype=wintypes.HANDLE
    memory=ctypes.WinDLL('psapi',use_last_error=True).GetProcessMemoryInfo
    memory.argtypes=[wintypes.HANDLE,ctypes.POINTER(PMC),wintypes.DWORD];memory.restype=wintypes.BOOL
    def guard():
        nonlocal peak,last
        need(time.perf_counter()-start<540,'540s audit bound')
        need(datetime.now(timezone.utc)<datetime(2026,9,30,4,30,tzinfo=timezone.utc),'Absolute science end')
        if time.perf_counter()-last>1:
            row=PMC();row.cb=ctypes.sizeof(row)
            need(memory(kernel.GetCurrentProcess(),ctypes.byref(row),row.cb),'RSS observation')
            peak=max(peak,int(row.WorkingSetSize));last=time.perf_counter()
            need(peak<2*1024**3 and shutil.disk_usage(out).free>=4*1024**3,'Audit resource bounds')
    def pin(path,value=None):
        guard();h=sha(path);need(value is None or value==h,'Custody '+str(path))
        sources[source_key(path)]=h;return h
    freeze=read(HERE/'CAMPAIGN_FREEZE.json');pin(HERE/'CAMPAIGN_FREEZE.json')
    for rel,h in freeze['files'].items():pin(ROOT/rel,h)
    operation=read(Path(__file__).resolve().parent/'OPERATIONAL_FREEZE.json')
    for rel,h in operation['files'].items():pin(ROOT/rel,h)
    repair=read(Path(__file__).resolve().parent/'AUDIT_V3_FREEZE.json')
    for rel,h in repair['files'].items():pin(ROOT/rel,h)
    need(operation['zero_solve_failure_preserved'] and operation['numerical_or_measurement_change']==False,'Storage-only correction')
    capture=read(EXTERNAL/'campaign-capture-v1/result.json');pin(EXTERNAL/'campaign-capture-v1/result.json')
    need(capture['passed'] and capture['known_terminated'] and capture['returncode']==0,'Known campaign termination')
    terminal=read(campaign/'candidates-terminal.json');pin(campaign/'candidates-terminal.json')
    need(terminal['status']=='COMPLETE_ONLINE_CAMPAIGN' and terminal['record_count']==324 and terminal['reference_reads']==0,'Complete declared campaign')
    need(terminal['freeze_sha256']==sha(HERE/'CAMPAIGN_FREEZE.json'),'Candidate freeze binding')
    need(datetime.fromisoformat(terminal['finished_utc'])<=datetime.fromisoformat(capture['finished_utc']),'Terminal before supervisor closure')
    pin(PRIOR_REPLAY,PRIOR_PIN);prior=read(PRIOR_REPLAY)
    need(prior['status']=='PASS_COMPLETE_SAVED_HOST_RECURRENCE' and prior['arithmetic_trajectories_recomputed']==216,'Prior complete replay')
    expected={(case,r,a,s) for case in ('water','cho') for r in range(3) for a in ARMS for s in case_info(case)['steps']}
    found=set()
    # Authenticate every new result, trace, factor and prior counterpart BEFORE references.
    for row in terminal['frames']:
        key=(row['case'],row['repeat'],row['arm'],row['step']);need(key not in found and key in expected,'Unique intended record');found.add(key)
        p=campaign/row['result_path'];need(p.resolve().is_relative_to(campaign.resolve()),'Scoped record path');pin(p,row['result_sha256']);rec=read(p)
        need(tuple(rec[k] for k in ('case','repeat','arm','step'))==key,'Record identity')
        pin(campaign/rec['trace_path'],rec['trace_sha256'])
        if rec['factor_path']:pin(campaign/rec['factor_path'],rec['factor_sha256'])
        info=case_info(rec['case']);oldarm='jacobi-cubic' if rec['arm']=='jacobi-cubic' else 'fixed-cubic'
        op=info['base']/'evidence-v1'/f"r{rec['repeat']}"/oldarm/f"frame-{rec['step']}"/'result.json'
        pin(op,prior['sources'][op.relative_to(ROOT).as_posix()]);old=read(op)
        ot=info['base']/'evidence-v1'/old['trace_path'];pin(ot,prior['sources'][ot.relative_to(ROOT).as_posix()])
        fields=same_archive(campaign/rec['trace_path'],ot)
        for k in SCALARS:need(rec[k]==old[k],'Arithmetic scalar/counter/history '+k)
        if rec['factor_path']:
            of=info['base']/'evidence-v1'/old['factor_path'];pin(of,prior['sources'][of.relative_to(ROOT).as_posix()]);same_archive(campaign/rec['factor_path'],of)
        need(set(rec['components_seconds'])==set(COMPONENTS),'Complete disjoint ledger')
        total=sum(Decimal(str(rec['components_seconds'][k])) for k in COMPONENTS)
        need(all(np.isfinite(v) and v>=0 for v in rec['components_seconds'].values()),'Finite nonnegative costs')
        need(abs(total-Decimal(str(rec['method_seconds'])))<Decimal('1e-12'),'Decimal total reconciliation')
        records.append((rec,fields))
    need(found==expected,'All324')
    endpoint=[];refchecks=[]
    for case in ('water','cho'):
        info=case_info(case);audit=load('old_'+case+'_audit',info['base']/'audit.py');audit.guard=guard
        if case=='cho':
            meta=info['base']/'reference-v1/result.json';pin(meta);audit.REFERENCE_METADATA=read(meta)
            need(audit.REFERENCE_METADATA['status']=='PASS_POST_TERMINAL_CHO105_REFERENCES','CHO reference metadata')
        with np.load(info['init'],allow_pickle=False) as z:inv=z['permutation_old_to_new'].copy()
        sequence=read(info['inputs']/'solver-sequence.json')
        for frame in sequence['frames']:
            guard();H,z,ref,rcheck=audit.load_frame(frame['step'],frame['manifest_sha256']);refchecks.append(dict(case=case,**rcheck))
            for rec,fields in records:
                if rec['case']!=case or rec['step']!=frame['step']:continue
                with np.load(campaign/rec['trace_path'],allow_pickle=False) as arr:q=arr['final_q'][inv].astype(np.float64)
                result=audit.quality(H,z['chi'].astype(np.float64),q,ref);need(result['joint_pass'],'Independent original-H32 endpoint')
                endpoint.append(dict(case=case,repeat=rec['repeat'],arm=rec['arm'],step=rec['step'],trace_fields_matched=fields,**result))
    totals={};components={};counters={};comparisons=[]
    for case in ('water','cho'):
        totals[case]={};components[case]={};counters[case]={}
        for arm in ARMS:
            totals[case][arm]=[];components[case][arm]=[];counters[case][arm]=[]
            for r in range(3):
                rows=[a for a,_ in records if a['case']==case and a['arm']==arm and a['repeat']==r]
                sums={k:sum(float(a['components_seconds'][k]) for a in rows) for k in COMPONENTS}
                totals[case][arm].append(sum(sums.values()));components[case][arm].append(sums)
                counters[case][arm].append(dict(H=sum(a['total_H'] for a in rows),updates=sum(a['updates'] for a in rows),
                    factor_products=sum(a['counts'].get('factor_products',0) for a in rows)))
        for baseline in ('jacobi-cubic','original-fixed-cubic'):
            comparisons.append(dict(case=case,candidate_arm='dense-fixed-cubic',baseline_arm=baseline,
                **gate(totals[case]['dense-fixed-cubic'],totals[case][baseline])))
    method=sum(a['method_seconds'] for a,_ in records);evidence=sum(a['evidence_seconds'] for a,_ in records)
    need(terminal['wall_seconds']>=method+evidence,'Orchestration accounting nonnegative')
    for rel,h in sources.items():need(sha(source_path(rel))==h,'Sources unchanged')
    guard();save(out/'result.json',dict(status='PASS_ALL_324_ENDPOINTS_AND_PRIOR_TRACE_EQUIVALENCE',
        endpoints=endpoint,reference_checks=refchecks,totals=totals,components=components,counters=counters,comparisons=comparisons,
        campaign_terminal_sha256=sha(campaign/'candidates-terminal.json'),sources=sources,
        timing=dict(method_seconds=method,evidence_seconds=evidence,orchestration_seconds=terminal['wall_seconds']-method-evidence,
            wall_seconds=terminal['wall_seconds'],process_cpu_seconds=terminal['process_cpu_seconds'],peak_sampled_rss_bytes=terminal['peak_sampled_rss_bytes']),
        independent_original_equation_checks=324,all_trace_arrays_and_arithmetic_scalars_equal=True,
        fresh_full_recurrence_replay=False,transfers_prior_same_author_full_replay=True,native_result=False,
        unseen_cohort=False,novelty_claim=False,publication_ready=False,
        utc=datetime.now(timezone.utc).isoformat(),wall_seconds=time.perf_counter()-start,peak_sampled_rss_bytes=peak,
        external_evidence_root=str(EXTERNAL),storage_only_operational_revision=True))
    print('PASS_ALL_324_ENDPOINTS_AND_PRIOR_TRACE_EQUIVALENCE',comparisons,flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);run(p.parse_args().output)
