"""ABI6 cold-solve readback contract; no q55, SDK or numerical oracle."""
import hashlib
import io
import json
from pathlib import Path
import zipfile
import numpy as np

W,H,N=7,5,105
CANDIDATE_SHA='980f31d7c4a20cee740cd465c346303b972e4757de79a08359976f21c8aed901'
AUDITOR_SHA='94699f9d851169749c3ebc9451628436952b395f7d11caf6a0d5d7094998e22f'
PARAMS=dict(nrows=105,ncols=105,pcols=7,prows=5,max_row_group_nnz=196)
TERMINAL={n:(e,'u4') for n,e in dict(pilot_input_bits=6,pilot_status=24,pilot_vectors=12,
    pilot_scalars=12,pilot_snapshots=9,operator_lifecycle=4,input_bits=3,output_bits=3,
    run_config=2,status=16,precheck_result=3,ready_result=3,done_result=3,csr_values=196,csr_rowptr=4).items()}
TERMINAL.update(pilot_time=(6,'u2'),time_words=(6,'u2'),csr_columns=(196,'u2'))
PREFIX=('csr_values','csr_columns','csr_rowptr')
COLD=('pilot_status','operator_lifecycle','status','run_config','pilot_input_bits')
FIXTURE=('pilot_input_bits',)+PREFIX


def need(ok,label):
    if not bool(ok):raise ValueError(label)


def identity(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())


def read(path,limit):
    path=Path(path)
    need(path.is_file() and not path.is_symlink() and path.stat().st_size<=limit,'Bounded regular file '+str(path))
    return path.read_bytes()


def closed_json(raw):
    def pairs(items):
        out={}
        for k,v in items:need(k not in out,'Duplicate JSON key');out[k]=v
        return out
    return json.loads(raw,object_pairs_hook=pairs)


def arrays(raw,names,limit=2*1024**2):
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        entries=z.infolist()
        need(len(entries)==len(names) and {v.filename for v in entries}=={n+'.npy' for n in names},'Closed NPZ keys')
        need(sum(v.file_size for v in entries)<=limit,'Uncompressed NPZ bound')
    with np.load(io.BytesIO(raw),allow_pickle=False) as z:return {n:z[n].copy() for n in names}


def regular(bits):
    mag=bits&np.uint32(0x7fffffff)
    need(np.all((bits&np.uint32(0x7f800000))!=np.uint32(0x7f800000))
        and np.all((mag==0)|(mag>=np.uint32(0x00800000))),'Finite normal/zero FP32 words')


def fixture_arrays(a):
    need(set(a)==set(FIXTURE),'Input-only fixture arrays')
    for n in FIXTURE:
        e,k=TERMINAL[n];need(a[n].shape==(H,W,e) and a[n].dtype==np.dtype(k),'Fixture ABI '+n)
    regular(a['pilot_input_bits']);need(np.all(a['pilot_input_bits'][:,:,3:].copy().view('f4')>0),'Positive Jacobi B')
    return a


def load_fixture(directory,manifest_sha):
    directory=Path(directory);raw=read(directory/'manifest.json',20000)
    need(identity(raw)['sha256']==manifest_sha,'Explicit frozen cold-input manifest')
    meta=closed_json(raw)
    need(meta['schema']=='cho105-cold-ABI6-uninstrumented-full-CSR-input-only-v1' and meta['candidate_manifest_sha256']==CANDIDATE_SHA
        and meta['coordinate_order']=='identity-owner-major' and meta['expected_outputs_in_archive'] is False
        and meta['solver_trajectory_in_archive'] is False,'Cold inputs without native expected outputs')
    raw=read(directory/'driver-inputs.npz',400000)
    need(identity(raw)==meta['archive'],'Input archive identity')
    a=fixture_arrays(arrays(raw,FIXTURE,250000))
    for n in FIXTURE:need(identity(a[n].tobytes())['sha256']==meta['array_sha256'][n],'Fixture array bits '+n)
    return a,meta


def row(stage,name):
    e,k=TERMINAL[name]
    return dict(key=stage+'_'+name,symbol=name,extent=e,kind=k,x=0,y=0,width=W,height=H)


INITIAL=[row('initial',n) for n in COLD+PREFIX]
PREPARED=[row('prepared','pilot_input_bits')]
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
    for n in COLD:need(np.all(capture['initial_'+n]==0),'Cold control state '+n)
    for n in PREFIX:need(np.array_equal(capture['initial_'+n],fixture[n]),'Initial full CSR '+n)
    if prepared:need(np.array_equal(capture['prepared_pilot_input_bits'],fixture['pilot_input_bits']),'Prepared immutable chi/B echo')


def check_capture(capture,fixture):
    need(set(capture)==set(SPEC),'Closed 27-read capture')
    for n,r in SPEC.items():need(capture[n].shape==(H,W,r['extent']) and capture[n].dtype==np.dtype(r['kind']),'Capture ABI '+n)
    check_prestart(capture,fixture,prepared=True)
    need(np.array_equal(capture['final_pilot_input_bits'],fixture['pilot_input_bits']),'Final immutable chi/B echo')
    for n in PREFIX:need(np.array_equal(capture['final_'+n],fixture[n]),'Final full CSR '+n)
    terminal={n:capture['final_'+n] for n in TERMINAL}
    return terminal,dict(status='PASS_COLD_INPUT_AND_RAW_TERMINAL_READBACK_ONLY',raw_wire_records=len(PLAN),
        matrix_h2d_operations=0,complete_gather_verified=False,complete_runtime_matrix_persistence_verified=True,
        terminal_protocol_and_numerical_audit_required=True,native_execution_proven=False,
        performance_claimed=False,full_solver_qualified=False)
