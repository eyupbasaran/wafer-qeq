"""Post-test, pre-science admission; no factor construction, solver or qref reads."""
from datetime import datetime,timezone
import json
import platform
import shutil
import time
import numpy as np
from common import HERE,ROOT,INPUTS,INIT,OLD,QUALIFIED,N,STEPS,LATEST_LAUNCH,SCIENCE_END,PHASE_END,need,sha,save
import input_io as io

def main():
    began=time.monotonic()
    need(datetime.now(timezone.utc)<datetime.fromisoformat(LATEST_LAUNCH),'70-minute full phase reserve')
    need(shutil.disk_usage(HERE).free>=8*1024**3,'8GiB admission free space')
    prep=json.loads((HERE/'INPUT_PREPARATION.json').read_bytes());need(prep['status']=='PASS','Inputs qualified')
    for rel,pin in prep['source_identities'].items():need(sha(ROOT/rel)==pin,'Original source preserved')
    need(prep['script_sha256']==sha(HERE/'prepare_inputs.py') and prep['loader_sha256']==sha(HERE/'input_io.py'),'Input preparation source binding')
    paths=[p for p in HERE.iterdir() if p.suffix=='.py']+[HERE/'PROTOCOL.md',HERE/'INPUT_PREPARATION.json',INIT,INPUTS/'solver-sequence.json']
    plan=ROOT/'fsai_cho_feasibility_plan_20260929_v1/PLAN.md'
    need(sha(plan)=='25dda35c39bcda65c65fb33995b2a712669a3679cdf33145f424d401061c1a9c','Approved plan exact')
    paths.append(plan)
    sequence=io.load_sequence(INPUTS/'solver-sequence.json',prep['sequence_sha256']);frames=[]
    with np.load(INIT,allow_pickle=False) as z:
        need(set(z.files)=={'permutation_new_to_old','permutation_old_to_new'},'Only permutation initialization')
        need(all(np.array_equal(z[k],np.arange(N)) for k in z.files),'Original CHO identity permutation')
    for frame in sequence['frames']:
        need(time.monotonic()-began<90,'Admission90s cap')
        path=INPUTS/f"frame-{frame['step']}"/'solver-only';H,z,meta=io.load_bundle(path,frame['manifest_sha256'],frame['step'])
        paths.extend(path.iterdir());frames.append(dict(step=frame['step'],n=N,nnz=H.nnz,manifest_sha256=frame['manifest_sha256']))
        if frame['step']==0:first_H,first_z=H,z
    fixture=ROOT/'continuation_research_20260928/cho105_resident_v1/candidate-v1'
    manifest=json.loads((fixture/'manifest.json').read_bytes())
    need(sha(fixture/'manifest.json')=='d095a8dd1df476c61d4da4fa2caca6befa1e618f02f287020b8d4bd803bb455e','Preserved CHO solver fixture manifest')
    need(sha(fixture/'host-matrix.npz')==manifest['artifacts']['host-matrix.npz']['sha256'],'Preserved solver-only fixture bytes')
    with np.load(fixture/'host-matrix.npz',allow_pickle=False) as old:
        need(set(old.files)=={'H64','H32','chi64','chi32','B','atom_ids','cell','pbc'},'No charge reference in compatibility fixture')
        for key,expected in [('H32',first_H.toarray()),('chi32',first_z['chi']),('B',first_z['B'])]:
            need(old[key].dtype==expected.dtype and old[key].tobytes()==expected.tobytes(),'Compatible Sept28 '+key)
        need(np.array_equal(old['atom_ids'],np.arange(1,106)),'Original atom tags')
    paths.extend([fixture/'manifest.json',fixture/'host-matrix.npz'])
    for filename,status in [('synthetic-results-v1.json','PASS_SYNTHETIC_ONLY'),('input-tests-v1.json','PASS_SYNTHETIC_INPUT_TESTS'),('builder-tests-v1.json','PASS_SYNTHETIC_BUILDER_TESTS'),('integration-results-v2.json','PASS_SYNTHETIC_INTEGRATION')]:
        p=HERE/filename;test=json.loads(p.read_bytes());need(test['status']==status,'Synthetic qualification '+filename)
        for name,pin in test['sources'].items():need(sha(HERE/name)==pin,'Tested source unchanged '+name)
        paths.append(p)
    for name in ('input-preparation-capture-v1','synthetic-capture-v1','input-tests-capture-v1','builder-tests-capture-v1','integration-capture-v2','audit-tests-capture-v2'):
        folder=HERE/name;r=json.loads((folder/'result.json').read_bytes());need(r['known_terminated'] and r['returncode']==0 and not r['timed_out'] and r['failure'] is None,'Qualified bounded receipt '+name)
        intent=json.loads((folder/'intent.json').read_bytes());need(sha(intent['command'][2])==intent['script_sha256'],'Capture source unchanged')
        for stream in ('stdout','stderr'):need(sha(folder/(stream+'.txt'))==r[stream+'_sha256'],'Capture log custody')
        paths.extend(folder.iterdir())
    audit_test=json.loads((HERE/'audit-tests-capture-v2/stdout.txt').read_bytes());need(audit_test['status']=='PASS_E2_INDEPENDENT_AUDITOR_SYNTHETIC_TESTS','Independent auditor tests PASS')
    timeout=HERE/'timeout-test-capture-v2';r=json.loads((timeout/'result.json').read_bytes());need(r['known_terminated'] and r['timed_out'],'Exact current supervisor timeout qualification');paths.extend(timeout.iterdir())
    paths.extend(QUALIFIED/n for n in ('core.py','kahan_model.py','blocked_model.py'))
    paths.extend([OLD/'fsai_fp32_v1/ops.py',OLD/'fsai_screen_v1/screen.py',HERE/'AUDITOR_REVIEW.md'])
    # Pin reviewed old arithmetic against its preserved E1 source freeze.
    e1=ROOT/'fsai_reuse_decision_20260929_v1/FREEZE.json';oldfreeze=json.loads(e1.read_bytes())
    for p in paths:
        rel=p.relative_to(ROOT).as_posix()
        if p.is_relative_to(QUALIFIED) or p.is_relative_to(OLD):need(oldfreeze['files'][rel]==sha(p),'Unchanged E1 arithmetic/builder')
    paths.append(e1)
    files={p.relative_to(ROOT).as_posix():sha(p) for p in paths}
    need(not any(p.endswith('reference.npz') for p in files),'No numerical truth in candidate freeze')
    freeze=dict(schema='e2-six-arm-source-input-freeze-v1',files=files,sequence_sha256=prep['sequence_sha256'],prepared_utc=datetime.now(timezone.utc).isoformat(),latest_launch_utc=LATEST_LAUNCH,science_end_utc=SCIENCE_END,phase_end_utc=PHASE_END,reference_vectors_in_candidate_freeze=False)
    save(HERE/'FREEZE.json',freeze)
    save(HERE/'PREPARATION.json',dict(status='READY_FOR_ROOT_LAUNCH_REVIEW',frames=frames,freeze_sha256=sha(HERE/'FREEZE.json'),compatible_Sept28_fixture_bit_identical=True,reference_vectors_read=False,factor_constructed=False,solver_run=False,wall_seconds=time.monotonic()-began,platform=platform.platform(),disk_free_bytes=shutil.disk_usage(HERE).free))
    print(json.dumps(dict(status='READY_FOR_ROOT_LAUNCH_REVIEW',freeze_sha256=sha(HERE/'FREEZE.json'),frames=len(frames))))

if __name__=='__main__':main()
