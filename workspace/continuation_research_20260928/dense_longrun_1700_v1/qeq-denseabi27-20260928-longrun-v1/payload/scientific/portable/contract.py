"""ABI27 resident readback: fixed static prefixes and complete dynamic terminal state."""
import hashlib
import io
import json
from pathlib import Path
import numpy as np

W,H,OWNERS,CAP=40,25,1000,1327
FIXTURE_SHA='412e64fd6b71437bb7fbcd1205b88e5b648881b427cc0bf5e7ebb59c952f430d'
INPUT_SHA='d292c85633b69cad6bde9135f4ad0cd8f391fe95896adba9fc10b16fca11d38a'
INITIALIZER_SHA='a5dcd623cff8c0e24969ea3aac0018ee5eb82a41ce7d8e3ad39f377c5d72da8b'
COMMON={'pilot_input_bits': (6, 'u4'), 'pilot_status': (24, 'u4'), 'pilot_vectors': (12, 'u4'), 'pilot_snapshots': (12, 'u4'), 'pilot_scalars': (12, 'u4'), 'input_bits': (3, 'u4'), 'output_bits': (3, 'u4'), 'run_config': (2, 'u4'), 'status': (40, 'u4'), 'lifecycle': (4, 'u4'), 'precheck_result': (4, 'u4'), 'ready_result': (4, 'u4'), 'done_result': (4, 'u4'), 'pilot_time': (6, 'u2'), 'time_words': (30, 'u2'), 'root_time': (6, 'u2')}
MATRIX={'csr_values':(16,'u4'),'csr_columns':(16,'u2'),'csr_rowptr':(4,'u4'),'owner_tag':(1,'u4')}
METADATA={'descriptor_words':(16,'u2'),'descriptor_offsets':(16,'u2'),'local_masks':(16,'u4'),
          'farther_masks':(16,'u4'),'rank_prefix':(26,'u2'),'incoming_counts':(24,'u2'),'outgoing_counts':(26,'u2')}

def need(value,message):
    if not bool(value):raise ValueError(message)
def identity(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def read(path,limit=64*1024**2):
    path=Path(path);need(path.is_file() and not path.is_symlink(),'Regular file '+str(path))
    before=path.stat();need(before.st_size<=limit,'Bounded file');raw=path.read_bytes();after=path.stat()
    need((before.st_size,before.st_mtime_ns)==(after.st_size,after.st_mtime_ns),'Stable file');return raw
def closed_json(raw):
    def pairs(items):
        out={}
        for key,value in items:need(key not in out,'Duplicate JSON key');out[key]=value
        return out
    return json.loads(raw,object_pairs_hook=pairs)
def arrays(raw):
    with np.load(io.BytesIO(raw),allow_pickle=False) as z:return {k:z[k].copy() for k in z.files}
def regular(words):
    mag=words&np.uint32(0x7fffffff)
    need(np.all((words&np.uint32(0x7f800000))!=np.uint32(0x7f800000)) and
         np.all((mag==0)|(mag>=np.uint32(0x00800000))),'Finite normal-or-zero words')
def load_inputs(folder):
    folder=Path(folder); raw=read(folder/'manifest.json')
    need(identity(raw)['sha256']==FIXTURE_SHA,'Exact cold method manifest')
    m=closed_json(raw); raw=read(folder/'inputs.npz')
    need(identity(raw)['sha256']==INPUT_SHA and identity(raw)==m['artifact'],'Exact chi/B archive')
    inp=arrays(raw)
    need(set(inp)=={'pilot_input_bits'},'Only immutable chi/B; no saved solver state')
    a=inp['pilot_input_bits']; need(a.dtype==np.dtype('<u4') and a.shape==(25,40,6),'Cold owner input ABI')
    regular(a); need(np.all(a[:,:,3:].copy().view('f4')>0),'Positive Jacobi B')
    raw=read(folder/'initialization.npz')
    need(identity(raw)['sha256']==INITIALIZER_SHA,'Exact geometric matrix/metadata')
    init=arrays(raw)
    return inp,init,m
def static_arrays(init,arm):
    need(arm in ('dense','sparse'),'Fixed arm')
    out={'csr_values':init['csr_values'].view('<u4'),'csr_columns':init['csr_columns_global' if arm=='dense' else 'csr_columns_compact'],
         'csr_rowptr':init['csr_rowptr'],'owner_tag':np.arange(OWNERS,dtype='<u4').reshape(OWNERS,1)}
    if arm=='sparse':
        words=np.zeros((OWNERS,609),dtype='<u2');base=init['owner_descriptor_base']
        for owner in range(OWNERS):
            a,b=map(int,base[owner:owner+2]);program=init['descriptors'][a:b].ravel();words[owner,:len(program)]=program
        out.update(descriptor_words=words,descriptor_offsets=init['descriptor_offsets'],
            local_masks=init['local_masks'].reshape(OWNERS,100),farther_masks=init['farther_masks'].reshape(OWNERS,104),
            rank_prefix=init['local_rank_prefix'],incoming_counts=init['incoming_counts'],outgoing_counts=init['outgoing_counts'])
    read_extents={**MATRIX,**(METADATA if arm=='sparse' else {})}
    return {key:value.reshape(H,W,-1)[:,:,:read_extents[key][0]].copy() for key,value in out.items()}
def plan(arm):
    need(arm in ('dense','sparse'),'Fixed transport arm')
    static={**MATRIX,**(METADATA if arm=='sparse' else {})}; rows=[]
    def add(stage,name,extent,kind):
        rows.append(dict(key=stage+'_'+name,symbol=name,extent=extent,kind=kind,x=0,y=0,width=W,height=H))
    for name in ('status','lifecycle','pilot_status'):add('initial',name,*COMMON[name])
    for name,spec in static.items():add('initial',name,*spec)
    add('prepared','pilot_input_bits',*COMMON['pilot_input_bits'])
    for name,spec in COMMON.items():add('final',name,*spec)
    for name,spec in static.items():add('final',name,*spec)
    return rows
def decode(wire,row):
    need(wire.dtype==np.dtype('<u4') and wire.shape==(OWNERS*row['extent'],),'Raw widened memcpy wire')
    out=wire.reshape(H,W,row['extent'],order='F').copy()
    if row['kind']=='u2':out=(out&np.uint32(65535)).astype('<u2')
    return out
def check_static(capture,want,stage):
    for name,value in want.items():need(np.array_equal(capture[stage+'_'+name],value),'All-owner exact '+stage+' '+name)
def check_capture(capture,inputs,init,arm):
    rows=plan(arm); need(set(capture)=={r['key'] for r in rows},'Closed resident readback set')
    for row in rows:
        a=capture[row['key']]
        need(a.dtype==np.dtype(row['kind']) and a.shape==(H,W,row['extent']),'Resident readback ABI '+row['key'])
    for name in ('status','lifecycle','pilot_status'):
        need(np.all(capture['initial_'+name]==0),'Cold initial '+name)
    for stage in ('initial','final'):check_static(capture,static_arrays(init,arm),stage)
    for stage in ('prepared','final'):
        need(np.array_equal(capture[stage+'_pilot_input_bits'],inputs['pilot_input_bits']),'Immutable method input '+stage)
    # Preserve error/cap numerical outcomes for the independent host auditor.
    # Readback completion alone never asserts valid outputs or convergence.
    return dict(readback_protocol='abi27_fixed_static_prefixes_full_dynamic',
        full_runtime_CSR_persistence_verified=False,full_runtime_metadata_persistence_verified=False,
        unread_static_tail_bytes_observed=False,all6000_method_input_words_echoed=True,
        terminal_status_requires_source_specific_audit=True,full_solver_qualified=False)
