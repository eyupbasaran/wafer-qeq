"""Independent saved descriptor expansion/accounting. Never imports the encoder."""
import argparse,hashlib,io,json
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent
PLAN='768338d94577064d868f033a4c8cb29b6f48305ad7967e1945bdbae5f5586ceb'
RESULT='121c3dc26d79eea347696247347055a1f8028cc9d9c92d751b522f3be70d2ebf'

def need(v,s):
    if not bool(v):raise ValueError(s)
def ident(b):return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def stats(a):
    a=np.asarray(a,dtype='i8');k,n=np.unique(a,return_counts=True)
    return dict(minimum=int(a.min()),median=float(np.median(a)),maximum=int(a.max()),histogram={str(int(x)):int(y) for x,y in zip(k,n)})
def expected_groups(local,far,prefix,y):
    """Set/index construction of logical pairs, not a run constructor."""
    out=[]
    ids=np.flatnonzero(local[y]);out.append(np.c_[ids,np.arange(len(ids))+prefix[y]])
    for sy in (y,25):
        ids=np.flatnonzero(far[sy]);out.append(np.c_[ids,np.arange(len(ids))])
    for kind in ('scatter','forward'):
        for sy in range(25):
            if sy==y:out.append(np.empty((0,2),dtype='i8'));continue
            incoming=np.flatnonzero(local[sy]|far[sy])
            positions=np.flatnonzero((local if kind=='scatter' else far)[sy,incoming])
            dest=np.arange(len(positions))+(prefix[sy] if kind=='scatter' else 0)
            out.append(np.c_[positions,dest])
    return out
def verify_program(d,off,wanted):
    need(off.shape==(54,) and off[0]==0 and off[-1]==len(d) and np.all(np.diff(off.astype('i8'))>=0),'Complete owner offset table')
    for group,mapping in enumerate(wanted):
        runs=d[int(off[group]):int(off[group+1])].astype('i8');pieces=[]
        for src,dst,n in runs:
            need(1<=n<=120 and src+n<=65536 and dst+n<=65536,'Valid finite descriptor')
            pieces.append(np.c_[src+np.arange(n),dst+np.arange(n)])
        got=np.concatenate(pieces) if pieces else np.empty((0,2),dtype='i8')
        need(np.array_equal(got,mapping),'Complete exact logical group '+str(group))
        if len(runs)>1:
            mergeable=(runs[:-1,0]+runs[:-1,2]==runs[1:,0])&(runs[:-1,1]+runs[:-1,2]==runs[1:,1])
            need(not mergeable.any(),'Maximal contiguous runs')

def audit(output):
    pins={}
    def get(p,sha=None):
        p=Path(p).resolve();need(p.is_file() and not p.is_symlink(),'Regular saved input');b=p.read_bytes();pin=ident(b)
        need(sha is None or pin['sha256']==sha,'Exact frozen input');pins[str(p)]=pin;return b
    def js(p,sha=None):return json.loads(get(p,sha))
    p=js(HERE/'plan.json',PLAN);r=js(HERE/'result-v1/result.json',RESULT);capture=js(HERE/'capture-v1/result.json')
    need(capture['passed'] is True and capture['known_terminated'] is True and capture['returncode']==0 and capture['failure'] is None and capture['limit_seconds']==120,'Single bounded construction succeeded')
    need(r['status']=='PASS_COMPLETE_2000_OWNER_DESCRIPTOR_METADATA_ONLY' and [x['name'] for x in r['mappings']]==p['names'],'Complete two-map result')
    for n,pin in p['inputs'].items():need(ident(get(pin['path']))=={k:pin[k] for k in ('bytes','sha256')},'Pinned original '+n)
    for n,pin in p['sources'].items():need(ident(get(HERE/n))==pin,'Frozen reviewed source '+n)
    source=js(p['inputs']['result']['path']);reports=[];allmax=[]
    for mapping in r['mappings']:
        name=mapping['name'];case=next(x for x in source['cases'] if x['name']==name)
        with np.load(io.BytesIO(get(p['inputs'][name]['path'])),allow_pickle=False) as z:tables={k:z[k].copy() for k in z.files}
        raw=get(HERE/'result-v1'/(name+'-programs.npz'));need(ident(raw)==mapping['archive'],'Saved complete program archive')
        with np.load(io.BytesIO(raw),allow_pickle=False) as z:
            need(set(z.files)=={'descriptors','offsets','owner_descriptor_base'},'Closed archive');d=z['descriptors'].copy();offs=z['offsets'].copy();bases=z['owner_descriptor_base'].copy()
        need(d.dtype==np.dtype('<u2') and d.ndim==2 and d.shape[1]==3 and offs.shape==(1000,54) and offs.dtype==np.dtype('<u2') and bases.shape==(1001,) and bases.dtype==np.dtype('<u4'),'Saved complete descriptor ABI')
        need(bases[0]==0 and bases[-1]==len(d) and np.all(np.diff(bases.astype('i8'))>=0),'Closed owner bases')
        local=np.unpackbits(tables['local_masks'].view('u1'),axis=-1,bitorder='little').astype(bool)
        far=np.unpackbits(tables['farther_masks'].view('u1'),axis=-1,bitorder='little').astype(bool)
        need(not local[...,120:].any() and not far[...,120:].any(),'No high mask bits');local=local[...,:120];far=far[...,:120]
        need(len(mapping['owners'])==1000,'All owner rows');counts=[];meta=[];deltas=[]
        for owner,row in enumerate(mapping['owners']):
            y=owner//40;prefix=np.r_[0,np.cumsum(local[owner].sum(axis=1))]
            need(np.array_equal(prefix,tables['local_rank_prefix'][owner]),'Original mask ranks')
            program=d[int(bases[owner]):int(bases[owner+1])];verify_program(program,offs[owner],expected_groups(local[owner],far[owner],prefix,y))
            count=len(program);exact=6*count+1232;aligned=(exact+3)//4*4
            want=dict(owner=owner,compact_slots=int(prefix[-1]),group_descriptor_counts=np.diff(offs[owner].astype('i4')).tolist(),descriptors=count,descriptor_bytes=6*count,offset_bytes=108,retained_masks=816,rank_incoming_outgoing_u32=308,metadata_bytes=exact,metadata_aligned4=aligned,delta_from_old968=exact-968,delta_aligned4_from_old968=aligned-968)
            need(row==want,'All complete byte accounting fields');counts.append(count);meta.append(exact);deltas.append(aligned-968)
        need(mapping['descriptor_count']==stats(counts) and mapping['metadata_bytes']==stats(meta),'All-owner distribution')
        maximum=max(counts);allmax.append(maximum)
        need(mapping['maximum_owner_ids']==[i for i,v in enumerate(counts) if v==maximum] and mapping['above_fixed14_capacity834']==sum(x>834 for x in counts),'Worst owners and selected-case coverage')
        need(mapping['canonical_CSR']==case['canonical_CSR'] and mapping['permutation_sha256']==case['permutation_sha256'] and mapping['inverse_sha256']==case['inverse_sha256'],'Same represented coefficients/mapping provenance')
        delta_uniform=(6*maximum+1232+3)//4*4-968
        for old,new in zip(case['censuses'],mapping['prior_proxy_updated_metadata_only']):
            oldvalues=np.array([x['static_proxy_plus4096'] for x in old['per_PE']]);v=oldvalues+np.asarray(deltas);u=oldvalues+delta_uniform
            need(new==dict(rhs=old['rhs'],old_max=int(oldvalues.max()),per_owner_sized_max=int(v.max()),per_owner_sized_above48128=int((v>48128).sum()),mapping_uniform_max=int(u.max()),mapping_uniform_above48128=int((u>48128).sum()),linked_fit_proven=False),'Metadata-only sensitivity')
        reports.append(dict(name=name,owners=1000,group_maps=53000,descriptors_total=int(sum(counts)),min=int(min(counts)),median=float(np.median(counts)),max=maximum,worst_owners=mapping['maximum_owner_ids'],all_saved_programs_exact=True,all_metadata_and_proxy_fields_exact=True))
    common=max(allmax);need(r['common_uniform_metadata']['descriptors']==common,'Common uniform capacity')
    for mapping in r['mappings']:
        case=next(x for x in source['cases'] if x['name']==mapping['name']);delta=(6*common+1232+3)//4*4-968
        for old,new in zip(case['censuses'],mapping['common_uniform_proxy']):
            v=[x['static_proxy_plus4096']+delta for x in old['per_PE']]
            need(new==dict(rhs=old['rhs'],maximum=max(v),above48128=sum(x>48128 for x in v)),'Common uniform metadata sensitivity')
    for path,pin in pins.items():need(ident(Path(path).read_bytes())==pin,'Evidence unchanged after saved audit')
    result=dict(status='PASS_INDEPENDENT_SAVED_2000_OWNER_DESCRIPTOR_AUDIT',plan_sha256=PLAN,result_sha256=RESULT,mappings=reports,
        encoding_rerun=False,new_programs_created=False,numerical_products=0,compiled_fit=False,native_execution=False,input_files=pins)
    with Path(output).open('x',encoding='utf8') as f:json.dump(result,f,indent=2)
    print(json.dumps({k:result[k] for k in ('status','mappings')}));return result
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);audit(p.parse_args().output)
