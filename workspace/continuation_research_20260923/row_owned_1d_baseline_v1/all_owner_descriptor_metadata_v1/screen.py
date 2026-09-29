"""Complete frozen-owner descriptor census; no numerical or native execution."""
import argparse,hashlib,importlib.util,io,json,time
from pathlib import Path
import numpy as np

HERE=Path(__file__).resolve().parent
BASE=HERE.parent
PACK=BASE/'packing_tax_falsifier_v1'
ENCODER=PACK/'descriptor_preview_v1/encoder.py'
ENCODER_SHA='0ddb4491b5bf74f16202bc349ad35e721d66a358d606abae196d2b2e53dd3a83'
TRACES=PACK/'traces.py'
TRACES_SHA='47904c5e61a82a20e0bc1c434861eec30ba45fc3ebeab87390a05fd6d13603a9'
NAMES=('geometric_rcb','current_random')

def need(v,s):
    if not bool(v):raise ValueError(s)

def ident(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())

def read(path):
    path=Path(path);need(path.is_file() and not path.is_symlink() and path.stat().st_size<=64*1024**2,'Bounded regular input')
    return path.read_bytes()

def load(path,sha,name):
    raw=read(path);need(ident(raw)['sha256']==sha,'Pinned reviewed helper')
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec)
    exec(compile(raw,str(path),'exec'),m.__dict__);return m

def write(path,obj):
    with Path(path).open('x',encoding='utf8') as f:json.dump(obj,f,indent=2,allow_nan=False)

def metadata(d):
    need(type(d) is int and 0<=d<=6120,'Descriptor count bound')
    exact=6*d+1232;padded=(exact+3)//4*4
    return dict(descriptors=d,descriptor_bytes=6*d,offset_bytes=108,retained_masks=816,
        rank_incoming_outgoing_u32=308,metadata_bytes=exact,metadata_aligned4=padded,
        delta_from_old968=exact-968,delta_aligned4_from_old968=padded-968)

def summary(values):
    x=np.asarray(values,dtype='i8');need(x.size>0,'Nonempty complete census')
    k,n=np.unique(x,return_counts=True)
    return dict(minimum=int(x.min()),median=float(np.median(x)),maximum=int(x.max()),
        histogram={str(int(a)):int(b) for a,b in zip(k,n)})

def prospective():
    t=load(TRACES,TRACES_SHA,'all_owner_source_traces')
    paths={'encoder':ENCODER,'traces':TRACES,**{k:v[0] for k,v in t.PINS.items()}}
    inputs={}
    for name,path in paths.items():
        raw=read(path);pin=ident(raw)
        expected=ENCODER_SHA if name=='encoder' else TRACES_SHA if name=='traces' else t.PINS[name][1]
        need(pin['sha256']==expected,'Frozen input '+name);inputs[name]=dict(path=str(path.resolve()),**pin)
    tests=json.loads(read(HERE/'tests-v1/result.json'))
    need(tests['passed'] is True and tests['known_terminated'] is True and tests['returncode']==0 and tests['failure'] is None,'Bounded tiny tests')
    sources={n:ident(read(HERE/n)) for n in ('screen.py','test_screen.py','PLAN.md','tests-v1/result.json')}
    return dict(schema='all-owner-descriptor-metadata-plan-v1',names=list(NAMES),owners_per_mapping=1000,
        geometry=[40,25],rows_per_owner=3,groups=53,offsets=54,MAX_RHS=2,storage_stride=2,
        inputs=inputs,sources=sources,watchdog_seconds=120,cooperative_seconds=110,
        old_metadata_bytes=968,new_metadata_formula='6D+1232',fixed14_descriptor_capacity=834,
        independent_group_expansion_required=True,numerical_products=0,solver_runs=0,native_execution=False)

def prepare():
    need(not (HERE/'plan.json').exists(),'Exclusive prospective plan');p=prospective();write(HERE/'plan.json',p);return p

def check_arrays(z,case):
    for name,pin in case['array_identities'].items():
        a=z[name];need(a.dtype.name==pin['dtype'] and list(a.shape)==pin['shape'] and ident(a.tobytes())['sha256']==pin['sha256'],'Exact saved array '+name)
    p=z['permutation_new_to_old'];inverse=z['permutation_old_to_new']
    need(np.array_equal(np.sort(p),np.arange(3000)) and np.array_equal(inverse[p],np.arange(3000)),'Same complete coordinate mapping')

def run(plan_sha,output):
    start=time.monotonic();output=Path(output);raw=read(HERE/'plan.json');need(ident(raw)['sha256']==plan_sha,'Explicit frozen plan')
    p=json.loads(raw);need(p==prospective(),'Plan sources/inputs unchanged');need(not output.exists(),'Exclusive run output');output.mkdir()
    result=dict(status='FAIL_ALL_OWNER_DESCRIPTOR_CENSUS',plan_sha256=plan_sha,mappings=[],numerical_products=0,solver_runs=0,
        compiled_fit=False,linked_code_measured=False,native_execution=False,performance_claimed=False,
        RHS1_proxy_is_not_MAX_RHS2_compiled_fit=True)
    def guard():need(time.monotonic()-start<110,'Fixed cooperative110s guard')
    try:
        e=load(ENCODER,ENCODER_SHA,'all_owner_reviewed_encoder');t=load(TRACES,TRACES_SHA,'all_owner_reviewed_tables')
        source=json.loads(read(Path(p['inputs']['result']['path'])));audit=json.loads(read(Path(p['inputs']['audit']['path'])))
        need(audit['status']=='PASS_INDEPENDENT_SAVED_STRUCTURAL_AUDIT','Saved complete mapping audit')
        result['linked_reference_assumption']=source['linked_memory_reference']
        for name in NAMES:
            guard();case=next(x for x in source['cases'] if x['name']==name)
            need(case['complete_coefficient_coordinate_equivalence'] is True and case['transcode']['bytes_per_PE']==968,'Prior coefficient/mapping proof and old metadata')
            with np.load(io.BytesIO(read(Path(p['inputs'][name]['path']))),allow_pickle=False) as f:z={k:f[k].copy() for k in f.files}
            check_arrays(z,case);t.check_tables(z)
            rows=[];programs=[];offsets=[];bases=[0]
            for owner in range(1000):
                guard();program=e.encode(z['local_masks'][owner],z['farther_masks'][owner],z['local_rank_prefix'][owner],owner)
                # The pinned encoder independently expands every group against maps_scalar.
                d=len(program['descriptors']);m=metadata(d);need(e.memory(program,int(z['local_rank_prefix'][owner,-1]))['metadata_native_u32_with_masks']==m['metadata_bytes'],'Independent complete accounting formula')
                rows.append(dict(owner=owner,compact_slots=int(z['local_rank_prefix'][owner,-1]),group_descriptor_counts=np.diff(program['offsets'].astype('i4')).tolist(),**m))
                programs.append(program['descriptors']);offsets.append(program['offsets']);bases.append(bases[-1]+d)
            path=output/(name+'-programs.npz')
            with path.open('xb') as f:np.savez_compressed(f,descriptors=np.concatenate(programs),offsets=np.stack(offsets),owner_descriptor_base=np.asarray(bases,dtype='<u4'))
            counts=[r['descriptors'] for r in rows];uniform=max(counts);uniform_delta=metadata(uniform)['delta_aligned4_from_old968']
            proxies=[]
            for census in case['censuses']:
                need(len(census['per_PE'])==1000 and [x['owner'] for x in census['per_PE']]==list(range(1000)),'All1000 prior owner proxies')
                old=np.asarray([x['static_proxy_plus4096'] for x in census['per_PE']],dtype='i8')
                changed=old+np.asarray([x['delta_aligned4_from_old968'] for x in rows],dtype='i8')
                uniform_values=old+uniform_delta
                proxies.append(dict(rhs=census['rhs'],old_max=int(old.max()),per_owner_sized_max=int(changed.max()),
                    per_owner_sized_above48128=int((changed>48128).sum()),mapping_uniform_max=int(uniform_values.max()),
                    mapping_uniform_above48128=int((uniform_values>48128).sum()),linked_fit_proven=False))
            result['mappings'].append(dict(name=name,owners=rows,descriptor_count=summary(counts),metadata_bytes=summary([x['metadata_bytes'] for x in rows]),
                uniform_mapping_descriptor_capacity=uniform,uniform_mapping_metadata=metadata(uniform),
                above_fixed14_capacity834=sum(d>834 for d in counts),maximum_owner_ids=[r['owner'] for r in rows if r['descriptors']==uniform],
                archive=ident(read(path)),coefficient_coordinate_proof_reused=True,canonical_CSR=case['canonical_CSR'],
                permutation_sha256=case['permutation_sha256'],inverse_sha256=case['inverse_sha256'],CAP=case['CAP'],
                prior_proxy_updated_metadata_only=proxies,all53000_group_maps_independently_expanded=True))
        common=max(m['uniform_mapping_descriptor_capacity'] for m in result['mappings'])
        result['common_uniform_metadata']=metadata(common)
        for mapping in result['mappings']:
            case=next(x for x in source['cases'] if x['name']==mapping['name'])
            mapping['common_uniform_proxy']=[dict(rhs=c['rhs'],maximum=max(x['static_proxy_plus4096'] for x in c['per_PE'])+metadata(common)['delta_aligned4_from_old968'],
                above48128=sum(x['static_proxy_plus4096']+metadata(common)['delta_aligned4_from_old968']>48128 for x in c['per_PE'])) for c in case['censuses']]
        for name,pin in p['inputs'].items():need(ident(read(pin['path']))=={k:pin[k] for k in ('bytes','sha256')},'Inputs unchanged '+name)
        guard();result['status']='PASS_COMPLETE_2000_OWNER_DESCRIPTOR_METADATA_ONLY'
    except Exception as exc:result['error']=repr(exc)
    result['wall_seconds']=time.monotonic()-start;write(output/'result.json',result)
    print(json.dumps({k:result[k] for k in ('status','wall_seconds')}));return result

if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--prepare',action='store_true');a.add_argument('--plan-sha256');a.add_argument('--output',type=Path)
    v=a.parse_args()
    if v.prepare:prepare()
    else:raise SystemExit(0 if run(v.plan_sha256,v.output)['status']=='PASS_COMPLETE_2000_OWNER_DESCRIPTOR_METADATA_ONLY' else 2)
