"""Terminal ordinary-protocol audit, preserving native aliases and raw word types."""
import hashlib
import importlib.util
import json
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
PILOT_ABI={'pilot_input_bits':(6,'u4'),'pilot_status':(24,'u4'),'pilot_vectors':(12,'u4'),
    'pilot_scalars':(12,'u4'),'pilot_snapshots':(9,'u4'),'pilot_time':(6,'u2')}

def need(ok,label):
    if not bool(ok):raise ValueError(label)

def module():
    meta=json.loads((HERE/'helpers.json').read_bytes());p=HERE/'protocol_validation.py';raw=p.read_bytes()
    need(dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())==meta['files'][p.name],'Pinned protocol helper')
    spec=importlib.util.spec_from_file_location('resident_native_protocol',p)
    m=importlib.util.module_from_spec(spec);exec(compile(raw,str(p),'exec'),m.__dict__);return m

def capture_abi():
    m=module()
    return dict(PILOT_ABI,**{n:(e,'u4') for n,(e,k) in m.SPEC.items()},local_nnz=(1,'u2'))

def check_protocol(capture):
    m=module();abi=capture_abi()
    need(set(capture)==set(abi),'Closed complete pilot/native capture inventory')
    for n,(extent,kind) in abi.items():
        a=capture[n];need(a.shape==(1000,extent) and a.dtype==np.dtype(kind),'Capture ABI '+n)
    s=capture['pilot_status'];need(np.all(s==s[-1]),'All pilot status words consensus')
    reason,epoch=int(s[-1,6]),int(s[-1,3])
    need((reason,epoch) in ((5,3),(1,2)),'Completed restart or genuine early acceptance only')
    v=capture['pilot_vectors'];snap=capture['pilot_snapshots']
    source=v[:,6:9] if reason==5 else v[:,:3]
    expected_output=v[:,9:12] if reason==5 else snap[:,6:9]
    need(np.array_equal(capture['row_input_bits'],source),'Last native input equals retained p/q')
    need(np.array_equal(capture['output_bits'],expected_output),'Last native output equals retained Hp/rawHq')
    native={n:capture[n].copy().view(kind).reshape(25,40,e) for n,(e,kind) in m.SPEC.items()}
    nnz=capture['local_nnz'].reshape(25,40,1)
    path=ROOT/'continuation_research_20260912/full3000_operator_v1/partition_candidate_v1/input-v1/arrays.npz'
    raw=path.read_bytes()
    need(hashlib.sha256(raw).hexdigest()=='9e4e6fe842575d665a076c1224c48be7384d39d6e978bddf968ad860f76b0da1','Pinned local initializer inputs')
    with np.load(path,allow_pickle=False) as z:expected_nnz=z['input_local_nnz'].copy()
    need(np.array_equal(nnz,expected_nnz),'Native local_nnz matches frozen compiled initialization')
    result=m.validate(native,source.reshape(3000).copy(),nnz,epoch)
    # Raw cycle interval is a scope check, not a performance measurement.
    result.pop('instrumented_cycles',None)
    result.update(status='PASS_TERMINAL_NATIVE_PROTOCOL_ONLY',native_execution_proven=False,
        numerical_audit_required=True,performance_claimed=False,all_three_epochs_individually_read_back=False)
    return result
