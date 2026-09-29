"""Input-only and protocol contract. Expected packet values remain in local audit."""
import hashlib, io, json, zipfile
from pathlib import Path
import numpy as np

FIXTURE_SHA='254e0af3a7f6b9b2594fa76acf08972d5fef9d82cf734a786e06b0fede6b9040'
INPUT_SHA='e6133b4bf9fa2bd1951ca14287c56caced272f910846403a814ba57cbd0d5179'
POISON=np.uint32(0xdeadbeef); CAP=1276
SHAPES={'run_config':(8,), 'local_masks':(100,), 'farther_masks':(104,), 'rank_prefix':(26,),
        'incoming_counts':(25,), 'outgoing_counts':(26,), 'row_bits':(240,), 'rx_bits':(241,),
        'tx0':(241,), 'tx1':(241,), 'compact_bits':(2552,), 'valid_bits':(40,), 'status':(20,), 'time_words':(30,)}
META=('local_masks','farther_masks','rank_prefix','incoming_counts','outgoing_counts','row_bits')
PRE=('run_config',)+META
BEGIN=('run_config','tx0','tx1','status','time_words')
STEP=('run_config','rx_bits','tx0','tx1','status','time_words')
END=META+('compact_bits','valid_bits')
STATUS='PASS_PACKING_TAX_SESSION_PROTOCOL_ONLY'

def need(v,s):
    if not bool(v):raise ValueError(s)
def ident(b):return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def read(p,limit=16*1024**2):
    p=Path(p);need(p.is_file() and not p.is_symlink() and p.stat().st_size<=limit,'Bounded regular file')
    return p.read_bytes()
def save(p,v):
    with Path(p).open('x',encoding='utf8') as f:json.dump(v,f,indent=2,allow_nan=False)
def unpack(a):
    return np.unpackbits(np.ascontiguousarray(a).view('u1'),bitorder='little').reshape(-1,128)[:,:120].astype(bool)
def load_fixture(folder):
    folder=Path(folder);raw=read(folder/'manifest.json');need(ident(raw)['sha256']==FIXTURE_SHA,'Exact frozen fixture')
    m=json.loads(raw);archive=read(folder/'inputs.npz');need(ident(archive)==m['input_archive'] and ident(archive)['sha256']==INPUT_SHA,'Exact input-only archive')
    need(m['status']=='PASS_FIXED_PACKING_TAX_INPUTS_AND_LOCAL_ORACLE_ONLY' and len(m['cases'])==14,'Fixed14 cases')
    with zipfile.ZipFile(io.BytesIO(archive)) as z:need(sum(a.file_size for a in z.infolist())<2*1024**2,'Bounded unpacked inputs')
    with np.load(io.BytesIO(archive),allow_pickle=False) as z:arrays={k:z[k].copy() for k in z.files}
    suffix=('local_masks','farther_masks','local_rank_prefix','own_row_bits','own_row_precanonical_echo','incoming_bits','source_order','config')
    need(set(arrays)=={c['case_id']+'__'+n for c in m['cases'] for n in suffix},'Closed input archive')
    result=[]
    for index,c in enumerate(m['cases'],1):
        a={n:arrays[c['case_id']+'__'+n] for n in suffix}
        need(np.array_equal(a['config'],[c['owner'],c['rhs'],index]) and c['epoch']==index,'Frozen case sequence')
        l,f=unpack(a['local_masks']),unpack(a['farther_masks']);y=c['owner']//40
        need(l.shape==(25,120) and f.shape==(26,120),'Full-width source')
        incoming=(l|f[:25]).sum(axis=1).astype('<u4');incoming[y]=0
        values={'local_masks':a['local_masks'].reshape(-1).copy(),'farther_masks':a['farther_masks'].reshape(-1).copy(),
                'rank_prefix':a['local_rank_prefix'].astype('<u4'),'incoming_counts':incoming,
                'outgoing_counts':f.sum(axis=1).astype('<u4'),'row_bits':a['own_row_bits'].reshape(-1).copy()}
        for name,v in values.items():need(v.shape==SHAPES[name] and v.dtype==np.dtype('<u4'),'Exact input ABI '+name)
        need(a['incoming_bits'].shape==(25,241) and a['incoming_bits'].dtype==np.dtype('<u4'),'Streamed packet ABI')
        need(int(values['rank_prefix'][-1])<=CAP,'Fixed compact capacity')
        result.append(dict(case=c,inputs=a,upload=values))
    return m,result
def config(case,step=0,sy=65535):return np.asarray([case['epoch'],case['owner'],case['rhs'],case['epoch'],step,sy,0,0],dtype='<u4')
def same(a,b):return a.dtype==b.dtype and a.shape==b.shape and a.tobytes()==b.tobytes()
def header(case,sy,n):return (2<<30)|(case['epoch']<<14)|((case['rhs']-1)<<13)|(sy<<8)|n
def packet_protocol(a,case,sy,count):
    need(a.dtype==np.dtype('<u4') and a.shape==(241,),'Full packet ABI')
    used=0 if count==0 else 1+count*case['rhs']
    need(np.all(a[used:]==POISON),'Complete packet poison tail')
    if count:need(int(a[0])==header(case,sy,count),'Exact packet header')
def expected_status(item,step):
    c=item['case'];u=item['upload'];a=item['inputs'];y=c['owner']//40
    order=list(map(int,a['source_order'][:step]));p=u['rank_prefix'];fc=u['outgoing_counts'];ic=u['incoming_counts']
    stored=int(p[y+1]-p[y])+sum(int(p[s+1]-p[s]) for s in order)
    forwarded=int(fc[y]+fc[25])+sum(int(fc[s]) for s in order)
    return np.asarray([c['epoch'],step,c['owner'],c['rhs'],c['epoch'],0,(c['epoch']-1)*25+step+1,
        stored,sum(int(ic[s]) for s in order),forwarded,65535 if step==0 else order[-1],1,step,1,int(p[-1]),int(step==24),1,0,0,0],dtype='<u4')
def validate_capture(item,step,raw):
    c=item['case'];u=item['upload'];a=item['inputs'];y=c['owner']//40
    names=BEGIN if step==0 else STEP;need(set(raw)==set(names),'Complete entry capture')
    for n in names:need(raw[n].shape==SHAPES[n] and raw[n].dtype==np.dtype('<u4'),'Exact raw wire '+n)
    sy=65535 if step==0 else int(a['source_order'][step-1])
    need(same(raw['run_config'],config(c,step,sy)),'Exact configuration echo')
    need(same(raw['status'],expected_status(item,step)),'Exact entry lifecycle/counts/error')
    if step==0:
        packet_protocol(raw['tx0'],c,y,int(u['outgoing_counts'][y]));packet_protocol(raw['tx1'],c,y,int(u['outgoing_counts'][25]))
    else:
        need(same(raw['rx_bits'],a['incoming_bits'][sy]),'Exact streamed input echo')
        packet_protocol(raw['tx0'],c,sy,int(u['outgoing_counts'][sy]));need(np.all(raw['tx1']==POISON),'Unused second TX poison')
    return True
