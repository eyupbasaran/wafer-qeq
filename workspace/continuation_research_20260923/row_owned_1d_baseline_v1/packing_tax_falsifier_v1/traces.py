"""Saved-data trace selection and independent packet oracles; no native code."""
import argparse, hashlib, io, json, platform
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
SCREEN = HERE.parent / 'mapping_bitset_screen_v1'
NAMES = ('geometric_rcb', 'current_random')
W, H, ROW, OWNERS, WORDS = 40, 25, 120, 1000, 4
POISON = np.uint32(0xdeadbeef)
PINS = {
    'result': (SCREEN/'result-v1/result.json', 'a8b47831410b069fd7f40f4758c884e83fe2543e230e050791739cd8edee490d'),
    'audit': (SCREEN/'saved-audit-v1.json', '454e3780b7108750b77b660314af292fcd62dc0e39bffe298f2cf7d045a19cf9'),
    'geometric_rcb': (SCREEN/'result-v1/geometric_rcb/tables.npz', 'eadc108f3b4602dcdd3481dea2a11537eab91246bd630e61acd55b0fb7530541'),
    'current_random': (SCREEN/'result-v1/current_random/tables.npz', '8865a4206114fcb3a777ffdbb1289a0600671197a51d46f9d360ff67e744f037'),
}
SOURCES = ('PLAN.md', 'traces.py', 'test_traces.py')

def need(v, message):
    if not bool(v): raise ValueError(message)

def identity(raw): return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}

def read(path):
    path = Path(path)
    need(path.is_file() and not path.is_symlink(), 'Regular evidence file')
    a = path.stat(); need(a.st_size <= 64*1024**2, 'Bounded evidence')
    raw = path.read_bytes(); b = path.stat()
    need((a.st_size, a.st_mtime_ns) == (b.st_size, b.st_mtime_ns) and len(raw) == a.st_size, 'Stable evidence')
    return raw

def write_json(path, value):
    with Path(path).open('x', encoding='utf8', newline='\n') as f:
        json.dump(value, f, indent=2, sort_keys=True, allow_nan=False); f.write('\n')

def bits(a):
    a = np.asarray(a)
    need(a.dtype == np.dtype('<u4') and a.shape[-1] == WORDS, 'Four-word masks')
    out = np.unpackbits(a.view('u1'), axis=-1, bitorder='little').astype(bool)
    need(not out[..., ROW:].any(), 'Zero mask tail')
    return out[..., :ROW]

def check_tables(z):
    shapes = {'local_masks': (OWNERS,H,WORDS), 'farther_masks': (OWNERS,H+1,WORDS),
              'local_rank_prefix': (OWNERS,H+1), 'incoming_counts': (OWNERS,H-1),
              'outgoing_counts': (OWNERS,H+1)}
    for key, shape in shapes.items():
        dtype = '<u4' if key.endswith('masks') else '<u2'
        need(z[key].shape == shape and z[key].dtype == np.dtype(dtype), 'Exact '+key+' ABI')
    local, far = bits(z['local_masks']), bits(z['farther_masks'])
    need(np.all(z['local_rank_prefix'][:,0] == 0), 'Rank begins at zero')
    need(np.array_equal(np.diff(z['local_rank_prefix'].astype('i4'),axis=1),local.sum(axis=2)), 'All rank counts')
    need(np.array_equal(z['outgoing_counts'], far.sum(axis=2)), 'All outgoing counts')
    for owner in range(OWNERS):
        y, x = divmod(owner, W)
        need(local[owner,y,3*x:3*x+3].all(), 'Owned words retained')
        expected = (local[owner] | far[owner,:H]).sum(axis=1)
        need(np.array_equal(np.delete(expected,y),z['incoming_counts'][owner]), 'All incoming counts')
        if y == 0: need(not far[owner,H].any(), 'No initial north boundary packet')
        if y == H-1: need(not far[owner,y].any(), 'No initial south boundary packet')
    return local, far

def owner_metrics(local, far):
    """Entry work, never cycle weights; incident link loads include RHS2 headers."""
    rows=[]
    for owner in range(OWNERS):
        y,x=divmod(owner,W); lc=local[owner].sum(axis=1); fc=far[owner].sum(axis=1)
        inc=(local[owner]|far[owner,:H]).sum(axis=1); inc[y]=0
        scatter=int(np.count_nonzero(inc)); forward=int(np.count_nonzero(np.delete(fc[:H],y)))
        initial=int(fc[y]>0)+int(fc[H]>0)
        scan=ROW*(1+scatter+forward+initial)
        copies=int(lc.sum()+fc.sum())
        # All incoming and outgoing vertical links, and fixed horizontal links.
        def load(counts): return int(np.sum(2*counts+(counts>0)))
        north_in=load(inc[y+1:]); south_in=load(inc[:y])
        south_out=load(fc[:y+1]); north_out=load(np.r_[fc[y+1:H],fc[H]])
        horizontal=[6*x,6*(W-1-x),6*(x+1) if x<W-1 else 0,6*(W-x) if x>0 else 0]
        rows.append({'owner':owner,'membership_positions_scanned':scan,'entries_copied':copies,
                     'compact_slots':int(lc.sum()),'max_incident_link_words_rhs2':max(north_in,south_in,south_out,north_out,*horizontal)})
    return rows

def select(rows):
    need(len(rows)>0 and [r['owner'] for r in rows] == list(range(len(rows))), 'Complete ordered owner metrics')
    work=lambda r:(r['membership_positions_scanned'],r['entries_copied'])
    choices=[('max_scan_copy', min(rows,key=lambda r:(-work(r)[0],-work(r)[1],r['owner']))),
             ('max_compact',min(rows,key=lambda r:(-r['compact_slots'],r['owner']))),
             ('max_incident_link_rhs2',min(rows,key=lambda r:(-r['max_incident_link_words_rhs2'],r['owner']))),
             ('lower_median_work',sorted(rows,key=lambda r:(*work(r),r['owner']))[(len(rows)-1)//2])]
    out=[]
    for rule,row in choices:
        found=next((x for x in out if x['owner']==row['owner']),None)
        if found is None: out.append({**row,'selection_rules':[rule]})
        else: found['selection_rules'].append(rule)
    return out

def header(sy, count, rhs, epoch):
    need(0<=sy<H and 1<=count<=ROW and rhs in (1,2) and 1<=epoch<=16, 'Header fields')
    return np.uint32((2<<30)|(epoch<<14)|((rhs-1)<<13)|(sy<<8)|count)

def token(gid,lane,epoch):
    # Exact normal bit patterns except deterministic signed-zero positions.
    if (int(gid)+7*lane)%29==0: return np.uint32(0x80000000 if (int(gid)+epoch+lane)%2 else 0)
    return np.uint32((0x3f000000 if lane==0 else 0xbf000000)+epoch*8192+int(gid))

def canonical(v): return np.uint32(0) if int(v)&0x7fffffff==0 else np.uint32(v)

def band_order(y):
    return [sy for k in range(H-1) for sy in (y-k-1,y+k+1) if 0<=sy<H]

def packet(ids,sy,rhs,epoch):
    ids=np.asarray(ids,dtype='i4'); out=np.full(1+2*ROW,POISON,dtype='<u4')
    if len(ids):
        out[0]=header(sy,len(ids),rhs,epoch)
        for i,j in enumerate(ids):
            for lane in range(rhs): out[1+i*rhs+lane]=canonical(token(sy*ROW+j,lane,epoch))
    return out

def construct(local_words,far_words,prefix,owner,rhs,epoch):
    """Set/index oracle; no scalar mask scan or native implementation import."""
    local,far=bits(local_words),bits(far_words); y=owner//W
    need(local.shape==(H,ROW) and far.shape==(H+1,ROW), 'Single-owner masks')
    need(np.array_equal(np.r_[0,np.cumsum(local.sum(axis=1))],prefix), 'Single-owner rank')
    own=np.full((ROW,2),POISON,dtype='<u4'); echoes=own.copy()
    for j in range(ROW):
        for lane in range(rhs):
            echoes[j,lane]=token(y*ROW+j,lane,epoch); own[j,lane]=canonical(echoes[j,lane])
    incoming=np.full((H,1+2*ROW),POISON,dtype='<u4')
    forward=np.full((H+1,1+2*ROW),POISON,dtype='<u4')
    compact=np.full((int(prefix[-1]),2),POISON,dtype='<u4')
    valid=np.zeros((len(compact)+31)//32,dtype='<u4')
    for sy in range(H):
        if sy!=y: incoming[sy]=packet(np.flatnonzero(local[sy]|far[sy]),sy,rhs,epoch)
        ids=np.flatnonzero(local[sy])
        for i,j in enumerate(ids):
            slot=int(prefix[sy])+i
            for lane in range(rhs):compact[slot,lane]=canonical(token(sy*ROW+j,lane,epoch))
            valid[slot//32]|=np.uint32(1<<(slot%32))
        forward[sy]=packet(np.flatnonzero(far[sy]),sy,rhs,epoch)
    forward[H]=packet(np.flatnonzero(far[H]),y,rhs,epoch)
    inputs=dict(local_masks=local_words.copy(),farther_masks=far_words.copy(),local_rank_prefix=prefix.copy(),
                own_row_bits=own,own_row_precanonical_echo=echoes,incoming_bits=incoming,
                source_order=np.asarray(band_order(y),dtype='<u2'),config=np.asarray([owner,rhs,epoch],dtype='<u4'))
    return inputs,dict(compact_bits=compact,valid_bits=valid,forward_bits=forward)

def scalar_replay(inputs):
    """Separate scalar bit-by-bit four-word implementation and strict padding checks."""
    local,far=inputs['local_masks'],inputs['farther_masks'];prefix=inputs['local_rank_prefix']
    owner,rhs,epoch=map(int,inputs['config']);y=owner//W
    need(rhs in (1,2) and 0<=owner<OWNERS, 'Replay configuration')
    need(np.array_equal(inputs['source_order'],band_order(y)), 'Near-to-far source order')
    bits(local);bits(far) # reject unused mask bits without using these decoded values
    def on(words,j): return (int(words[j//32])>>(j%32))&1
    compact=np.full((int(prefix[-1]),2),POISON,dtype='<u4');valid=np.zeros((len(compact)+31)//32,dtype='<u4')
    forward=np.full((H+1,1+2*ROW),POISON,dtype='<u4')
    def store(slot,values):
        need(slot<len(compact) and not (int(valid[slot//32])>>(slot%32)&1), 'Unique valid compact slot')
        compact[slot,:rhs]=values;valid[slot//32]|=np.uint32(1<<(slot%32))
    rank=int(prefix[y])
    for j in range(ROW):
        if on(local[y],j):store(rank,inputs['own_row_bits'][j,:rhs]);rank+=1
    need(rank==int(prefix[y+1]), 'Own rank')
    for index in (y,H):
        n=sum(on(far[index],j) for j in range(ROW))
        if n:
            forward[index,0]=header(y,n,rhs,epoch);at=0
            for j in range(ROW):
                if on(far[index],j):
                    forward[index,1+at*rhs:1+(at+1)*rhs]=inputs['own_row_bits'][j,:rhs];at+=1
    for sy in map(int,inputs['source_order']):
        src=inputs['incoming_bits'][sy];n=sum(on(local[sy],j)|on(far[sy],j) for j in range(ROW))
        need(np.all(src[1+n*rhs:]==POISON), 'Incoming poison tail')
        if not n: need(np.all(src==POISON),'Empty packet remains poison');continue
        need(src[0]==header(sy,n,rhs,epoch),'Exact input header')
        at=0;rank=int(prefix[sy])
        for j in range(ROW):
            l,f=on(local[sy],j),on(far[sy],j)
            if l or f:
                if l:store(rank,src[1+at*rhs:1+(at+1)*rhs])
                at+=1
            if l:rank+=1
        need(at==n and rank==int(prefix[sy+1]),'Scatter cursor/rank')
        count=sum(on(far[sy],j) for j in range(ROW))
        if count:
            forward[sy,0]=header(sy,count,rhs,epoch);at=0;out=0
            for j in range(ROW):
                l,f=on(local[sy],j),on(far[sy],j)
                if l or f:
                    if f:
                        forward[sy,1+out*rhs:1+(out+1)*rhs]=src[1+at*rhs:1+(at+1)*rhs];out+=1
                    at+=1
            need(at==n and out==count,'Forward cursor/count')
    need(np.all(inputs['incoming_bits'][y]==POISON),'Own band not received')
    if rhs==1:need(np.all(inputs['own_row_bits'][:,1]==POISON),'Inactive own lane poison')
    return dict(compact_bits=compact,valid_bits=valid,forward_bits=forward)

def load():
    raw={k:read(p) for k,(p,sha) in PINS.items()}
    for k,(_,sha) in PINS.items():need(identity(raw[k])['sha256']==sha,'Pinned '+k)
    result,audit=json.loads(raw['result']),json.loads(raw['audit'])
    need(result['status']=='PASS_FIXED_MAPPING_BITSET_HOST_SCREEN_ONLY' and audit['status']=='PASS_INDEPENDENT_SAVED_STRUCTURAL_AUDIT','Qualified mapping evidence')
    joins={str(Path(k).resolve()):v for k,v in audit['input_files'].items()}
    need(joins[str(PINS['result'][0].resolve())]==identity(raw['result']),'Audit/result join')
    tables={}
    for name in NAMES:
        case=next(c for c in result['cases'] if c['name']==name)
        need(case['tables']==identity(raw[name]),'Result/table join')
        need(joins[str(PINS[name][0].resolve())]==identity(raw[name]),'Audit/table join')
        with np.load(io.BytesIO(raw[name]),allow_pickle=False) as z: tables[name]={k:z[k].copy() for k in z.files}
        check_tables(tables[name])
    return tables,{str(p):identity(raw[k]) for k,(p,_) in PINS.items()}

def prepare(output):
    """Call only after review. Saved metadata/transport-token construction, no H products."""
    output=Path(output).resolve();need(output.parent==HERE and not output.exists(),'Exclusive local fixture')
    source={n:identity(read(HERE/n)) for n in SOURCES}
    test=json.loads(read(HERE/'tests-v1/result.json'))
    need(test.get('passed') is True and test.get('known_terminated') is True,'Bounded synthetic tests')
    source['tests-v1/result.json']=identity(read(HERE/'tests-v1/result.json'))
    tables,pins=load(); selected={}; archive={}; oracle={};cases=[]
    for name in NAMES:
        z=tables[name];local,far=check_tables(z);selected[name]=select(owner_metrics(local,far))
        for row in selected[name]:
            owner=row['owner']
            for rhs in (1,2):
                epoch=len(cases)+1;key=f'{name}-owner{owner}-rhs{rhs}'
                inp,exp=construct(z['local_masks'][owner],z['farther_masks'][owner],z['local_rank_prefix'][owner],owner,rhs,epoch)
                got=scalar_replay(inp)
                for k,v in exp.items():need(np.array_equal(v,got[k]),'Independent oracle/replay '+key+'/'+k);oracle[key+'__'+k]=v
                for k,v in inp.items():archive[key+'__'+k]=v
                cases.append(dict(case_id=key,mapping=name,owner=owner,rhs=rhs,epoch=epoch,selection_rules=row['selection_rules']))
    need(0<len(cases)<=16,'Complete fixed denominator')
    output.mkdir();write_json(output/'intent.json',dict(source=source,input_files=pins,selection=selected,cases=cases))
    for filename,arrays in (('inputs.npz',archive),('oracle-local-only.npz',oracle)):
        with (output/filename).open('xb') as f:np.savez_compressed(f,**arrays)
    for p,pin in pins.items():need(identity(read(p))==pin,'Preserved input')
    for n,pin in source.items():need(identity(read(HERE/n))==pin,'Preserved source')
    manifest=dict(status='PASS_FIXED_PACKING_TAX_INPUTS_AND_LOCAL_ORACLE_ONLY',cases=cases,selection=selected,input_files=pins,source=source,
                  input_archive=identity(read(output/'inputs.npz')),host_only_oracle=identity(read(output/'oracle-local-only.npz')),
                  versions=dict(python=platform.python_version(),numpy=np.__version__),native_execution=False,new_H_products=0,new_solver_runs=0,
                  source_width=120,mask_words=4,storage_stride=2,performance_claimed=False,break_even_cycles=None)
    write_json(output/'manifest.json',manifest);return manifest

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args();r=prepare(a.output)
    print(json.dumps(dict(status=r['status'],cases=len(r['cases']))))
