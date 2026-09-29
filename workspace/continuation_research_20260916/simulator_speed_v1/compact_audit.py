"""Exact development-regression check against a separately full-audited capture.

Does not reconstruct H traces, certify Hp, or claim full solver qualification.
Root-only measurements do not prove omitted nonroot instrumentation is zero.
"""
import hashlib
import importlib.util
import io
from pathlib import Path
import numpy as np

HERE=Path(__file__).resolve().parent
SPEC={'pilot_input_bits':(1500,4,'u4'),'pilot_status':(1500,16,'u4'),
      'pilot_vectors':(1500,8,'u4'),'pilot_sums':(1500,24,'u4'),
      'pilot_scalars':(1,46,'u4'),'pilot_time':(1,171,'u2')}

def need(ok,message):
    if not ok:raise ValueError(message)

def decode(raw):
    need(len(raw)<=4*1024**2,'Bounded compact archive')
    with np.load(io.BytesIO(raw),allow_pickle=False) as z:
        need(len(z.files)==len(SPEC) and set(z.files)==set(SPEC),'Exact compact inventory')
        arrays={key:z[key].copy() for key in SPEC}
    for key,(n,e,t) in SPEC.items():
        need(arrays[key].shape==(n,e) and arrays[key].dtype==np.dtype(t),'Exact compact ABI '+key)
    return arrays

def compare(compact,full):
    need(set(compact)==set(SPEC),'Compact schema only')
    same={}
    for key,(n,e,t) in SPEC.items():
        need(compact[key].shape==(n,e) and compact[key].dtype==np.dtype(t),'Compact ABI '+key)
        if key=='pilot_time':continue
        expected=full[key][-1:] if key=='pilot_scalars' else full[key]
        need(expected.shape==compact[key].shape and expected.dtype==compact[key].dtype,'Reference ABI '+key)
        same[key]=bool(np.array_equal(compact[key],expected))
    need(all(same.values()),'Compact regression differs from full-qualified reference: '+repr(same))
    helper=HERE.parent/'grid_pilot_v1/capture_audit.py'
    need(hashlib.sha256(helper.read_bytes()).hexdigest()=='d2f31623e9370d1907e701ec1c3e19b268767a6e2196904023ed4ad986c7fe85','Pinned phase definitions')
    spec=importlib.util.spec_from_file_location('compact_clock_fields',helper)
    p=importlib.util.module_from_spec(spec);spec.loader.exec_module(p)
    words=compact['pilot_time'][0].tolist()
    marks=[p.clock48(words[144+3*k:147+3*k]) for k in range(9)]
    need(0<marks[0] and all(a<b for a,b in zip(marks,marks[1:])),'Ordered positive compact root markers')
    prev=marks[0];sum_cycles=0
    for k in range(24):
        a,b=p.clock48(words[6*k:6*k+3]),p.clock48(words[6*k+3:6*k+6])
        lo,hi=p.math_phase(k)
        need(marks[lo]<=a<b<=marks[hi] and prev<=a,'Root SUM containment/nonoverlap')
        prev=b;sum_cycles+=b-a
    return dict(status='PASS_COMPACT_EXACT_REGRESSION_ONLY',arrays_bitwise_equal=same,
        all_owners_state_and_vectors_checked=True,root_markers=marks,
        root_instrumented_cycles=marks[-1]-marks[0],root_math_sum_cycles=sum_cycles,
        h_products_independently_checked=False,full_capture_qualified=False,
        omitted_nonroot_instrumentation_checked=False,full_solver_qualified=False,
        scope='Reduced development regression against a separately full-qualified run; not fresh full qualification')
