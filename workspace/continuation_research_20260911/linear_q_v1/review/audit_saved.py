"""One bounded independent saved-reference/linear-charge trace audit.

No producer import, factorization, solve, trajectory or network operation.
"""
import time
START=time.perf_counter()
import argparse
from collections import Counter
import hashlib
import os
from pathlib import Path
import statistics
import sys
import traceback
import numpy as np
import scipy
from scipy import sparse
from audit_common import Custody,Guard,archive,identity,load_json,need,outer_receipt,save
from audit_trace import audit_trace,same
from trace_contract import trace_inventory
from check_equations import represented_inputs,saved_equations,REF_KEYS
from predictor_contract import expected_prediction,expected_commit,external_counts,distinguishing_metrics,exact,PREDICTOR_POLICY,HISTORY_SCOPE

HERE=Path(__file__).resolve().parent
WARM=HERE.parents[1]/'warm_start_v1'
STEPS=list(range(997,1017))
SOURCE=HERE.parents[1]/'temporal_source_v1/validation_v2/evidence-v1'
SOURCE_SHA='ba2530d8436dcaa8667af3264bca8ec47c49b00c3f10a17dd311c84a9a24fc32'
SOURCE_OUTER_SHA='302b6124090ef9b5d8b829932bf24781a7a452a29d8084d182b2b9250e8c90f5'
PREPARATION_SHA='2d4bb46381517a74dc7d1187e910792a5b29084532615feedbebffabc90584cb'
PREPARATION_OUTER_SHA='dc6cf0e3c7210dfe30d8baa8c43436e591c00af50df4fe5b0c0e33979b3bd6fe'
SEQUENCE_SHA='98f29d2dbb1a18c760f80018b6aff26803e12e31f152c062536bbde633172d8b'
BASELINE_SHA='f1a60797f3442f1e8f49fa111c3579f420f5fab16abfb9aa8b8dc4a579cce0ee'
BASELINE_OUTER_SHA='91ad2b729bb000fa7663109dcf1de0c18c4bd9285071afbaae7225bab5ef3f8c'
OUTPUTS={'solver-only/h32_csr.npz','solver-only/solver-inputs.npz','solver-only/manifest.json','reference/reference-vectors.npz'}
REF_COUNTS=dict(factorizations_started=2,factorizations_completed=2,solve_calls_started=2,
                solve_calls_completed=2,scalar_rhs_solutions_completed=3,validation_scalar_H_applications=4)
THRESHOLDS=dict(aux_relative_l2=1e-11,projected_eta=1e-11,neutrality_abs=1e-10,
                cross_q_scaled=1e-10,saved_kkt_full_relative_l2=1e-11)
SCIENCE={'ONLINE_CANDIDATE_RETURNED','ITERATION_CAP','ZERO_RHS_ONLINE_CHECK_FAIL','NUMERICAL_BREAKDOWN'}

def model_setup(observed,H):
    lengths=np.diff(H.indptr)
    expected=dict(coefficient_products_per_call=int(H.nnz),add_sub_operations_per_call=4*int(H.nnz),
        accumulation_order='canonical CSR row order; zero initial sum and correction',
        persistent_numpy_bytes=int(H.nnz)*(np.dtype(np.intp).itemsize+H.indices.dtype.itemsize+H.data.dtype.itemsize),
        accumulator_bytes_per_call=8*H.shape[0],maximum_active_rows=int(np.count_nonzero(lengths)),
        maximum_row_entries=int(lengths.max(initial=0)),
        memory_note='CPU model only; array bytes exclude Python objects and transient gather/ufunc arrays; not a per-PE footprint')
    need(observed==expected,'All Kahan model setup fields')

def sequence_summary(frames):
    """An offline-invalid predecessor excludes every later frame from success."""
    first_invalid=None
    for frame in frames:
        passes=frame.get('complete_trace_verified') is True and frame['source_status']=='ONLINE_CANDIDATE_RETURNED' and frame['trace']['endpoint_quality']['joint_pass']
        if not passes and first_invalid is None:first_invalid=frame['step']
        frame['independent_endpoint_pass']=bool(passes)
        frame['dependent_sequence_valid']=bool(passes and first_invalid is None)
        frame['false_online_acceptance']=bool(frame['source_status']=='ONLINE_CANDIDATE_RETURNED' and not passes)
    groups={}
    for name,selected in [('all',frames),('bootstrap',[f for f in frames if f['step']<=1000]),
                           ('evaluation',[f for f in frames if f['step']>=1001])]:
        costs=Counter();updates=[];initial=0
        for frame in selected:
            costs.update(frame['counts'])
            if frame['complete_trace_verified']:
                updates.append(frame['trace']['updates']);initial+=int(frame['trace']['initial_checkpoint_accepted'])
        groups[name]=dict(attempted_frames=len(selected),validated_sequence_frames=sum(f['dependent_sequence_valid'] for f in selected),
            completed_trace_frames=len(updates),initial_checkpoint_acceptances=initial,
            correction_updates=updates,median_corrections=statistics.median(updates) if updates else None,
            worst_corrections=max(updates) if updates else None,all_attempted_counts=dict(costs),
            cost_scope='All attempted work, including failed/invalid-dependent frames; no accepted-solve speed claim')
    return dict(first_invalid_step=first_invalid,scientific_gate_pass=len(frames)==20 and first_invalid is None,
        invalid_dependent_steps=[f['step'] for f in frames if first_invalid is not None and f['step']>first_invalid],groups=groups)

def audit(args,guard):
    need(all(os.environ.get(k)=='1' for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS')),'Single-thread audit')
    custody=Custody()
    records={name:custody.read(getattr(args,name),getattr(args,name+'_sha256')) for name in
             ('preparation','preparation_outer','candidate','candidate_outer')}
    prep=records['preparation'];candidate=records['candidate'];base=args.preparation.parent;run=args.candidate.parent
    need(args.preparation_sha256==PREPARATION_SHA and args.preparation_outer_sha256==PREPARATION_OUTER_SHA and
         args.preparation.resolve()==(WARM/'inputs/evidence-v1/result.json').resolve() and
         args.preparation_outer.resolve()==(WARM/'inputs/launch-v1/result.json').resolve(),'Unchanged fixed input/reference preparation')
    baseline=custody.read(WARM/'review/evidence-v1/result.json',BASELINE_SHA)
    baseline_outer=custody.read(WARM/'review/launch-v1/result.json',BASELINE_OUTER_SHA)
    need(baseline['status']=='PASS_INDEPENDENT_WARM_START_SAVED_AUDIT' and baseline['scientific_gate_pass'] is True and
         baseline['first_invalid_step'] is None and [f['step'] for f in baseline['frames']]==STEPS and
         baseline['source_result_sha256']==SOURCE_SHA and baseline['preparation_result_sha256']==PREPARATION_SHA and
         baseline_outer['passed'] is True and baseline_outer['known_terminated'] is True and baseline_outer['returncode']==0 and
         baseline_outer['processes']==1 and baseline_outer['failure'] is None and baseline_outer['limit_seconds']==180 and
         not (WARM/'review/evidence-v1/final_resource_failure.json').exists(),'Qualified fixed previous-charge comparison')
    for name in ('plan','input_plan','candidate_plan'):custody.bind(getattr(args,name),getattr(args,name+'_sha256'))
    producer_paths={'generate_window.py':WARM/'inputs/generate_window.py','reference_math.py':WARM/'inputs/reference_math.py',
                    **{name:HERE.parent/'candidate'/name for name in ('driver.py','core.py','kahan_model.py','blocked_model.py','predictor.py')}}
    expected_scripts={}
    for name,path in producer_paths.items():
        pin=getattr(args,name.replace('.py','').replace('_model','')+'_sha256')
        custody.bind(path,pin);expected_scripts[name]=pin
    source=custody.read(SOURCE/'result.json',SOURCE_SHA)
    source_outer=custody.read(SOURCE.parent/'launch-v1/result.json',SOURCE_OUTER_SHA)
    need(source['status']=='PASS_TWENTY_TEMPORAL_SOURCE_FRAMES' and
         [f['timestep'] for f in source['frames']]==STEPS and source['confirmed_completed_validator_H_applications']==100 and
         source['potential_unconfirmed_H_applications']==0 and source['source_or_candidate_runs']==source['reference_solves']==0,'Qualified source window')
    need(source_outer['passed'] is True and source_outer['known_terminated'] is True and source_outer['returncode']==0 and
         source_outer['processes']==1 and source_outer['failure'] is None,'Qualified source outer receipt')
    need(not (SOURCE/'final_resource_failure.json').exists() and not (base/'final_resource_failure.json').exists(),'No final resource failures')
    need(prep['schema']=='temporal-represented-reference-window-v1' and prep['status']=='PASS_TWENTY_REPRESENTED_REFERENCES' and
         [f['step'] for f in prep['frames']]==STEPS and prep['counts']=={k:20*v for k,v in REF_COUNTS.items()},'Complete fixed reference preparation')
    need(prep['source_result_sha256']==SOURCE_SHA and prep['source_outer_sha256']==SOURCE_OUTER_SHA and
         Path(prep['source_root']).resolve()==SOURCE.resolve() and prep['plan_sha256']==args.input_plan_sha256 and
         prep['scripts']=={k:expected_scripts[k] for k in ('generate_window.py','reference_math.py')},'Preparation bindings')
    need(prep['candidate_solves']==prep['child_processes_launched']==0 and prep['H64_charge_reference_computed'] is False,'Reference preparation scope')
    outer_receipt(records['preparation_outer'],600,producer_paths['generate_window.py'],
        {'--plan':args.input_plan,'--plan-sha256':args.input_plan_sha256,'--output':base,'--allowance':prep['resources']['allowance_seconds']})
    need(0<prep['resources']['allowance_seconds']<=540 and
         prep['resources']['active_wall_seconds']<=records['preparation_outer']['wall_seconds']+1e-6 and
         prep['resources']['process_cpu_seconds']<=records['preparation_outer']['cpu_seconds']+1e-6 and
         prep['resources']['peak_sampled_rss_bytes']<=2*1024**3 and prep['resources']['peak_sampled_output_bytes']<=1024**3,'Preparation resource accounting')
    sequence=custody.read(base/'solver-sequence.json',prep['solver_sequence_sha256'])
    need(prep['solver_sequence_sha256']==SEQUENCE_SHA,'Fixed preselected twenty input systems')
    need(set(sequence)=={'schema','frames'} and sequence['schema']=='temporal-previous-charge-inputs-v1' and
         sequence['frames']==[dict(step=f['step'],manifest_sha256=f['manifest_sha256']) for f in prep['frames']],'Closed reference-free ordered input index')
    need(candidate['status'] in ('COMPLETE_ONLINE_CANDIDATE_SEQUENCE','STOPPED_NUMERICAL_CAP_OR_BREAKDOWN') and
         candidate['sequence_sha256']==prep['solver_sequence_sha256'] and candidate['plan_sha256']==args.candidate_plan_sha256 and
         candidate['scripts']=={k:expected_scripts[k] for k in ('driver.py','core.py','kahan_model.py','blocked_model.py','predictor.py')},'Candidate invocation identity/disposition')
    need(candidate['predictor_policy']==PREDICTOR_POLICY and candidate['history_storage_scope']==HISTORY_SCOPE,
         'Single fixed predictor policy and limited storage claim')
    need(candidate['expected_steps']==STEPS and candidate['bootstrap_steps']==list(range(997,1001)) and
         candidate['evaluation_steps']==list(range(1001,1017)) and candidate['child_processes_launched']==candidate['reference_reads']==0 and
         candidate['accepted_quality_claim'] is False and candidate['performance_result'] is None and candidate['physical_hardware_result'] is False,'Fixed candidate scope')
    brief=candidate['frames'];done=[f['step'] for f in brief]
    need(done==STEPS[:len(done)] and done and candidate['candidate_invocations_started']==len(done) and
         candidate['uncompleted_steps']==STEPS[len(done):],'Contiguous candidate invocation coverage')
    need(all(f['status']=='ONLINE_CANDIDATE_RETURNED' for f in brief[:-1]),'No continuation after reported cap/breakdown')
    need((len(done)==20 and all(f['status']=='ONLINE_CANDIDATE_RETURNED' for f in brief)) if
         candidate['status']=='COMPLETE_ONLINE_CANDIDATE_SEQUENCE' else brief[-1]['status'] in SCIENCE-{'ONLINE_CANDIDATE_RETURNED'},'Sequence terminal status')
    intent=custody.read(run/'intent.json')
    need(intent['status']=='STARTED' and intent['candidate_invocations_started']==0 and intent['frames']==[] and
         intent['scripts']==candidate['scripts'] and intent['sequence_sha256']==candidate['sequence_sha256'] and
         intent['plan_sha256']==args.candidate_plan_sha256 and Path(intent['sequence_path']).resolve()==(base/'solver-sequence.json').resolve() and
         Path(intent['plan_path']).resolve()==args.candidate_plan.resolve(),'Prospective zero-call candidate intent')
    need(intent['predictor_policy']==PREDICTOR_POLICY and intent['history_storage_scope']==HISTORY_SCOPE,'Prospective predictor scope')
    outer_receipt(records['candidate_outer'],120,producer_paths['driver.py'],{'--sequence':base/'solver-sequence.json',
        '--sequence-sha256':candidate['sequence_sha256'],'--plan':args.candidate_plan,'--plan-sha256':args.candidate_plan_sha256,
        '--output':run,'--allowance':intent['allowance_seconds']})
    need(candidate['wall_seconds']<=records['candidate_outer']['wall_seconds']+1e-6 and
         candidate['process_cpu_seconds']<=records['candidate_outer']['cpu_seconds']+1e-6 and
         candidate['peak_sampled_rss_bytes']<=2*1024**3 and candidate['peak_sampled_output_bytes']<=2*1024**3,'Candidate resource accounting')
    need({p.name for p in run.iterdir()}=={'intent.json','result.json',*[f'frame-{k}' for k in done]},'Closed candidate output tree')
    need({p.name for p in base.iterdir()}=={'intent.json','result.json','solver-sequence.json',*[f'frame-{k}' for k in STEPS]},'Closed reference output tree')
    frames=[];ref_reports=[];prior_types=None;histories=[]
    audit_H=0;candidate_H=0
    for index,step in enumerate(STEPS):
        guard();summary=source['frames'][index];folder=base/f'frame-{step}';sf=SOURCE/f'frame-{step}'
        src=custody.read(sf/'validation.json',summary['validation_sha256'])
        need(src['status']=='PASS_SOURCE_FRAME' and src['failed_gates']==[] and src['timestep']==step and
             src['gates'] and all(type(v) is bool and v for v in src['gates'].values()),'Passing source frame')
        need(set(src['outputs'])=={'source_hessian_csr.npz','source_vectors.npz'},'Source array map')
        for name,spec in src['outputs'].items():custody.bind(sf/name,spec=spec)
        reference=custody.read(folder/'result.json',prep['frames'][index]['result_sha256'])
        need(reference['schema']=='temporal-represented-h32-reference-v1' and reference['status']=='PASS_REPRESENTED_H32_REFERENCE' and
             reference['case_id']==f'R1_{step}' and reference['timestep']==step and reference['failed_gates']==[] and
             reference['thresholds']==THRESHOLDS and reference['counts']==REF_COUNTS and
             reference['gates'] and all(type(v) is bool and v for v in reference['gates'].values()),'Reference case/thresholds/counts/gates')
        need(reference['source_validation_sha256']==summary['validation_sha256'] and Path(reference['source_validation_path']).resolve()==(sf/'validation.json').resolve() and
             reference['source_outputs']==src['outputs'] and reference['source_metadata']==src['source_metadata'],'Reference source binding')
        need(not folder.is_symlink() and not (folder/'reference').is_symlink() and set(reference['outputs'])==OUTPUTS and {p.name for p in folder.iterdir()}=={'result.json','solver-only','reference'} and
             {p.name for p in (folder/'reference').iterdir()}=={'reference-vectors.npz'},'Reference exact output closure')
        for name,spec in reference['outputs'].items():custody.bind(folder/name,spec=spec)
        bundle=folder/'solver-only';manifest=custody.read(bundle/'manifest.json',sequence['frames'][index]['manifest_sha256'])
        need(not bundle.is_symlink() and {p.name for p in bundle.iterdir()}=={'manifest.json','h32_csr.npz','solver-inputs.npz'} and
             set(manifest)=={'schema','case_id','files','n','nnz','vector_names','vector_dtype'} and
             manifest['schema']=='temporal-fp32-solver-only-v1' and manifest['case_id']==f'R1_{step}' and manifest['n']==3000 and
             manifest['vector_names']==['chi','B','w'] and manifest['vector_dtype']=='float32' and
             set(manifest['files'])=={'h32_csr.npz','solver-inputs.npz'},'Closed reference-free solver bundle')
        for name,pin in manifest['files'].items():custody.bind(bundle/name,pin)
        H64=sparse.load_npz(sf/'source_hessian_csr.npz')
        csr=archive(bundle/'h32_csr.npz',{'data','indices','indptr','format','shape'})
        need(csr['format'].shape==() and csr['format'].item()==b'csr' and np.array_equal(csr['shape'],[3000,3000]),'Exact solver matrix archive ABI')
        H=sparse.csr_matrix((csr['data'],csr['indices'],csr['indptr']),shape=(3000,3000));del csr
        srcv=archive(sf/'source_vectors.npz',{'raw_atom_values','atom_ids','atom_types'},exact=False)
        raw=srcv['raw_atom_values'];ids=srcv['atom_ids'];types=srcv['atom_types']
        need(raw.dtype==np.float64 and raw.shape==(3000,13) and np.isfinite(raw).all() and
             np.array_equal(raw[:,6],-raw[:,0]) and np.all(raw[:,7]==-1),'Source atom/RHS sign ABI')
        need(ids.dtype==types.dtype==np.int64 and np.array_equal(ids,np.arange(1,3001,dtype=np.int64)) and
             types.shape==(3000,) and np.count_nonzero(types==1)==1000 and np.count_nonzero(types==2)==2000,'Fixed sorted atom/type ownership')
        need(prior_types is None or np.array_equal(prior_types,types),'Exact temporal atom identity/types');prior_types=types.copy()
        inputs=archive(bundle/'solver-inputs.npz',{'chi','B','w'})
        quant=represented_inputs(H64,raw[:,0],H,inputs)
        need(H.shape==(3000,3000) and H.nnz==manifest['nnz']==summary['source_nnz'],'Actual frame nnz/pattern')
        del H64,srcv,raw,ids,types
        refs=archive(folder/'reference/reference-vectors.npz',REF_KEYS)
        equations=saved_equations(H,inputs['chi'],refs,guard);audit_H+=equations['audit_H32_products']
        ref_reports.append(dict(step=step,reference_result_sha256=prep['frames'][index]['result_sha256'],
            represented_inputs=quant,equations=equations))
        if step in done:
            rf=run/f'frame-{step}';r=custody.read(rf/'result.json',brief[index]['result_sha256'])
            need(not rf.is_symlink() and {p.name for p in rf.iterdir()}=={'result.json','vectors.npz'} and r['step']==step and r['case_id']==f'R1_{step}' and
                 r['arm']=='kahan_hq' and r['status']==brief[index]['status'] and r['counts']==brief[index]['counts'] and
                 r['phase']==('bootstrap' if step<=1000 else 'evaluation') and r['previous_candidate_step']==(None if step==997 else step-1) and
                 r['no_reference_inputs'] is True and r['bundle_manifest']==manifest and r['bundle_sha256']==sequence['frames'][index]['manifest_sha256'],'Candidate frame contract')
            incoming,prediction=expected_prediction(step,histories,3000)
            exact(r['predictor'],prediction,'Independent predictor/history metadata')
            need(r['initial_charge_sha256']==prediction['incoming_charge_sha256'] and r['failure_stage'] is None,
                 'Separate FP32 predictor incoming identity and completed capture')
            need(r['initialization_counts_scope']=='Initial checkpoint primitive delta only; excludes earlier denominator/d setup and the initial_paid_checkpoints marker, all of which remain included in counts.','Narrow initial-checkpoint cost label')
            custody.bind(rf/'vectors.npz',r['vectors_sha256']);a=archive(rf/'vectors.npz',set(r['array_inventory']))
            need(r['array_inventory']=={k:dict(shape=list(v.shape),dtype=str(v.dtype)) for k,v in a.items()},'Recorded trace ABI')
            model_setup(r['checkpoint_model_setup'],H)
            if r['status']=='NUMERICAL_BREAKDOWN':
                trace=None;complete=False
                need(step==done[-1],'Breakdown stops sequence')
            else:
                trace_inventory(a,r,3000,'kahan_hq')
                trace=audit_trace(H,inputs['chi'],inputs['B'],inputs['w'],'kahan_hq',a,r,200,refs['q_kkt'],guard,q_initial=incoming)
                candidate_H+=trace['audit_only_H_applications'];complete=True
            histories,commit=expected_commit(step,histories,a.get('last_q'),r['status'],3000)
            exact(r['history_commit'],commit,'Independent history commit/retention')
            prediction_counts=external_counts(prediction,commit)
            exact(r['predictor_counts'],prediction_counts,'Separate predictor primitive/copy ledger')
            exact(brief[index]['predictor_counts'],prediction_counts,'Summary predictor primitive/copy ledger')
            frame=dict(step=step,source_status=r['status'],complete_trace_verified=complete,trace=trace,counts=r['counts'],
                predictor=prediction,history_commit=commit,predictor_counts=prediction_counts)
            if complete:frame.update(distinguishing_metrics(r,trace))
            if not complete:frame['assurance_limit']='Captured numerical breakdown; partial trace arithmetic is not qualified by this complete-trace checker.'
            frames.append(frame);save(args.output/f'frame-{step}.json',dict(reference=ref_reports[-1],candidate=frame))
            del a
        else:save(args.output/f'frame-{step}.json',dict(reference=ref_reports[-1],candidate=None))
        del H,inputs,refs;guard()
    summary=sequence_summary(frames)
    need(candidate['aggregate_counts']=={k:v['all_attempted_counts'] for k,v in summary['groups'].items()},'All/bootstrap/evaluation aggregate work')
    prediction_groups={}
    for name,selected in [('all',frames),('bootstrap',[f for f in frames if f['step']<=1000]),
                           ('evaluation',[f for f in frames if f['step']>=1001])]:
        counts=Counter()
        for frame in selected:counts.update(frame['predictor_counts'])
        prediction_groups[name]=dict(counts)
    exact(candidate['aggregate_predictor_counts'],prediction_groups,'Independent separate aggregate predictor/copy ledger')
    custody.postcheck(guard);guard()
    return dict(status='PASS_INDEPENDENT_LINEAR_Q_SAVED_AUDIT',**summary,frames=frames,reference_frames=ref_reports,
        aggregate_predictor_counts=prediction_groups,
        baseline_result_sha256=BASELINE_SHA,baseline_outer_sha256=BASELINE_OUTER_SHA,
        baseline_scope='Fixed independently qualified previous-charge sequence on exactly these same represented source-prescribed matrices.',
        independently_checked_reference_H_applications=audit_H,independent_candidate_trace_H_applications=candidate_H,
        audit_only_H_applications=audit_H+candidate_H,reference_factorizations_by_audit=0,reference_solves_by_audit=0,
        candidate_invocations_by_audit=0,source_result_sha256=SOURCE_SHA,preparation_result_sha256=args.preparation_sha256,
        candidate_result_sha256=args.candidate_sha256,source_status=candidate['status'],inputs=custody.files,
        positive_definiteness_certificate=False,physics_accuracy_certificate=False,device_performance_result=None,
        candidate_charges_drive_source_MD=False,
        scope='Twenty-frame water development window; source-prescribed MD matrices, not candidate-driven coupled MD; no matched cold baseline, physics certificate or device speed claim')

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('preparation','preparation-outer','candidate','candidate-outer','plan','input-plan','candidate-plan'):
        p.add_argument('--'+name,type=Path,required=True);p.add_argument('--'+name+'-sha256',required=True)
    for name in ('generate-window','reference-math','driver','core','kahan','blocked','predictor'):p.add_argument('--'+name+'-sha256',required=True)
    p.add_argument('--output',type=Path,required=True);p.add_argument('--allowance',type=float,default=170)
    a=p.parse_args();a.output.mkdir();guard=Guard(a.output,START,a.allowance)
    save(a.output/'intent.json',dict(arguments={k:str(v) if isinstance(v,Path) else v for k,v in vars(a).items()},
        source_reference_solves=0,candidate_invocations=0,outer_limit_required_seconds=180))
    try:result=audit(a,guard)
    except BaseException as exc:result=dict(status='FAIL_INDEPENDENT_LINEAR_Q_SAVED_AUDIT',error=repr(exc),traceback=traceback.format_exc(),
        candidate_invocations_by_audit=0,reference_solves_by_audit=0)
    result.update(resources=guard.report(),runtime_versions=dict(python=sys.version,numpy=np.__version__,scipy=scipy.__version__),
                  audit_sources={name:identity(HERE/name) for name in ('audit_saved.py','audit_common.py','audit_trace.py','trace_contract.py','independent_association.py','check_equations.py','predictor_contract.py')})
    save(a.output/'result.json',result)
    try:guard()
    except BaseException as exc:
        save(a.output/'final_resource_failure.json',dict(error=repr(exc),resources=guard.report()));return 2
    print({k:result.get(k) for k in ('status','scientific_gate_pass','first_invalid_step','audit_only_H_applications','error')})
    return 0 if result['status']=='PASS_INDEPENDENT_LINEAR_Q_SAVED_AUDIT' else 2

if __name__=='__main__':raise SystemExit(main())
