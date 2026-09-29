"""Freeze all nine saved frame998 endpoints before a new source-H64 reference solve."""
import hashlib
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
BASE=HERE.parent
ROOT=HERE.parents[1]
LABELS=('ordinary','pairwise','neumaier')
ORDERS=('seed0','identity','seed1')
IDS=tuple('frame-998-'+order+'-'+label for order in ORDERS for label in LABELS)
COHORT=BASE/'arithmetic_generality_design_v1'
ORDER=BASE/'ordering_sensitivity_v1'
SOURCE=ROOT.parent/'continuation_research_20260911/temporal_source_v1/validation_v2/evidence-v1/frame-998'
PREP=ROOT.parent/'continuation_research_20260911/warm_start_v1/inputs/evidence-v1/frame-998'
REF=PREP.parents[1]/'reference_math.py'
QUALITY=Path('C:/Users/eyupa/Documents/ChatGPT/SC Asia/experiments/resident_solver_v1/cpu_control997_v1/audit_control.py')
PINS={
    COHORT/'plan.json':'5095b164039e62b13dbbdd34ae2f719c74065251f73162107c607fe870043dd8',
    COHORT/'audit-result-v1.json':'5e8a6126d78746c67fc839000d5ca24a029619223984c007ecab3e4b5fdbec7d',
    ORDER/'plan.json':'fc39235e98f60d8c2c76c70c8677bbeda483e885ee4ffa7a64ee74d040e09776',
    ORDER/'audit-result-v1.json':'535d735ca1302cd712b133439e63b42ec8b7844db5ce1f85817c550b74f795d7',
    SOURCE/'validation.json':'7dc3427e38f71db6f7cc4bb3568f06ee951619e36545ac9a8b0e5a13e899a3e7',
    PREP/'result.json':'f1b759e46bfe4db1118507489360f335995e000e2aa2bb3ed88ceaf31cdcb1b8',
    REF:'cac960f74267af6a81978f2af3b9f12a2ca9fe16ffe4593236e2eecb80a131a9',
    QUALITY:'0cb71b84c63f840d5e08c9b86eb22ea6f9de01985237e9638e2a32ed6f268085'}


def need(ok,label):
    if not bool(ok):raise ValueError(label)


def identity(path):
    path=Path(path);need(path.is_file() and not path.is_symlink() and path.stat().st_size<=128*1024**2,'Bounded regular input')
    raw=path.read_bytes();return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())


def record(path,expected=None):
    value=identity(path)
    need(expected is None or value==expected or value['sha256']==expected,'Exact preserved input '+str(path))
    return dict(path=str(Path(path).resolve()),**value)


def read(path):return json.loads(Path(path).read_bytes())


def prospective():
    pinned=[record(path,sha) for path,sha in PINS.items()]
    prep=read(PREP/'result.json');source=read(SOURCE/'validation.json')
    need(prep['status']=='PASS_REPRESENTED_H32_REFERENCE' and source['status']=='PASS_SOURCE_FRAME'
         and prep['source_validation_sha256']==PINS[SOURCE/'validation.json'],'Qualified original source and represented preparation')
    need(prep['source_outputs']==source['outputs'],'Same source matrix and vectors')
    inputs={name:record(SOURCE/name,value) for name,value in prep['source_outputs'].items()}
    for name in ('solver-only/h32_csr.npz','solver-only/solver-inputs.npz','reference/reference-vectors.npz'):
        inputs[name]=record(PREP/name,prep['outputs'][name])
    oldplan=read(COHORT/'plan.json');newplan=read(ORDER/'plan.json')
    audits={'seed0':read(COHORT/'audit-result-v1.json'),'identity':read(ORDER/'audit-result-v1.json')}
    need(audits['seed0']['status']=='PASS_ALL_TWELVE_ARITHMETIC_OUTCOMES_AUDITED'
         and audits['identity']['status']=='PASS_ALL_SIX_ORDERING_OUTCOMES_AUDITED','Complete prior denominator audits')
    cases=[]
    for order in ORDERS:
        folder=COHORT if order=='seed0' else ORDER
        audit=audits['seed0' if order=='seed0' else 'identity']
        permutation=oldplan['frames']['998']['inputs']['permutation.npz'] if order=='seed0' else newplan['orderings'][order]['inputs']['permutation.npz']
        record(permutation['path'],{k:permutation[k] for k in ('bytes','sha256')})
        for label in LABELS:
            old_id='frame-998-'+label if order=='seed0' else 'frame-998-'+order+'-'+label
            matches=[x for x in audit['cases'] if x['case_id']==old_id]
            need(len(matches)==1,'Unique retained outcome');case=matches[0]
            need(case['completed_scientific_outcome'] is True and case['full_replay_performed'] is True
                 and case['scientific_attempts']==1 and isinstance(case['endpoint'],dict),'Completed audited endpoint including cap/failure')
            paths={name:record(folder/'cases'/old_id/name,case['source_case_files'][name]) for name in ('intent.json','result.json','vectors.npz')}
            watchdog={name:record(folder/('capture-'+old_id+'-v1')/name,value) for name,value in case['watchdog_files'].items()}
            cases.append(dict(case_id='frame-998-'+order+'-'+label,source_case_id=old_id,ordering=order,arithmetic=label,
                files=paths,watchdog=watchdog,permutation=permutation,prior_status=case['status'],prior_qualified=case['qualified'],
                prior_endpoint=case['endpoint'],prior_counts=case['actual_reported_counts']))
    need([x['case_id'] for x in cases]==list(IDS),'All nine fixed outcomes without selection')
    return dict(schema='frame998-source-precision-posthoc-v1',frame=998,n=3000,nnz=prep['geometry']['nnz'],
        cases=cases,case_order=list(IDS),inputs=inputs,source_records=pinned,
        reference_module=record(REF,PINS[REF]),quality_module=record(QUALITY,PINS[QUALITY]),
        local_files={n:identity(HERE/n) for n in ('prepare.py','run.py','test_control.py','PROTOCOL.md')},
        residual_limit=1e-6,charge_limit=1e-6,neutrality_limit=2**-24,
        source_reference_factorizations=2,source_reference_solve_calls=2,source_reference_rhs=3,
        new_solver_trajectories=0,outer_seconds=180,cooperative_seconds=160,attempts=1,automatic_retry=False,
        posthoc_exploratory=True,old_acceptances_modified=False,native_execution=False,performance_claimed=False)


def main():
    need(not(HERE/'plan.json').exists() and not(HERE/'output-v1').exists(),'Fresh diagnostic preparation')
    cap=read(HERE/'tests-v2/result.json')
    need(cap['passed'] is True and cap['known_terminated'] is True and cap['returncode']==0 and cap['failure'] is None,'Bounded toy tests passed')
    plan=prospective()
    with (HERE/'plan.json').open('x',encoding='utf8') as stream:json.dump(plan,stream,indent=2,allow_nan=False)
    print(json.dumps(dict(status='PASS_NINE_ENDPOINT_DIAGNOSTIC_PLAN_FROZEN',plan=identity(HERE/'plan.json'),scientific_runs=0)))


if __name__=='__main__':main()
