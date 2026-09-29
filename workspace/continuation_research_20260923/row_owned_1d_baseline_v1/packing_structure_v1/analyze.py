"""Saved packet-run and directional-link census; no new mapping or solver."""
import os
for key in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[key]='1'
import argparse,hashlib,json,io
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent
SCREEN=HERE.parent/'mapping_bitset_screen_v1/result-v1'
EXPECTED='a8b47831410b069fd7f40f4758c884e83fe2543e230e050791739cd8edee490d'
AUDIT=SCREEN.parent/'saved-audit-v1.json'
AUDIT_SHA='454e3780b7108750b77b660314af292fcd62dc0e39bffe298f2cf7d045a19cf9'
PLAN_SHA='90311ebb5c0c278ff13e316d771507fd8a62a31d38522613db9207888e34930a'
NAMES=['current_random','original','rcm','geometric_rcb']
W,H,ROW,OWNERS=40,25,120,1000

def need(v,s):
    if not bool(v):raise ValueError(s)
def identity(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def read(p):
    p=Path(p);need(p.is_file() and not p.is_symlink() and p.stat().st_size<64*1024**2,'Bounded regular evidence')
    a=p.stat();b=p.read_bytes();z=p.stat()
    need((a.st_size,a.st_mtime_ns)==(z.st_size,z.st_mtime_ns),'Stable input');return b
def save(p,v):
    with Path(p).open('x',encoding='utf8') as f:json.dump(v,f,indent=2,allow_nan=False)
def unpack(a):
    need(a.dtype==np.dtype('<u4') and a.shape[-1]==4,'Four-word masks')
    bits=np.unpackbits(a.view('u1'),axis=-1,bitorder='little').astype(bool)
    need(not bits[...,ROW:].any(),'Zero tail bits');return bits[...,:ROW]
def true_runs(a):
    if not len(a):return 0
    return int(a[0])+int(np.count_nonzero(a[1:]&~a[:-1]))
def action_runs(a):
    return (1+int(np.count_nonzero(a[1:]!=a[:-1]))) if len(a) else 0
def summary(a):
    a=list(a)
    return dict(count=len(a),min=int(min(a)) if a else None,median=float(np.median(a)) if a else None,
                max=int(max(a)) if a else None,sum=int(sum(a)))

def copy_runs(source,destination,source_stride=1,destination_stride=1):
    """Groups require BOTH word-address streams to have the declared fixed stride."""
    s=np.asarray(source);d=np.asarray(destination)
    need(s.ndim==d.ndim==1 and s.shape==d.shape,'Paired one-dimensional word indices')
    need(s.dtype.kind in 'iu' and d.dtype.kind in 'iu','Integer word indices')
    need(source_stride>0 and destination_stride>0,'Positive declared strides')
    need(np.all(s>=0) and np.all(d>=0),'Nonnegative word indices')
    if not len(s):return 0
    ds=np.diff(s.astype('i8'));dd=np.diff(d.astype('i8'))
    need(np.all(ds>0) and np.all(dd>0),'Monotone one-use copies')
    return 1+int(np.count_nonzero((ds!=source_stride)|(dd!=destination_stride)))

def word_indices(entries,stride,rhs,offset=0):
    return (np.asarray(entries,dtype='i8')[:,None]*stride+np.arange(rhs)+offset).reshape(-1)

def packet_copy_counts(local,forward,rhs,storage_stride,prefix=0):
    """Packet is densely packed active RHS; local destination may have MAX_RHS stride."""
    local=np.asarray(local,dtype=bool);forward=np.asarray(forward,dtype=bool)
    need(local.shape==forward.shape and local.ndim==1 and np.all(local|forward),'Closed packet actions')
    need(rhs in (1,2) and storage_stride in (rhs,2),'Explicit active or MAX_RHS2 layout')
    result=[]
    for selected,dst_stride,dst_offset in ((local,storage_stride,prefix*storage_stride),(forward,rhs,1)):
        entries=np.flatnonzero(selected)
        src=word_indices(entries,rhs,rhs,1)
        dst=word_indices(np.arange(len(entries)),dst_stride,rhs,dst_offset)
        strict=copy_runs(src,dst)
        affine=copy_runs(src,dst,1,dst_stride if rhs==1 else 1)
        result.extend((strict,affine))
    return result # local strict/affine, forward strict/affine

def initial_copy_counts(mask,rhs,storage_stride):
    entries=np.flatnonzero(mask)
    src=word_indices(entries,storage_stride,rhs)
    dst=word_indices(np.arange(len(entries)),rhs,rhs,1)
    return [copy_runs(src,dst),copy_runs(src,dst,storage_stride if rhs==1 else 1,1)]

def directional_links(incoming,width,height,lanes,rhs):
    incoming=np.asarray(incoming)
    need(incoming.shape==(width*height,height) and incoming.dtype.kind in 'iu','Incoming count geometry')
    need(width>0 and height>0 and lanes>0 and rhs in (1,2),'Positive geometry')
    row=width*lanes;need(np.all(incoming>=0) and np.all(incoming<=row),'Incoming band bounds')
    links={};baseline={}
    for y in range(height):
        for x in range(width-1):
            left=y*width+x;right=left+1
            links[(left,right)]=baseline[(left,right)]=lanes*(x+1)*rhs
            links[(right,left)]=baseline[(right,left)]=lanes*(width-1-x)*rhs
    for owner in range(width*height):
        y=owner//width;need(incoming[owner,y]==0,'Own band is not received vertically')
        for source,indices in ((owner-width,range(y)),(owner+width,range(y+1,height))):
            indices=list(indices)
            if not indices:continue
            counts=incoming[owner,indices]
            links[(source,owner)]=int(np.sum(counts*rhs+(counts>0)))
            baseline[(source,owner)]=len(indices)*row*rhs
    return links,baseline

def require_audit(audit,screen_identity):
    need(audit['status']=='PASS_INDEPENDENT_SAVED_STRUCTURAL_AUDIT' and audit['plan_sha256']==PLAN_SHA,'Qualified mapping audit')
    need([v['name'] for v in audit['cases']]==NAMES,'All four audited mappings')
    joined={str(Path(p).resolve()):pin for p,pin in audit['input_files'].items()}
    need(joined.get(str((SCREEN/'result.json').resolve()))==screen_identity,'Audit joins this exact saved screen')
    return audit

def analyze(output):
    output=Path(output).resolve();need(output.parent==HERE and not output.exists(),'Exclusive output');output.mkdir()
    source={n:identity(read(HERE/n)) for n in ('PLAN.md','analyze.py','test_analyze.py','tests-v1/result.json','tests-v1/stdout.txt','tests-v1/stderr.txt')}
    tests=json.loads(read(HERE/'tests-v1/result.json'));need(tests.get('passed') is True and tests.get('known_terminated') is True,'Passed bounded tiny tests')
    raw=read(SCREEN/'result.json');need(identity(raw)['sha256']==EXPECTED,'Pinned full four-case screen')
    screen=json.loads(raw);need(screen['status']=='PASS_FIXED_MAPPING_BITSET_HOST_SCREEN_ONLY' and screen['names']==NAMES,'Closed four mappings')
    audit_raw=read(AUDIT);need(identity(audit_raw)['sha256']==AUDIT_SHA,'Pinned independent mapping audit')
    audit=require_audit(json.loads(audit_raw),identity(raw))
    evidence={str(SCREEN/'result.json'):identity(raw),str(AUDIT):identity(audit_raw)}
    for case in screen['cases']:
        path=SCREEN/case['name']/'tables.npz';b=read(path);need(identity(b)==case['tables'],'Exact saved tables')
        evidence[str(path)]=identity(b)
    save(output/'intent.json',dict(source=source,input_files=evidence,exploratory_after_mapping_screen=True,
         cases=NAMES,new_mappings=0,new_products=0,new_solver_runs=0))
    results=[]
    try:
        for case in screen['cases']:
            name=case['name'];path=SCREEN/name/'tables.npz'
            table_raw=read(path);need(identity(table_raw)==case['tables'],'Exact stable table bytes')
            with np.load(io.BytesIO(table_raw),allow_pickle=False) as z:
                local=unpack(z['local_masks']);far=unpack(z['farther_masks'])
                prefixes=z['local_rank_prefix'].copy()
            need(local.shape==(OWNERS,H,ROW) and far.shape==(OWNERS,H+1,ROW),'Fixed mask geometry')
            incoming=local|far[:,:H];scatter=[];forward=[];joint=[];initial=[];payloads=[]
            scatter_entries=[];initial_entries=[]
            incoming_count=np.zeros((OWNERS,H),dtype='i8')
            for owner in range(OWNERS):
                y=owner//W;sr=fr=jr=ip=se=0
                need(prefixes[owner,0]==0,'Compact prefix starts at zero')
                need(np.array_equal(prefixes[owner,1:]-prefixes[owner,:-1],local[owner].sum(axis=1)),'Local compact rank counts')
                for sy in range(H):
                    if sy==y:continue
                    use=incoming[owner,sy];a=local[owner,sy,use];b=far[owner,sy,use]
                    need(np.all(a|b),'Every received word used locally or forwarded')
                    # Explicit packet and compact destination addresses, not a packet-only run count.
                    ai=np.flatnonzero(a);bi=np.flatnonzero(b)
                    sr+=copy_runs(ai+1,np.arange(len(ai),dtype='i8')+int(prefixes[owner,sy]))
                    fr+=copy_runs(bi+1,np.arange(len(bi),dtype='i8')+1)
                    se+=len(ai)
                    joint_code=a.astype('u1')+2*b.astype('u1');jr+=action_runs(joint_code)
                    incoming_count[owner,sy]=int(use.sum())
                    payloads.append(int(use.sum()))
                # Initial outgoing subsets read the complete physical row buffer.
                for mask in (far[owner,y],far[owner,H]):
                    ids=np.flatnonzero(mask)
                    ip+=copy_runs(ids,np.arange(len(ids),dtype='i8')+1)
                scatter.append(sr);forward.append(fr);joint.append(jr);initial.append(ip)
                scatter_entries.append(se);initial_entries.append(int(far[owner,y].sum()+far[owner,H].sum()))
            lane_results=[]
            for rhs in (1,2):
                links,baseline=directional_links(incoming_count,W,H,3,rhs)
                total=sum(links.values());expected=case['censuses'][rhs-1]
                need(total==expected['total_link_words'],'Independent total-link census')
                need(sum(baseline.values())==3000*999*rhs,'Exact allgather total')
                best=max(links,key=links.get);basebest=max(baseline,key=baseline.get)
                independent=next(c for c in audit['cases'] if c['name']==name)['censuses'][rhs-1]['directed_link_load']
                need(independent['sum_directed_link_words']==total and independent['maximum_directed_link_words']==links[best]
                     and independent['baseline_maximum_directed_link_words']==baseline[basebest],'Independent directed-link maxima join')
                lane_results.append(dict(rhs=rhs,total_words=total,maximum_directional_link_words=links[best],
                    maximizing_link_source_destination=list(best),baseline_maximum_directional_link_words=baseline[basebest],
                    maximum_link_reduction=1-links[best]/baseline[basebest],
                    maximum_same_link_ratio=max(links[k]/baseline[k] for k in links),
                    word_load_is_not_latency_or_concurrency_model=True))
            # Descriptor budgets exclude fixed phase/rank/count metadata and native code.
            copies=[a+b+c for a,b,c in zip(scatter,forward,initial)]
            descriptor2=[2*n for n in joint]
            layouts=[]
            # Adjacent two-word lane expansion preserves the one-word run boundaries.
            # With active RHS1 in stride2 storage, every strict local/initial copy is isolated;
            # the corresponding fixed (1,2)/(2,1) affine groups retain the original boundaries.
            for rhs in (1,2):
                for layout in ('active_width','MAX_RHS2'):
                    padded=rhs==1 and layout=='MAX_RHS2'
                    sc=scatter_entries if padded else scatter
                    ip=initial_entries if padded else initial
                    strict=[a+b+c for a,b,c in zip(sc,forward,ip)]
                    layouts.append(dict(rhs=rhs,storage_layout=layout,storage_stride=2 if layout=='MAX_RHS2' else rhs,
                        strict_contiguous_local_scatter_runs_per_PE=summary(sc),
                        strict_contiguous_forward_runs_per_PE=summary(forward),
                        strict_contiguous_initial_pack_runs_per_PE=summary(ip),
                        strict_contiguous_combined_runs_per_PE=summary(strict),
                        fixed_stride_combined_groups_per_PE=summary(copies),
                        fixed_stride_scatter_source_destination=[1,2] if padded else [1,1],
                        fixed_stride_initial_source_destination=[2,1] if padded else [1,1],
                        hypothetical_six_byte_strict_copy_descriptor_payload=summary([6*v for v in strict]),
                        hypothetical_six_byte_fixed_stride_group_payload=summary([6*v for v in copies]),
                        fixed_stride_descriptor_encoding_and_SDK_support_qualified=False))
            results.append(dict(name=name,link_census=lane_results,
                copy_layout_sensitivities=layouts,joint_local_forward_action_runs_per_PE=summary(joint),
                two_byte_joint_action_run_payload_only=summary(descriptor2),
                nonempty_packet_entries=summary([v for v in payloads if v]),
                initial_pack_and_rank_offsets_excluded_from_two_byte_estimate=True,
                own_band_local_scatter_and_horizontal_packing_excluded=True,
                runtime_encoding_implemented=False,DSD_instruction_count_measured=False,
                compiled_fit=False,performance_claimed=False))
        for path,pin in evidence.items():need(identity(read(path))==pin,'Input remains frozen')
        for n,pin in source.items():need(identity(read(HERE/n))==pin,'Source remains frozen')
        result=dict(status='PASS_SAVED_MAPPING_PACKET_STRUCTURE_ONLY',cases=results,input_files=evidence,source=source,
            exploratory_after_mapping_screen=True,independent_mapping_audit_verified=True,new_mappings=0,new_products=0,
            new_solver_runs=0,native_execution=False,performance_claimed=False)
        save(output/'result.json',result);print(json.dumps(dict(status=result['status'],cases=len(results))))
    except BaseException as e:
        save(output/'failure.json',dict(error=repr(e),completed_cases=[v['name'] for v in results]));raise

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args();analyze(a.output)
