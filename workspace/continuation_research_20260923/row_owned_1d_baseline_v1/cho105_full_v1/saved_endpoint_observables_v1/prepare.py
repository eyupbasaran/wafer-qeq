"""Freeze six already-qualified endpoints and four original-model references."""
import hashlib,json
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent;CHO=HERE.parent;WORK=HERE.parents[3]
DATA=WORK/'wafer-qeq/data/generated/lammps-reaxff-cho105-exact-v1'
FRAMES=(0,1,7,15)
CASES=({'case_id':'frame-0-native-abi5','frame':0,'kind':'native','abi':5},
       {'case_id':'frame-0-native-abi6','frame':0,'kind':'native','abi':6},
       *({'case_id':f'frame-{f}-centered-host','frame':f,'kind':'host-centered'} for f in FRAMES))
PINS={'matched_timing_v1/result-v1.json':'6d69cfca9d2f4988da10739cd28580552fc6389cd3c58dc0a282bd58fda6fd6d',
 'centering_screen_v1/auditv2/result-v1.json':'a3d533dbadfce32c48925eaed8d088f9cc642301e26273825ea425fc294d9e7a',
 'centered_cohort_v1/audit-result-v1.json':'d2c82b62657b5baf94fb21064db09dfc03ccc9cd04dc922cd48265c6a7c74002',
 'additional_frames_v1/reference-v1/result.json':'796e23796d9ea4bec312d5220fc4dfd0f4ce8e1d8e9502a7daff164af585763c'}
DATA_PINS={'manifest.json':'2e39c85718e8e5ce04aca92c3b80147a6d16f76b3bf7956e844ec5b93605d42b',
 'arrays.npz':'1303dd841cb78e24ce14300e4df5a538e0df7814da482f3f78cc1ebfe507ef83',
 'source-evidence.npz':'9f11bf576310804b3456802f37249a2e504bcb299e47447d96686a48f0d6df74'}
FILES=('prepare.py','model.py','run.py','test_model.py','PROTOCOL.md')

def need(v,label):
    if not bool(v):raise ValueError(label)
def identity(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def closed(raw):
    def pairs(rows):
        result={}
        for k,v in rows:need(k not in result,'Duplicate JSON key');result[k]=v
        return result
    return json.loads(raw,object_pairs_hook=pairs)

class Reader:
    def __init__(self):self.files={}
    def read(self,path,want=None):
        path=Path(path).resolve();need(path.is_file() and not path.is_symlink() and path.stat().st_size<=32*1024**2,'Bounded regular prior evidence')
        raw=path.read_bytes();got=identity(raw)
        if isinstance(want,str):need(got['sha256']==want,'Exact prior SHA '+str(path))
        elif want is not None:need(got==want,'Exact prior identity '+str(path))
        key=str(path);need(key not in self.files or self.files[key]==got,'Stable repeated evidence')
        self.files[key]=got;need(len(self.files)<=1024,'Bounded complete evidence inventory');return raw
    def json(self,path,want=None):return closed(self.read(path,want))
    def finish(self):
        for path,w in list(self.files.items()):self.read(path,w)

def bind_events(rd,folder,result):
    for event in result['events']:
        path=(folder/event['path']).resolve();need(path.is_relative_to(folder.resolve()),'Contained event path')
        rd.read(path,event['identity'])

def prior_plan(rd,folder,want):
    plan=rd.json(folder/'plan.json',want)
    for n,w in plan.get('local_files',{}).items():rd.read(folder/n,w)
    for key in ('dependencies','pins'):
        for row in plan.get(key,{}).values():
            if isinstance(row,dict) and all(k in row for k in ('path','bytes','sha256')):rd.read(row['path'],{k:row[k] for k in ('bytes','sha256')})
    return plan

def read_q(record):
    with np.load(record['q_archive'],allow_pickle=False) as z:
        if record['kind']=='native':
            a=z['final_pilot_vectors'];need(a.dtype==np.dtype('u4') and a.shape==(5,7,12),'Native terminal vector ABI')
            q=a[:,:,:3].copy().reshape(105).view('f4')
        else:
            need(set(z.files)=={'s','t','q'},'Closed accepted centered endpoint');q=z['q'].copy()
            need(q.dtype==np.dtype('f4') and q.shape==(105,),'Original host endpoint ABI')
    need(np.isfinite(q).all(),'Finite raw saved q; no corrective projection')
    return q

def prospective():
    rd=Reader();audits={name:rd.json(CHO/name,sha) for name,sha in PINS.items()}
    for name,sha in DATA_PINS.items():rd.read(DATA/name,sha)
    manifest=rd.json(DATA/'manifest.json');need(manifest['objective']=='chi^T q + 0.5 q^T H q' and manifest['atom_count']==105 and manifest['frame_count']==16,'Original QEq source scope')
    pair=audits['matched_timing_v1/result-v1.json'];need(pair['status']=='PASS_SAVED_ACCEPTED_PAIR_DESCRIPTIVE_TIMING','Accepted native pair audit')
    # This closes canonical audits, actual runtime receipt/ACK, raw capture and all readbacks.
    for path,w in pair['input_files'].items():rd.read(path,w)
    cohort=audits['centered_cohort_v1/audit-result-v1.json']
    need(cohort['status']=='PASS_ALL_THREE_CENTERED_OUTCOMES_AUDITED' and cohort['qualified_cases']==cohort['case_denominator']==3,'All fixed centered development outcomes')
    cp=prior_plan(rd,CHO/'centered_cohort_v1',cohort['plan_sha256']);rd.read(CHO/'centered_cohort_v1/audit-inputs.json',cohort['audit_inputs_sha256'])
    rows=[]
    for case in CASES:
        r=dict(case);f=case['frame']
        if case['kind']=='native':
            abi=case['abi'];arm=next(v for v in pair['arms'] if v['abi']==abi)
            final=rd.json(CHO/f'abi{abi}-native-final-audit-v3/result.json',arm['canonical_audit'])
            need(final['status']==f'PASS_NATIVE_CHO105_ABI{abi}_SOLVE' and final['native_endpoint_accepted'] is True and final['all_results_acknowledged'] is True,'Previously accepted, acknowledged native endpoint')
            control=CHO/f'runtime_control_abi{abi}_v3';returned=control/'runtime-v1/retrieved'
            receipt=rd.json(returned/'retrieval-manifest.json',arm['runtime_receipt_sha256'])
            need(receipt['job']==f'qeq-cho105-abi{abi}-full-runtime-v3-20260923' and receipt['returncode']==0,'Exact successful native receipt')
            capture=returned/'output/capture.npz';rd.read(capture,receipt['files']['output/capture.npz'])
            r.update(q_archive=str(capture.resolve()),prior_audit=str((CHO/f'abi{abi}-native-final-audit-v3/result.json').resolve()),
                prior_quality=arm['accepted_endpoint'],runtime_receipt_sha256=arm['runtime_receipt_sha256'])
        else:
            if f==0:
                audit=audits['centering_screen_v1/auditv2/result-v1.json'];base=CHO/'centering_screen_v1';folder=base/'case-v1'
                need(audit['qualified'] is True and audit['all_saved_H_and_event_arithmetic_replayed'] is True,'Frame0 complete prior centered replay')
                prior_plan(rd,base,audit['plan']);result=rd.json(folder/'result.json',audit['case_result'])
                cap=rd.json(base/'run-capture-v1/result.json',audit['production_capture']);endpoint=audit['endpoint']
                quality=audit['represented_quality'];auditpath=base/'auditv2/result-v1.json'
            else:
                audit=next(v for v in cohort['cases'] if v['frame']==f);base=CHO/'centered_cohort_v1';folder=base/'cases'/f'frame-{f}-centered'
                need(audit['qualified'] is True and audit['all_saved_H_and_event_arithmetic_replayed'] is True,'Complete prior cohort replay')
                result=rd.json(folder/'result.json',audit['result']);cap=rd.json(base/f'capture-frame-{f}-centered-v1/result.json',audit['capture'])
                endpoint=audit['endpoint'];quality=audit['represented_quality'];auditpath=base/'audit-result-v1.json'
            need(result['status']=='FIRST_ACCEPTED' and not result.get('error') and not result.get('traceback'),'Accepted prior result without late error')
            need(cap['known_terminated'] is True and cap['returncode']==0 and cap['failure'] is None,'Successful bounded prior host run')
            bind_events(rd,folder,result);rd.read(folder/'endpoint.npz',endpoint);rd.read(folder/'intent.json')
            r.update(q_archive=str((folder/'endpoint.npz').resolve()),prior_audit=str(auditpath.resolve()),prior_quality=quality)
        q=read_q(r);r['q_bits_sha256']=identity(q.view('u4').tobytes())['sha256'];rows.append(r)
    fixture=rd.json(CHO/'fixture_tools/fixture-v1/result.json','2fb1f5ae1f3a5c3dc8a5207fd68a9241c018129c0842cabadfc0ec8e34b11f1d')
    need(fixture['status']=='PASS_COMPLETE_CHO105_SOURCE_AND_REPRESENTED_REFERENCES' and not fixture.get('error') and not fixture.get('traceback'),'Prior complete reference preparation')
    additional=audits['additional_frames_v1/reference-v1/result.json'];need(not additional.get('error') and not additional.get('traceback'),'Prior references without late error')
    frames={}
    for frame in FRAMES:
        root=CHO/'fixture_tools/fixture-v1' if frame==0 else CHO/'additional_frames_v1/reference-v1'
        outputs=fixture['outputs'] if frame==0 else additional['outputs'];refs={}
        for kind in ('represented','source'):
            name=f'reference/{kind}-reference.npz' if frame==0 else f'frame-{frame}/{kind}-reference.npz'
            path=root/name;rd.read(path,outputs[name]);refs[kind]=str(path.resolve())
            assessment=fixture['references'][kind] if frame==0 else additional['frames'][str(frame)][kind]
            need(all(v is True for v in assessment['gates'].values()),'All original reference-quality checks passed')
        frames[str(frame)]=dict(frame=frame,references=refs)
    for path in ('wafer-qeq/src/waferqeq/reaxff_qeq.py','wafer-qeq/src/waferqeq/lammps_export.py','waferqeq-lammps-export/src/REAXFF/fix_qeq_reaxff_export.cpp'):rd.read(WORK/path)
    rd.finish()
    return dict(schema='six-saved-QEq-observables-v1',cases=rows,case_denominator=6,frames=frames,frame_order=list(FRAMES),
        data=dict(manifest=str(DATA/'manifest.json'),arrays=str(DATA/'arrays.npz'),source=str(DATA/'source-evidence.npz')),
        input_files=rd.files,local_files={n:identity((HERE/n).read_bytes()) for n in FILES},
        outer_seconds=120,cooperative_seconds=110,automatic_retry=False,reference_factorizations=0,
        solver_trajectories=0,native_invocations=0,existing_acceptances_modified=False,new_acceptance_claims=False,
        full_ReaxFF_force=False,charge_response_derivative=False,MD_stability_claim=False,
        force_definition='negative partial derivative of exported QEq objective at fixed q and cell',
        scope='Saved-only posthoc observable sensitivity on four already-used CHO development frames')

def verify(expected):
    raw=(HERE/'plan.json').read_bytes();need(identity(raw)['sha256']==expected,'Explicit frozen plan');plan=closed(raw)
    need([(r['case_id'],r['frame'],r['kind']) for r in plan['cases']]==[(r['case_id'],r['frame'],r['kind']) for r in CASES],'Exactly six frozen endpoints')
    for n,w in plan['local_files'].items():need(identity((HERE/n).read_bytes())==w,'Frozen source '+n)
    rd=Reader()
    for path,w in plan['input_files'].items():rd.read(path,w)
    return plan

def freeze():
    need(not(HERE/'plan.json').exists() and not(HERE/'evaluation-v1').exists(),'Exclusive new saved-only evaluation')
    tests=closed((HERE/'tests-v1/result.json').read_bytes());need(tests['passed'] and tests['known_terminated'] and tests['returncode']==0 and tests['failure'] is None,'Passed bounded toy tests')
    plan=prospective();plan['tests']=identity((HERE/'tests-v1/result.json').read_bytes())
    with(HERE/'plan.json').open('x') as f:json.dump(plan,f,indent=2,allow_nan=False)
    print(json.dumps(dict(status='PASS_SIX_SAVED_ENDPOINTS_FROZEN',plan=identity((HERE/'plan.json').read_bytes()),new_evaluations=0)))

if __name__=='__main__':freeze()
