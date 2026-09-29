"""Bounded input/custody preparation only; no solver or factor construction."""
import json
import platform
import shutil
import sys
import time
from datetime import datetime,timezone
import numpy as np
from scipy import sparse
from common import HERE,ROOT,INPUTS,INIT,OLD,QUALIFIED,sha,save,need,load_module

def main():
    t=time.perf_counter()
    need(shutil.disk_usage(HERE).free>=8*1024**3,'Admission free space >=8GiB')
    audit_path=ROOT/'continuation_research_20260928/dense_full_runtime_v1/fsai-fp32-review-v1.json'
    old_audit=json.loads(audit_path.read_bytes())
    need(old_audit['status']=='PASS_INDEPENDENT_FP32_FSAI_SAVED_ACTION_ENDPOINT_AUDIT','Prior audit PASS')
    need(sha(OLD/'fsai_fp32_v1/evidence-v1/result.json')==old_audit['result_sha256'],'Prior audit result binding')
    need(sha(OLD/'fsai_fp32_v1/FREEZE.json')==old_audit['freeze_sha256'],'Prior freeze binding')
    old_freeze=json.loads((OLD/'fsai_fp32_v1/FREEZE.json').read_bytes())
    for rel,pin in old_freeze['files'].items():need(sha(ROOT/rel)==pin,'Prior frozen source/input unchanged '+rel)
    sys.path.insert(0,str(QUALIFIED))
    try:loader=load_module('preparation_loader',QUALIFIED/'driver.py')
    finally:sys.path.pop(0)
    loader.pins();sequence=loader.load_sequence(INPUTS/'solver-sequence.json',loader.SEQUENCE_SHA)
    paths=[HERE/p for p in ('PROTOCOL.md','candidate.py','common.py','supervise.py','tests.py','prepare.py','audit.py','summarize.py','integration_tests.py')]
    paths += [QUALIFIED/p for p in ('driver.py','core.py','kahan_model.py','blocked_model.py','predictor.py')]
    paths += [INIT,INPUTS/'solver-sequence.json',OLD/'fsai_fp32_v1/ops.py',OLD/'fsai_screen_v1/screen.py',OLD/'fsai_screen_v1/evidence-v1/factors.npz']
    frame_records=[]
    for frame in sequence['frames']:
        need(time.perf_counter()-t<110,'Preparation110s cap')
        step=frame['step'];path=INPUTS/f'frame-{step}'/'solver-only'
        H,z,meta=loader.load_bundle(path,frame['manifest_sha256'],step)
        reciprocal=np.divide(np.float32(1),H.diagonal(),dtype=np.float32)
        need(np.array_equal(reciprocal.view('u4'),z['B'].view('u4')),'Exact original reciprocal')
        need((H-H.T).nnz==0,'Exact represented symmetry')
        paths += [path/p for p in ('manifest.json','h32_csr.npz','solver-inputs.npz')]
        frame_records.append(dict(step=step,n=H.shape[0],nnz=H.nnz,manifest_sha256=frame['manifest_sha256'],used_before=True,independent_holdout=False))
    with np.load(INIT,allow_pickle=False) as z:
        p=z['permutation_new_to_old'];inv=z['permutation_old_to_new']
        need(np.array_equal(np.sort(p),np.arange(3000)) and np.array_equal(inv[p],np.arange(3000)),'Permutation identity')
    test=json.loads((HERE/'synthetic-results-v3.json').read_bytes())
    need(test['status']=='PASS_SYNTHETIC_ONLY','New tests pass')
    for name,pin in test['sources'].items():need(sha(HERE/name)==pin,'Tested source unchanged')
    integration=json.loads((HERE/'integration-results-v1.json').read_bytes())
    need(integration['status']=='PASS_SYNTHETIC_INTEGRATION','Independent synthetic integration PASS')
    for name,pin in integration['sources'].items():need(sha(HERE/name)==pin,'Integration-tested source unchanged')
    timeout=json.loads((HERE/'timeout-test-capture-v1/result.json').read_bytes())
    need(timeout['known_terminated'] and timeout['timed_out'],'Timeout fixture safely terminated')
    paths += [HERE/'synthetic-results-v3.json',HERE/'synthetic-capture-v3/result.json',HERE/'timeout-test-capture-v1/result.json']
    paths += [HERE/'integration-results-v1.json',HERE/'integration-capture-v1/result.json']
    files={str(p.relative_to(ROOT)).replace('\\','/'):sha(p) for p in paths}
    freeze=dict(schema='e1-six-arm-source-input-freeze-v1',files=files,sequence_sha256=loader.SEQUENCE_SHA,
        prepared_utc=datetime.now(timezone.utc).isoformat(),reference_vectors_in_candidate_freeze=False)
    save(HERE/'FREEZE.json',freeze)
    save(HERE/'PREPARATION.json',dict(status='READY_FOR_ROOT_LAUNCH_REVIEW',frames=frame_records,freeze_sha256=sha(HERE/'FREEZE.json'),
        prior_audit_path=str(audit_path.relative_to(ROOT)).replace('\\','/'),prior_audit_sha256=sha(audit_path),prior_audit_bound=True,
        reference_vectors_read=False,solver_run=False,factor_construction_run=False,wall_seconds=time.perf_counter()-t,
        platform=platform.platform(),disk_free_bytes=shutil.disk_usage(HERE).free,phase_end_utc='2026-09-29T22:24:07Z'))
    print(json.dumps(dict(status='READY_FOR_ROOT_LAUNCH_REVIEW',freeze_sha256=sha(HERE/'FREEZE.json'),frames=len(frame_records),wall_seconds=time.perf_counter()-t)),flush=True)

if __name__=='__main__':main()
