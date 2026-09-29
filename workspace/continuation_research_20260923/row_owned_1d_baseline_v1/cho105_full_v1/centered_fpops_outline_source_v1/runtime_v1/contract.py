"""Cold centered ABI8 input, complete-CSR and terminal-only readback contract."""
import hashlib,io,json,zipfile
from pathlib import Path
import numpy as np
W,H,N,CAP=7,5,105,196
CANDIDATE_SHA='75df98194c897b304d81012c5f8f39637b253b9cc601c9d1f1512ead5c3d471e'
AUDITOR_SHA='8e722af88e99d3076e1cd9864fd68f495b5eb5536d2683e9dea2e3e1c65a2df9'
PARAMS=dict(pcols=7,prows=5)
MATRIX_SHA='1b2b987fe9490cf89bcfc578a32d57b98937cae4eb5ee4f2a5e2e2d811e856fd'
INPUT_SHA='df42296c6d2953396bce2be9b24ef57116606f33f96c40abae58397f265acade'
TERMINAL={n:(e,'u4') for n,e in dict(aux_input_bits=6,aux_status=32,aux_vectors=54,aux_scalars=24,aux_phase_counts=48,
    operator_lifecycle=4,input_bits=6,output_bits=6,run_config=3,status=18,precheck_result=4,ready_result=4,done_result=4,
    sum_input_bits=2,sum_result_bits=4,sum_status=8,csr_values=196,csr_rowptr=4).items()}
TERMINAL.update(aux_time=(6,'u2'),time_words=(6,'u2'),csr_columns=(196,'u2'))
PREFIX=('csr_values','csr_columns','csr_rowptr')  # All CAP words, despite inherited name.
COLD=('aux_status','operator_lifecycle','status','run_config','aux_input_bits','sum_status','sum_input_bits')
FIXTURE=('aux_input_bits',)+PREFIX

def need(v,s):
    if not bool(v):raise ValueError(s)
def identity(b):return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def read(path,limit):
    p=Path(path);need(p.is_file() and not p.is_symlink() and p.stat().st_size<=limit,'Bounded regular file '+str(p));return p.read_bytes()
def closed_json(raw):
    def pairs(items):
        d={}
        for k,v in items:need(k not in d,'Duplicate JSON key');d[k]=v
        return d
    return json.loads(raw,object_pairs_hook=pairs)
def arrays(raw,names,limit=2*1024**2):
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        entries=z.infolist();need(len(entries)==len(names) and {v.filename for v in entries}=={n+'.npy' for n in names},'Closed NPZ keys')
        need(sum(v.file_size for v in entries)<=limit,'Uncompressed NPZ bound')
    with np.load(io.BytesIO(raw),allow_pickle=False) as z:return {n:z[n].copy() for n in names}
def regular(bits):
    mag=bits&np.uint32(0x7fffffff)
    need(np.all((mag==0)|((mag>=0x00800000)&(mag<0x7f800000))),'Finite normal/zero FP32')
def fixture_arrays(a):
    need(set(a)==set(FIXTURE),'Input-only fixture inventory')
    for n in FIXTURE:
        e,k=TERMINAL[n];need(a[n].shape==(H,W,e) and a[n].dtype==np.dtype(k),'Fixture shape/dtype '+n)
    regular(a['aux_input_bits']);regular(a['csr_values'])
    need(np.all(a['aux_input_bits'][:,:,3:].copy().view('f4')>0),'Positive Jacobi inverse')
    for owner in range(35):
        rp=a['csr_rowptr'].reshape(35,4)[owner];cols=a['csr_columns'].reshape(35,CAP)[owner]
        need(rp[0]==0 and np.all(rp[1:]>=rp[:-1]) and rp[-1]<=CAP,'Complete row-pointer bound')
        for j in range(3):
            row=cols[int(rp[j]):int(rp[j+1])];need(np.all(row<N) and np.all(row[1:]>row[:-1]),'Canonical full row columns')
    return a
def load_fixture(directory,manifest_sha):
    d=Path(directory);raw=read(d/'manifest.json',20000);need(identity(raw)['sha256']==manifest_sha,'Exact frozen fixture')
    meta=closed_json(raw);need(meta['schema']=='cho105-centered-fpops-outline-ABI8-input-only-v1' and meta['candidate_manifest_sha256']==CANDIDATE_SHA
        and meta['coordinate_order']=='identity-owner-major' and meta['expected_outputs_in_archive'] is False and meta['solver_trajectory_in_archive'] is False,'Input-only source binding')
    raw=read(d/'driver-inputs.npz',400000);need(identity(raw)==meta['archive'],'Fixture archive identity');a=fixture_arrays(arrays(raw,FIXTURE))
    for n in FIXTURE:need(identity(a[n].tobytes())['sha256']==meta['array_sha256'][n],'Exact fixture bits')
    return a,meta
def row(stage,name):
    e,k=TERMINAL[name];return dict(key=stage+'_'+name,symbol=name,extent=e,kind=k,x=0,y=0,width=W,height=H)
INITIAL=[row('initial',n) for n in COLD+PREFIX]
PREPARED=[row('prepared','aux_input_bits')]
FINAL=[row('final',n) for n in TERMINAL]
PLAN=INITIAL+PREPARED+FINAL
SPEC={r['key']:r for r in PLAN}
D2H_WIRE_BYTES=sum(r['extent']*W*H*4 for r in PLAN)
H2D_WIRE_BYTES=W*H*6*4
def decode(wire,r):
    need(wire.dtype==np.dtype('u4') and wire.shape==(r['extent']*W*H,),'Widened wire ABI')
    out=wire.reshape(H,W,r['extent'],order='F').copy()
    return (out&np.uint32(65535)).astype('u2') if r['kind']=='u2' else out
def check_prestart(capture,fixture,prepared=False):
    fixture_arrays(fixture)
    for n in COLD:need(np.all(capture['initial_'+n]==0),'Cold state '+n)
    for n in PREFIX:need(np.array_equal(capture['initial_'+n],fixture[n]),'Complete initial CSR '+n)
    if prepared:need(np.array_equal(capture['prepared_aux_input_bits'],fixture['aux_input_bits']),'Uploaded original chi/B echo')
def check_capture(capture,fixture):
    need(set(capture)==set(SPEC),'Closed 32-read capture')
    for n,r in SPEC.items():need(capture[n].shape==(H,W,r['extent']) and capture[n].dtype==np.dtype(r['kind']),'Capture ABI '+n)
    check_prestart(capture,fixture,True);need(np.array_equal(capture['final_aux_input_bits'],fixture['aux_input_bits']),'Final original chi/B')
    for n in PREFIX:need(np.array_equal(capture['final_'+n],fixture[n]),'Complete final CSR '+n)
    terminal={n:capture['final_'+n] for n in TERMINAL}
    # The independently reviewed auditor consumes 16-word prefixes; full CAP
    # equality above is an additional wrapper proof, not a change to that audit.
    for n in ('csr_values','csr_columns'):terminal[n]=terminal[n][:,:,:16].copy()
    return terminal,dict(status='PASS_COLD_INPUT_FULL_CSR_AND_RAW_TERMINAL_READBACK_ONLY',raw_wire_records=len(PLAN),
        matrix_h2d_operations=0,complete_gather_verified=False,complete_runtime_matrix_persistence_verified=True,
        matrix_persistence_scope='All CAP196 coefficient/column slots and4 row pointers on all35 PEs at initial/final readbacks; not continuous corruption detection',
        terminal_protocol_and_numerical_audit_required=True,native_execution_proven=False,performance_claimed=False,full_solver_qualified=False)
