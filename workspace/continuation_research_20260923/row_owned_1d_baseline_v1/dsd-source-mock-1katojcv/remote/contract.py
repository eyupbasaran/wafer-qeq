"""Portable ABI2 input/echo contract. Output oracle is never imported here."""
import ast,hashlib,importlib.util,io,json,sys,zipfile
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent
SCALAR_SHA='34d2b22005fa0e17e971d5256cad749504b92c26dbf3c41d2a1e80e953d22004'
scalar_path=HERE/'scalar_contract.py'
if not scalar_path.exists():scalar_path=HERE.parents[1]/'candidate-v1/contract.py'
scalar_raw=scalar_path.read_bytes()
if hashlib.sha256(scalar_raw).hexdigest()!=SCALAR_SHA:raise ValueError('Pinned original scalar contract')
spec=importlib.util.spec_from_file_location('descriptor_scalar_contract',scalar_path)
base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)
need,ident,read,save,unpack,config,same,header,packet_protocol=(getattr(base,n) for n in ('need','ident','read','save','unpack','config','same','header','packet_protocol'))
POISON,CAP,INPUT_SHA=base.POISON,base.CAP,base.INPUT_SHA
SCALAR_FIXTURE_SHA=base.FIXTURE_SHA
STATUS='PASS_DESCRIPTOR_PACKING_TAX_SESSION_PROTOCOL_ONLY'
DESCRIPTORS=('descriptor_words','descriptor_offsets')
META=base.META+DESCRIPTORS;PRE=('run_config',)+META;BEGIN=base.BEGIN;STEP=base.STEP;END=META+('compact_bits','valid_bits')
SHAPES=dict(base.SHAPES);SHAPES.update(descriptor_words=(0,),descriptor_offsets=(54,))

def expected_pairs(item):
    """Independent scalar membership/rank scan; no descriptor encoder import."""
    local=item['upload']['local_masks'].reshape(25,4);far=item['upload']['farther_masks'].reshape(26,4)
    prefix=item['upload']['rank_prefix'];y=item['case']['owner']//40;groups=[[] for _ in range(53)]
    def bit(a,sy,j):return (int(a[sy,j//32])>>(j%32))&1
    rank=0
    for j in range(120):
        if bit(local,y,j):groups[0].append((j,int(prefix[y])+rank));rank+=1
    for group,index in ((1,y),(2,25)):
        out=0
        for j in range(120):
            if bit(far,index,j):groups[group].append((j,out));out+=1
    for sy in range(25):
        if sy==y:continue
        packed=rank=out=0
        for j in range(120):
            local_bit,far_bit=bit(local,sy,j),bit(far,sy,j)
            if local_bit or far_bit:
                if local_bit:groups[3+sy].append((packed,int(prefix[sy])+rank))
                if far_bit:groups[28+sy].append((packed,out));out+=1
                packed+=1
            if local_bit:rank+=1
    return groups

def validate_descriptors(item,words,offsets,capacity):
    need(type(capacity) is int and 0<capacity<=6120,'Bounded descriptor capacity')
    need(words.dtype==offsets.dtype==np.dtype('<u2') and words.shape==(capacity,3) and offsets.shape==(54,),'Exact descriptor u16 arrays')
    o=offsets.astype('i8');need(o[0]==0 and np.all(np.diff(o)>=0) and o[-1]<=capacity,'Complete monotone group offsets')
    need(not words[int(o[-1]):].any(),'Zero unused descriptor tail')
    for group,expected in enumerate(expected_pairs(item)):
        expanded=[]
        for source,destination,n in words[o[group]:o[group+1]].astype('i8'):
            need(0<n<=120 and source+n<=120 and destination+n<=1276,'Run source/destination bounds')
            expanded.extend((int(source+k),int(destination+k)) for k in range(n))
        need(expanded==expected,'Exact decoded descriptor pair map '+str(group))
    return True

def configure(capacity):
    need(type(capacity) is int and 0<capacity<=6120,'Exact capacity');SHAPES['descriptor_words']=(3*capacity,)
def load_fixture(folder,expected_sha):
    folder=Path(folder);raw=read(folder/'manifest.json');need(ident(raw)['sha256']==expected_sha,'Explicit ABI2 fixture SHA')
    meta=json.loads(raw);need(meta['schema']=='descriptor-packing-input-v1' and meta['abi']==2 and meta['status']=='PASS_FROZEN_INPUT_ONLY_DESCRIPTORS','New input-only ABI2 manifest')
    scalar_meta,items=base.load_fixture(folder/'scalar')
    need(meta['cases']==scalar_meta['cases'] and len(items)==14 and meta['scalar_fixture_sha256']==SCALAR_FIXTURE_SHA
        and meta['scalar_input_sha256']==INPUT_SHA and meta['host_only_oracle']==scalar_meta['host_only_oracle'],'Unchanged14cases and original input/oracle identities')
    capacity=meta['descriptor_capacity'];configure(capacity)
    archive=read(folder/'descriptors.npz');need(ident(archive)==meta['descriptor_archive'],'Exact input-only descriptor archive')
    with zipfile.ZipFile(io.BytesIO(archive)) as z:need(sum(x.file_size for x in z.infolist())<4*1024**2,'Bounded descriptor archive')
    with np.load(io.BytesIO(archive),allow_pickle=False) as z:arrays={n:z[n].copy() for n in z.files}
    need(set(arrays)=={i['case']['case_id']+'__'+n for i in items for n in DESCRIPTORS},'Closed descriptor keys')
    for item in items:
        key=item['case']['case_id'];words=arrays[key+'__descriptor_words'];offsets=arrays[key+'__descriptor_offsets']
        validate_descriptors(item,words,offsets,capacity)
        item['upload'].update(descriptor_words=words.reshape(-1),descriptor_offsets=offsets)
    need(max(1,max(int(i['upload']['descriptor_offsets'][-1]) for i in items))==capacity,'Uniform minimal capacity frozen across14cases')
    return meta,items

def wire_same(name,wire,expected):
    if name not in DESCRIPTORS:return same(wire,expected)
    return wire.dtype==np.dtype('<u4') and expected.dtype==np.dtype('<u2') and wire.shape==expected.shape and np.array_equal((wire&65535).astype('<u2'),expected)
def expected_status(item,step):
    value=base.expected_status(item,step);value[16]=2;return value
# Clone the unchanged scalar capture validation body into this module's ABI2 globals.
tree=ast.parse(scalar_raw.decode());node=next(x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name=='validate_capture')
exec(compile(ast.get_source_segment(scalar_raw.decode(),node),str(scalar_path)+'#ABI2-validation','exec'),globals())
