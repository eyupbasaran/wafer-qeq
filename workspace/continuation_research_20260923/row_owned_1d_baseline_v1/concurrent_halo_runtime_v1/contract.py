"""Oracle-free, complete 12-owner transport capture contract."""
import hashlib,io,json,re
from pathlib import Path
import numpy as np
WIDTH,HEIGHT,OWNERS=4,3,12
SEQUENCE=((1,1),(2,2),(3,1))
CANDIDATE_SHA='76f50f2891c211ad6e4d8403966518ffb7b535310d048cfb0a9ef2da457fffd0'
KERNEL_SHA='4e60105979b2503508689559da2ddf85b624584c6ce862a9ae9036364fc0295c'
METADATA_SHA='4e70ab3158b20ae9179c5848181443b884b260e9b7aeb8acd55cd0c71b781bbd'
INITIALIZER_SHA='fdd1f48cb5359bbca9bee3436723f50e2d7a5f41ef4b33b1a1bbbd96defe87f3'
COMPILE_JOB='qeq-concurrent-halo12-compile-v2-20260923'
COMPILE_NAMESPACE='/home/ubuntu/qeq-concurrent-halo12-20260923-compile-v2'
COMPILE_STATUS='PASS_COMPILED_SMALL_CONCURRENT_HALO_TRANSPORT'
EXPORTS={'input_bits':('u4',6),'run_config':('u4',2),'compact_bits':('u4',30),'row_bits':('u4',24),
    'valid_bits':('u4',1),'row_valid':('u4',1),'status':('u4',40),'tx_headers':('u4',4),'rx_headers':('u4',2),
    'local_masks':('u4',3),'farther_masks':('u4',4),'rank_prefix':('u2',4),'incoming_counts':('u2',2),
    'outgoing_counts':('u2',4),'owner_tag':('u4',1),'precheck_result':('f4',4),'ready_result':('f4',4),'done_result':('f4',4)}
METADATA=('local_masks','farther_masks','rank_prefix','incoming_counts','outgoing_counts','owner_tag')
def need(ok,label):
    if not bool(ok):raise ValueError(label)
def identity(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def read(path,limit=4*1024**2):
    p=Path(path);need(p.is_file() and not p.is_symlink() and p.stat().st_size<=limit,'Bounded regular file '+str(p));return p.read_bytes()
def closed_json(raw):
    def unique(items):
        d={}
        for k,v in items:need(k not in d,'No duplicate JSON keys');d[k]=v
        return d
    return json.loads(raw,object_pairs_hook=unique)
def row(key,symbol):
    kind,extent=EXPORTS[symbol];return dict(key=key,symbol=symbol,kind=kind,extent=extent,x=0,y=0,width=4,height=3)
INITIAL=[row('initial_'+n,n) for n in METADATA]
ECHO=[[row('e%d_echo_%s'%(e,n),n) for n in ('input_bits','run_config')] for e,_ in SEQUENCE]
CALLS=[[row('e%d_%s'%(e,n),n) for n in EXPORTS] for e,_ in SEQUENCE]
FINAL=[row('final_'+n,n) for n in METADATA]
PLAN=INITIAL+sum((ECHO[i]+CALLS[i] for i in range(3)),[])+FINAL
SPEC={r['key']:r for r in PLAN}
D2H_WIRE_BYTES=sum(12*r['extent']*4 for r in PLAN)
H2D_WIRE_BYTES=3*12*(6+2)*4
def decode(wire,r):
    need(wire.dtype==np.dtype('u4') and wire.shape==(12*r['extent'],),'Exact raw SDK wire')
    a=(wire & 65535).astype('<u2') if r['kind']=='u2' else wire.copy()
    if r['kind']=='f4':a=a.view('<f4')
    return a.reshape(3,4,r['extent'],order='F')
def equal(a,b,label):need(a.dtype==b.dtype and a.shape==b.shape and a.tobytes()==b.tobytes(),label)
def input_arrays(a):
    need(set(a)==set(METADATA)|{'input_bits','run_config'},'Closed input-only archive')
    for n in METADATA:
        kind,size=EXPORTS[n];need(a[n].dtype==np.dtype(kind) and a[n].shape==(3,4,size),'Input metadata '+n)
    for n,k in [('input_bits',6),('run_config',2)]:need(a[n].dtype==np.dtype('u4') and a[n].shape==(3,3,4,k),'Fixed3 input cases '+n)
    for i,(e,rhs) in enumerate(SEQUENCE):
        equal(a['run_config'][i],np.broadcast_to(np.array([e,rhs],dtype='u4'),(3,4,2)).copy(),'Fixed epoch/width sequence')
        inactive=a['input_bits'][i].reshape(3,4,3,2)[...,1]
        if rhs==1:need(np.all(inactive==0xdeadbeef),'Poison inactive input lanes')
    equal(a['owner_tag'],np.arange(12,dtype='u4').reshape(3,4,1),'All owner tags')
def load_inputs(folder,sha):
    need(re.fullmatch('[0-9a-f]{64}',sha) is not None,'Explicit input manifest hash')
    p=Path(folder);raw=read(p/'manifest.json');need(identity(raw)['sha256']==sha,'Pinned input manifest');m=closed_json(raw)
    need(m['schema']=='small-halo-input-only-v1' and m['candidate_manifest_sha256']==CANDIDATE_SHA and m['numerical_outputs_in_archive'] is False,'Input-only candidate contract')
    raw=read(p/'inputs.npz');need(identity(raw)==m['archive'],'Pinned input archive')
    with np.load(io.BytesIO(raw),allow_pickle=False) as z:a={n:z[n].copy() for n in z.files}
    input_arrays(a);need(set(m['arrays'])==set(a),'Closed input identities')
    for n,v in a.items():need(m['arrays'][n]==dict(dtype=v.dtype.str,shape=list(v.shape),**identity(v.tobytes())),'Input array identity '+n)
    return a,m
def check_metadata(capture,inputs,prefix):
    for n in METADATA:equal(capture[prefix+n],inputs[n],'Exact loaded/persistent metadata '+n)
def check_echo(capture,inputs,i):
    e,_=SEQUENCE[i]
    for n in ('input_bits','run_config'):equal(capture['e%d_echo_%s'%(e,n)],inputs[n][i],'Prelaunch echo '+n)
def check_terminal(capture,inputs,i):
    e,rhs=SEQUENCE[i];prefix='e%d_'%e;check_metadata(capture,inputs,prefix)
    for n in ('input_bits','run_config'):equal(capture[prefix+n],inputs[n][i],'Terminal input '+n)
    s=capture[prefix+'status'].reshape(12,40)
    expected={0:1,1:1,2:0,3:5,4:e,5:rhs,6:1,7:1,8:1,9:3,10:2,22:e,23:0,24:1,25:1,26:0,27:2,28:2,29:0,33:1,34:e,35:e,36:1,37:1,38:12,39:3}
    for j,v in expected.items():need(np.all(s[:,j]==v),'Successful bounded per-call state '+str(j))
    for a,b in ((11,12),(13,14)):need(np.array_equal(s[:,a],s[:,b]),'All posted transfers retired')
    root=np.zeros((12,3),dtype='u4');root[11]=1;equal(s[:,30:33],root,'Exact root callback census')
    for n,values in [('precheck_result',[e,rhs,0,0]),('ready_result',[12,12*e,12*rhs,0]),('done_result',[12,12*e,12*rhs,0])]:
        equal(capture[prefix+n],np.broadcast_to(np.array(values,dtype='f4'),(3,4,4)).copy(),'Exact guard result '+n)
    # This in-process guard does not contain expected row/compact data. Local saved audit checks every payload/padding/header word.
def operations():
    out=[dict(operation=n) for n in ('constructor','load','run')]
    out.extend(dict(operation='d2h',**r) for r in INITIAL)
    for i in range(3):
        out.extend(dict(operation='h2d',symbol=n,extent=EXPORTS[n][1],kind='u4',x=0,y=0,width=4,height=3) for n in ('input_bits','run_config'))
        out.extend(dict(operation='d2h',**r) for r in ECHO[i]);out.append(dict(operation='launch',symbol='start'))
        out.extend(dict(operation='d2h',**r) for r in CALLS[i])
    out.extend(dict(operation='d2h',**r) for r in FINAL);out.append(dict(operation='stop'));return out
