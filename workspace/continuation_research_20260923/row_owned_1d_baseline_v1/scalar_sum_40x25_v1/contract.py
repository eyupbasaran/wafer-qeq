"""Input generation and complete saved-array audit for the 1000-PE SUM microtest."""
import hashlib
import importlib.util
from pathlib import Path
import numpy as np

W,H=40,25
POISON=np.uint32(0xdeadbeef)
SEQUENCE=tuple(dict(case=i,width=i//4+1,warmup=i%4==0,repeat=i%4) for i in range(12))
ORACLE_SHA='79fbc41a05d262822b69cc5fb6309cd86fd8954b265474c2b2504f6993b38bde'
FULL=dict(input_bits=3,input_echo_bits=3,output_bits=36,case_status=48,status=16,
          precheck_result=3,ready_results=36,done_results=36)
TIMES=('body_time','wrapper_time')


def need(ok,label):
    if not bool(ok):raise ValueError(label)


def identity(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())


def fixture():
    owner=np.arange(1000,dtype=np.int32).reshape(H,W)
    a=np.empty((H,W,3),dtype='f4')
    a[:,:,0]=((owner%17)+1)*np.float32(2**-10)
    a[:,:,1]=((owner%11)-5)*np.float32(2**-9)
    # Cancellation and absorption exercise source association rather than exact integer sums only.
    table=np.asarray([2**20,2**-8,-2**20,2**-7,3.,-2.,2**-9],dtype='f4')
    a[:,:,2]=table[owner%7]
    return a.view('u4').copy()


def oracle(path):
    raw=Path(path).read_bytes();need(identity(raw)['sha256']==ORACLE_SHA,'Pinned binary32 reduction replay')
    spec=importlib.util.spec_from_file_location('scalar_sum_oracle',path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module


def expected_words(inputs,replay):
    need(inputs.shape==(H,W,3) and inputs.dtype==np.dtype('u4') and np.array_equal(inputs,fixture()),'Exact fixed input words')
    return np.asarray([replay.native_reduce_words(inputs[:,:,j].reshape(-1).tolist()) for j in range(3)],dtype='u4')


def ticks(words):
    need(words.dtype==np.dtype('u2') and words.shape==(72,),'Root timestamp ABI')
    a=words.astype(np.uint64).reshape(12,2,3)
    return a[:,:,0]+(a[:,:,1]<<np.uint64(16))+(a[:,:,2]<<np.uint64(32))


def check(arrays,replay):
    need(set(arrays)==set(FULL)|set(TIMES),'Closed terminal symbols')
    for name,extent in FULL.items():
        need(arrays[name].dtype==np.dtype('u4') and arrays[name].shape==(H,W,extent),'Full1000PE ABI '+name)
    inputs=fixture();need(np.array_equal(arrays['input_bits'],inputs) and np.array_equal(arrays['input_echo_bits'],inputs),'Input persistence/echo')
    expected=expected_words(inputs,replay)
    target=np.full((H,W,36),POISON,dtype='u4')
    cs=np.zeros((H,W,48),dtype='u4')
    for row in SEQUENCE:
        i,width=row['case'],row['width'];target[:,:,3*i:3*i+width]=expected[:width]
        cs[:,:,4*i:4*i+4]=[width,1,1,width]
    need(np.array_equal(arrays['output_bits'],target),'All cases, all1000PEs, active words and inactive poison')
    need(np.array_equal(arrays['case_status'],cs),'Exactly one call/callback per fixed width')
    status=np.zeros((H,W,16),dtype='u4');status[:,:,:]=[1,1,4,0,37,37,12,12,12,12,12,0,0,0,0,1]
    status[H-1,W-1,11:15]=12
    need(np.array_equal(arrays['status'],status),'All protocol states/counts/errors and root timers')
    pre=np.broadcast_to(np.asarray([1.,1.,0.],dtype='f4').view('u4'),(H,W,3))
    need(np.array_equal(arrays['precheck_result'],pre),'Precheck MAX result')
    for name in ('ready_results','done_results'):
        for row in SEQUENCE:
            i=row['case'];expected_protocol=np.asarray([1000.,1000.*(i+1),0.],dtype='f4').view('u4')
            need(np.all(arrays[name][:,:,3*i:3*i+3]==expected_protocol),'All1000PE barrier result '+name)
    body=ticks(arrays['body_time'].reshape(72));wrapper=ticks(arrays['wrapper_time'].reshape(72))
    need(np.all(body[:,1]>body[:,0]) and np.all(wrapper[:,0]<=body[:,0]) and np.all(body[:,1]<=wrapper[:,1]),'Timestamp nesting/no rollover')
    need(np.all(wrapper[1:,0]>wrapper[:-1,1]),'Sequential wrapper intervals')
    samples=[dict(**row,body_cycles=int(body[i,1]-body[i,0]),wrapper_cycles=int(wrapper[i,1]-wrapper[i,0])) for i,row in enumerate(SEQUENCE)]
    return dict(status='PASS_SUM_ARRAYS_AND_SOURCE_ORDER_ONLY',all_1000_pes_verified=True,
        expected_reduction_words=[int(v) for v in expected],samples=samples,
        measured_summary=[dict(width=w,timed_body_cycles=[s['body_cycles'] for s in samples if s['width']==w and not s['warmup']],
                               warmup_body_cycles=[s['body_cycles'] for s in samples if s['width']==w and s['warmup']][0]) for w in (1,2,3)],
        logical_sum_lanes=24,body_collectives=12,total_collectives=37,
        body_interval_scope='root invocation to root local completion callback; not all-PE callback barrier',
        wrapper_subtraction_performed=False,statistical_uncertainty_estimated=False,
        native_execution_proven=False,external_custody_required=True,QEq_speedup_claimed=False)
