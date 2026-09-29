"""V2 sampled-static readback ABI; numerical and lifecycle readbacks remain full."""
import hashlib
import io
import json
from pathlib import Path
import numpy as np

W,H,OWNERS,CAP=40,25,1000,1327
FIXTURE_SHA='c42a4aabb141ab81247bdc568d766f5694e326624c22f73de4c6623a91dddd14'
INPUT_SHA='649ca5acf3302269af649b1058ff2e0069e1b0bc06b2e14980ab371479fac137'
INITIALIZER_SHA='a5dcd623cff8c0e24969ea3aac0018ee5eb82a41ce7d8e3ad39f377c5d72da8b'
COMMON={'input_bits':(6,'u4'),'output_bits':(6,'u4'),'run_config':(2,'u4'),
        'status':(40,'u4'),'lifecycle':(4,'u4'),'time_words':(30,'u2'),
        'root_time':(6,'u2'),'precheck_result':(4,'u4'),'ready_result':(4,'u4'),'done_result':(4,'u4')}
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
    folder=Path(folder);raw=read(folder/'manifest.json');need(identity(raw)['sha256']==FIXTURE_SHA,'Exact local fixture manifest')
    m=closed_json(raw);raw=read(folder/'inputs.npz');need(identity(raw)==m['artifacts']['inputs.npz'] and identity(raw)['sha256']==INPUT_SHA,'Exact input-only archive')
    inp=arrays(raw);need(set(inp)=={'input_bits','run_config'},'Closed runtime input set')
    need(inp['input_bits'].dtype==np.dtype('<u4') and inp['input_bits'].shape==(H,W,6),'Two owned-vector ABI')
    need(inp['run_config'].dtype==np.dtype('<u4') and inp['run_config'].shape==(H,W,2) and np.all(inp['run_config']==[1,0]),'One resident entry')
    regular(inp['input_bits'])
    raw=read(folder/'initialization.npz');need(identity(raw)==m['artifacts']['initialization.npz'] and identity(raw)['sha256']==INITIALIZER_SHA,'Exact initializer archive')
    init=arrays(raw)
    for key,pin in m['arrays'].items():
        need(key in init and init[key].dtype.str==pin['dtype'] and list(init[key].shape)==pin['shape'] and identity(init[key].tobytes())=={k:pin[k] for k in ('bytes','sha256')},'Initializer '+key)
    need(set(init)==set(m['arrays']),'Closed initializer set')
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
    static={**MATRIX,**(METADATA if arm=='sparse' else {})}
    rows=[]
    def add(stage,name,extent,kind):rows.append(dict(key=stage+'_'+name,symbol=name,extent=extent,kind=kind,x=0,y=0,width=W,height=H))
    for name in ('status','lifecycle'):add('initial',name,*COMMON[name])
    for name,spec in static.items():add('initial',name,*spec)
    for name in ('input_bits','run_config'):add('prepared',name,*COMMON[name])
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
    rows=plan(arm);need(set(capture)=={r['key'] for r in rows},'Closed readback set')
    for row in rows:
        a=capture[row['key']];need(a.dtype==np.dtype(row['kind']) and a.shape==(H,W,row['extent']),'Readback ABI '+row['key'])
    need(np.all(capture['initial_status']==0) and np.all(capture['initial_lifecycle']==0),'Cold initial state')
    want=static_arrays(init,arm)
    for stage in ('initial','final'):check_static(capture,want,stage)
    for stage in ('prepared','final'):
        for name in ('input_bits','run_config'):need(np.array_equal(capture[stage+'_'+name],inputs[name]),'Exact input persistence '+stage+name)
    regular(capture['final_output_bits']);need(not np.any(capture['final_output_bits']==0xdeadbeef),'Complete finite output')
    return dict(readback_protocol='v2_fixed_static_prefixes_full_dynamic',
        all1000_CSR_initial_and_final_exact=False,all1000_metadata_initial_and_final_exact=False,
        full_runtime_CSR_persistence_verified=False,full_runtime_metadata_persistence_verified=False,
        all1000_CSR_prefixes_initial_and_final_exact=True,
        all1000_metadata_fixed_samples_initial_and_final_exact=arm=='sparse',
        full_rowptr_and_owner_tags_initial_and_final_exact=True,
        unread_static_tail_bytes_observed=False,
        all6000_input_words_echoed=True,all6000_output_words_finite=True,
        terminal_status_requires_source_specific_audit=True,numerical_output_requires_local_oracle=True)
