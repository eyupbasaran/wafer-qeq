"""SDK-free, local-only endpoint reader; no solver or legacy auditor imports."""
import argparse
import hashlib
import io
import json
import math
from pathlib import Path, PurePosixPath
import platform
import sys
import time
import zipfile
import numpy as np

sys.dont_write_bytecode = True
SCHEMA = 'qeq-compact-endpoint-evidence-v1'
SCOPE = 'common-root cold setup and solver; excludes initial BOOT reduction and final broadcast tail'
GATES = {'residual': 1e-6, 'charge_max_abs': 1e-6, 'neutrality': 2**-24}
SPECS = {'water3000_dense_abi27': ('water3000',27,40,25),
         'ordinary_abi32': ('cho105',32,5,7),
         'selective_abi30_first': ('cho105',30,5,7),
         'selective_abi30_repeat': ('cho105',30,5,7),
         'accurate_abi30_first': ('cho105',30,5,7),
         'accurate_abi30_repeat': ('cho105',30,5,7),
         'accurate_abi29': ('cho105',29,5,7)}
KEYS = {'pilot_input_bits':(6,'u4'), 'pilot_vectors':(12,'u4'),
        'pilot_status':(24,'u4'), 'pilot_scalars':(12,'u4'), 'root_time':(6,'u2')}


def need(ok, message):
    if not bool(ok):
        raise ValueError(message)


def identity(raw):
    return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())


def strict_json(raw):
    def pairs(items):
        out = {}
        for key, value in items:
            need(key not in out,'Duplicate JSON key')
            out[key] = value
        return out
    def bad(value):
        raise ValueError('Nonfinite JSON: '+value)
    return json.loads(raw,object_pairs_hook=pairs,parse_constant=bad)


def read(path):
    need(path.is_file() and not path.is_symlink(),'Regular file required')
    before=path.stat()
    need(before.st_size<=32*1024**2,'Bounded file size')
    raw=path.read_bytes();after=path.stat()
    need((before.st_size,before.st_mtime_ns,before.st_ino)==(after.st_size,after.st_mtime_ns,after.st_ino),
         'Input changed during read')
    need(len(raw)==before.st_size,'Complete read')
    return raw


def confined(root, name):
    need(isinstance(name,str) and '\\' not in name and ':' not in name,'Portable relative path')
    p=PurePosixPath(name)
    need(not p.is_absolute() and name==p.as_posix() and '..' not in p.parts and bool(p.parts),'Confined path')
    path=root.joinpath(*p.parts)
    need(not any(x.is_symlink() for x in [path,*path.parents] if x!=root.parent),'No symlink path')
    need(path.resolve().is_relative_to(root.resolve()),'Path stays in bundle')
    return path


def archive(raw):
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        names=z.namelist()
        need(len(names)==len(set(names)) and 0<len(names)<=128,'Unique bounded archive members')
        need(all(n.endswith('.npy') and '/' not in n and '\\' not in n for n in names),'Flat NPY archive')
        need(sum(i.file_size for i in z.infolist())<=64*1024**2,'Bounded archive expansion')
    with np.load(io.BytesIO(raw),allow_pickle=False) as z:
        return {name:z[name].copy() for name in z.files}


def same(a,b,label):
    need(a.dtype==b.dtype and a.shape==b.shape and a.tobytes()==b.tobytes(),label)


def arr(a,shape,dtype,label):
    need(a.shape==shape and a.dtype==np.dtype(dtype),'Shape and dtype '+label)
    if a.dtype.kind in 'fiu':need(np.isfinite(a).all(),'Finite '+label)
    return a


def permutation(p,inv,n):
    arr(p,(n,),'<i8','permutation');arr(inv,(n,),'<i8','inverse')
    need(np.array_equal(np.sort(p),np.arange(n)),'Bijection')
    need(np.array_equal(inv[p],np.arange(n)),'Permutation inverse')


def csr_check(data,cols,ptr,n):
    arr(data,(len(data),),'<f4','CSR data')
    need(cols.shape==data.shape and cols.dtype.kind in 'iu','CSR column shape and type')
    need(ptr.shape==(n+1,) and ptr.dtype.kind in 'iu','CSR row shape and type')
    need(ptr[0]==0 and ptr[-1]==len(data) and np.all(ptr[1:]>=ptr[:-1]),'CSR row bounds')
    need(np.all((cols>=0)&(cols<n)) and np.all(data!=0),'CSR columns and explicit nonzeros')
    for i in range(n):
        a=cols[ptr[i]:ptr[i+1]]
        need(np.all(a[1:]>a[:-1]),'Canonical sorted unique CSR row')


def h_product(problem,q):
    n=problem['n'];data,cols,ptr=(problem[k] for k in ('data','cols','ptr'))
    arr(q,(n,),'<f8','evaluation charge')
    # FP32*FP32 products are exact in FP64; reference FP64 products are rounded.
    # fsum reduces summation error but is not an arbitrary-precision certificate.
    return np.array([math.fsum(float(data[k])*float(q[cols[k]])
                              for k in range(int(ptr[i]),int(ptr[i+1])))
                     for i in range(n)],dtype='<f8')


def project(x):
    return np.asarray(x,dtype='<f8')-math.fsum(map(float,x))/len(x)


def norm(x):
    return math.sqrt(math.fsum(float(v)*float(v) for v in x))


def endpoint(problem,q):
    q=np.asarray(q,dtype='<f8')
    hq=h_product(problem,q)
    den=norm(project(problem['chi']))
    need(den>0,'Nonzero fixed residual denominator')
    eta=norm(project(hq+problem['chi'].astype('<f8')))/den
    charge_error=float(np.max(np.abs(q-problem['reference'])))
    total=math.fsum(map(float,q));l1=math.fsum(abs(float(v)) for v in q)
    neutrality=abs(total)/l1 if l1 else 0.0
    metrics=dict(true_projected_relative_residual=eta,charge_max_abs_error=charge_error,
                 scaled_neutrality=neutrality,charge_sum=total,normalization_Pchi_norm=den)
    need(all(math.isfinite(v) for v in metrics.values()),'Finite endpoint metrics')
    metrics['endpoint_joint_pass']=bool(eta<=GATES['residual'] and charge_error<=GATES['charge_max_abs']
                                        and neutrality<=GATES['neutrality'])
    return metrics


def load_problem(name,files,raws):
    f=archive(raws[files['fixture']]);ref=archive(raws[files['reference']])
    if name=='water3000':
        n=3000;h=archive(raws[files['matrix']]);v=archive(raws[files['inputs']])
        need(set(h)=={'data','indices','indptr','format','shape'},'Original CSR archive')
        need(h['format'].item()==b'csr' and h['shape'].tolist()==[n,n],'Original CSR shape')
        data,cols,ptr=h['data'],h['indices'],h['indptr'];csr_check(data,cols,ptr,n)
        need(len(data)==1259670,'Water matrix nonzero count')
        chi,b=v['chi'],v['B'];same(b,v['w'],'Fixed B equals w')
        p,inv=f['permutation_new_to_old'],f['permutation_old_to_new'];permutation(p,inv,n)
        arr(f['csr_values'],(1000,1327),'<f4','fixture values')
        arr(f['csr_columns_global'],(1000,1327),'<u2','fixture columns')
        arr(f['csr_rowptr'],(1000,4),'<u4','fixture row pointers')
        used=0
        for i in range(n):
            owner,lane=divmod(i,3);rp=f['csr_rowptr'][owner]
            need(rp[0]==0 and np.all(rp[1:]>=rp[:-1]) and rp[-1]<=1327,'Fixture row bounds')
            start,end=map(int,rp[lane:lane+2]);used+=end-start
            old=int(p[i]);a,z=map(int,ptr[old:old+2]);js=inv[cols[a:z]];order=np.argsort(js)
            same(f['csr_columns_global'][owner,start:end],js[order].astype('<u2'),'Full mapped column identity')
            same(f['csr_values'][owner,start:end],data[a:z][order],'Full mapped value identity')
        need(used==len(data),'Every water nonzero reconstructed')
        reference=ref['q_reference'];kkt=ref['kkt_reference']
        arr(kkt,(n+1,),'<f8','KKT reference');same(reference,kkt[:n],'KKT charges agree')
        multiplier=float(kkt[-1]);matrix_id=identity(raws[files['matrix']])['sha256']
    else:
        need(name=='cho105','Known fixed problem');n=105
        H=arr(ref['H32'],(n,n),'<f4','CHO original operator')
        same(H,H.T.copy(),'Symmetric represented CHO operator')
        reconstructed=np.zeros((n,n),dtype='<f4');seen=np.zeros((n,n),dtype=bool)
        for y in range(7):
            for x in range(5):
                a={k:v[y,x] for k,v in f.items()}
                nnz,nc,nr=[int(a[k][0]) for k in ('local_nnz','local_nnz_cols','local_nnz_rows')]
                need(0<nnz<=294 and 0<nc<=21 and 0<nr<=15,'CHO CSC extents')
                cursor=0
                for k in range(nc):
                    col,start,length=[int(a[key][k]) for key in ('mat_col_idx_buf','mat_col_loc_buf','mat_col_len_buf')]
                    need(0<=col<21 and start==cursor and 0<length<=nr and start+length<=nnz,'CHO CSC column bounds')
                    for pos in range(start,start+length):
                        compressed=int(a['mat_rows_buf'][pos]);need(compressed<nr,'Compressed row')
                        row=int(a['y_rows_init_buf'][compressed]);need(row<15,'Physical row')
                        i,j=15*y+row,21*x+col
                        need(not seen[i,j] and a['mat_vals_buf'][pos]!=0,'Unique represented CHO nonzero')
                        seen[i,j]=True;reconstructed[i,j]=a['mat_vals_buf'][pos]
                    cursor+=length
                need(cursor==nnz,'All CSC entries consumed')
        need(seen.sum()==4239,'CHO nonzero count');same(reconstructed,H,'Full original CHO fixture identity')
        rows,cols=np.nonzero(H);data=H[rows,cols].copy()
        ptr=np.r_[0,np.cumsum(np.bincount(rows,minlength=n))];csr_check(data,cols,ptr,n)
        chi,b=ref['chi32'],ref['B32'];reference=ref['q_reference'];multiplier=float(ref['multiplier'][0])
        p=inv=np.arange(n,dtype='<i8');matrix_id=hashlib.sha256(H.tobytes()).hexdigest()
    arr(chi,(n,),'<f4','chi');arr(b,(n,),'<f4','Jacobi inverse');arr(reference,(n,),'<f8','reference')
    diagonal=[]
    for i in range(n):
        start,end=map(int,ptr[i:i+2]);pos=int(np.searchsorted(cols[start:end],i))
        need(pos<end-start and int(cols[start+pos])==i,'Represented diagonal present')
        diagonal.append(data[start+pos])
    diagonal=np.asarray(diagonal,dtype='<f4')
    same(b,np.divide(np.float32(1),diagonal,dtype=np.float32),'Frozen reciprocal diagonal')
    need(np.all(b>0),'Positive Jacobi entries')
    problem=dict(n=n,data=data,cols=cols,ptr=ptr,chi=chi,b=b,reference=reference,p=p,inverse=inv,
                 fixture=f,matrix_identity=matrix_id)
    refcheck=endpoint(problem,reference)
    kkt=h_product(problem,reference)+chi.astype('<f8')+multiplier
    need(refcheck['true_projected_relative_residual']<=1e-11 and
         refcheck['scaled_neutrality']<=1e-11 and np.max(np.abs(kkt))<=1e-10,'Saved reference KKT and neutrality')
    problem['reference_check']=dict(projected_residual=refcheck['true_projected_relative_residual'],
                                   scaled_neutrality=refcheck['scaled_neutrality'],kkt_max_abs=float(np.max(np.abs(kkt))))
    return problem


def decode(pair,row,width,height,extent,kind):
    need(set(pair)=={'wire_u32','values'},'Raw wire/value pair')
    wire=arr(pair['wire_u32'],(width*height*extent,),'<u4','wire')
    out=wire.reshape(height,width,extent,order='F').copy()
    if kind=='u2':out=(out&np.uint32(65535)).astype('<u2')
    same(out,pair['values'],'Column-major raw wire decoding')
    need(all(row[k]==v for k,v in dict(extent=extent,kind=kind,width=width,height=height,x=0,y=0).items()),
         'Fixed wire geometry')
    return out.reshape(width*height,extent)


def ledger(status,scalars,abi):
    need(np.all(status==status[-1]),'All-owner terminal status consensus')
    root=status[-1]
    for k,v in {0:1,1:0,2:101,6:1,7:0,13:1,14:1,15:0,21:0,22:1,23:abi}.items():
        need(int(root[k])==v,'Accepted nonzero terminal status field '+str(k))
    K,C,H,S,D,Q=map(int,root[[5,9,3,8,19,20]])
    need(1<=K<=200 and (K+15)//16<=C<=K and H==K+C<=400,'Method counter bounds')
    need(int(root[4])==H and int(root[10])==C-1 and int(root[11])==K and int(root[12])==C and
         int(root[17])==K and int(root[18])==S,'Method ledger identities')
    need(S==11*K+9*C+5 and Q==1+K+C and 9*K+4*C+2<=D<=9*K+5*C+2,'Reduction and scalar ledger')
    trigger=int(root[16])
    need(0<trigger<8 and bool(trigger&1)==(K%16==0) and bool(trigger&4)==(K==200),
         'Periodic and iteration-cap trigger bits')
    need(K==200 or bool(trigger&3),'Periodic or recursive checkpoint')
    need(np.all(scalars==scalars[-1]),'Online scalar consensus')
    s=scalars[-1].copy().view('<f4')
    need(np.isfinite(s).all() and s[0]>0 and s[1]>0 and s[2]>0 and s[4]>=0 and s[7]>=0,'Scalar domains')
    need(s[4]<=np.float32(5e-7) and s[7]<=np.float32(2**-24),'Unchanged online gates')
    return dict(updates=K,checkpoints=C,H_products=H,restarts=C-1,pilot_SUMs=S,
                online_residual=float(s[4]),online_neutrality=float(s[7]))


def root_cycles(words):
    need(words.shape[1]==6 and not np.any(words[:-1]),'Root-only timestamp ownership')
    need(np.all(words<=65535),'Raw low16 clock words')
    a,b=[sum(int(v[j])<<(16*j) for j in range(3)) for v in words[-1].reshape(2,3)]
    span=(b-a)%(1<<48)
    need(0<span<(1<<40),'Positive bounded common-root modular clock')
    return span


def evaluate_case(case,problem,raws):
    prefix=case['prefix'];audit=strict_json(raws[case['audit']])
    meta=strict_json(raws[prefix+'capture.json']);session=strict_json(raws[prefix+'result.json'])
    for key,path in [('session_metadata','capture.json'),('session_result','result.json')]:
        need(identity(raws[prefix+path])==audit[key],'Saved audit binds session '+key)
    need(meta['result']==session,'Saved session join')
    need(session['error'] is None and session['stop_error'] is None and session['sdk_stop_returned'] is True
         and session['readback_complete'] is True and session['automatic_retry'] is False,'Completed single session')
    for name in ('constructors','loads','runs','h2d','launches','stops'):
        need(session['counters'][name]==1,'One session operation '+name)
    need(session['compiler_invocations']==session['expected_output_h2d']==session['matrix_h2d']==0,'No hidden upload/compiler')
    need(identity(raws[prefix+'capture.npz'])=={k:session['capture'][k] for k in ('bytes','sha256')},'Aggregate bound to session')
    cap=archive(raws[prefix+'capture.npz']);raw={}
    for key,(extent,kind) in KEYS.items():
        rows=[x for x in meta['records'] if x['key']=='final_'+key]
        need(len(rows)==1,'Unique selected raw transfer')
        row=rows[0];need(row['complete'] is True and row['path']=='raw/final_'+key+'.npz','Complete canonical transfer')
        data=raws[case['raw'][key]]
        need(identity(data)=={k:row[k] for k in ('bytes','sha256')},'Raw file bound to capture record')
        raw[key]=decode(archive(data),row,case['width'],case['height'],extent,kind)
        same(raw[key],cap['final_'+key].reshape(raw[key].shape),'Wire joins aggregate')
    n=problem['n'];p=problem['p']
    expected=np.concatenate((problem['chi'][p].reshape(-1,3),problem['b'][p].reshape(-1,3)),axis=1).view('<u4')
    same(raw['pilot_input_bits'],expected,'Original fixed chi and B echo')
    same(cap['prepared_pilot_input_bits'].reshape(-1,6),expected,'Prepared cold inputs')
    initial_fields=('pilot_status',) if case['problem']=='water3000' else ('pilot_status','pilot_vectors','pilot_scalars')
    for key in initial_fields:
        need(not np.any(cap['initial_'+key]),'Cold initial '+key)
    if case['problem']=='cho105':
        for key,a in problem['fixture'].items():
            expected=a.view('<u4') if a.dtype==np.dtype('<f4') else a
            for stage in ('initial','final'):
                same(cap[stage+'_'+key],expected,'Aggregate full CHO matrix '+stage+' '+key)
    counter=ledger(raw['pilot_status'],raw['pilot_scalars'],case['abi'])
    q_mapped=raw['pilot_vectors'][:,:3].copy().view('<f4').reshape(n)
    need(np.isfinite(q_mapped).all(),'Finite returned charges')
    q=q_mapped[problem['inverse']].astype('<f8')
    result=endpoint(problem,q)
    need(result['endpoint_joint_pass'],'Offline fixed endpoint gates')
    old=audit['numerical'] if case['problem']=='water3000' else audit
    need(old['online_and_independent_endpoint_pass'] is True,'Saved broader numerical audit accepted')
    for k,v in result.items():
        if isinstance(v,bool):need(old['endpoint'][k] is v,'Saved endpoint gate agrees')
        else:need(math.isclose(v,old['endpoint'][k],rel_tol=1e-7,abs_tol=5e-14),'Independent recomputation agrees '+k)
    cycles=root_cycles(raw['root_time'])
    old_cycles=(old['terminal']['whole_solve_clock']['cycles'] if case['problem']=='water3000'
                else old['terminal']['clocks']['root_time']['cycles'])
    need(cycles==old_cycles,'Raw cycles agree with saved audit')
    for key in ('updates','checkpoints','H_products','pilot_SUMs'):
        need(counter[key]==old['terminal'][key],'Raw method counts agree '+key)
    return dict(id=case['id'],problem=case['problem'],problem_identity=problem['matrix_identity'],
                accepted=True,endpoint=result,cycles=cycles,unit='simulator_cycles',timing_scope=SCOPE,
                gates=GATES,terminal=counter,raw_transfers_decoded=5,
                initial_aggregate_fields_checked=list(initial_fields),
                initial_charge_vector_readback=case['problem']=='cho105',
                all_raw_transfers_reaudited=False,full_native_custody_reaudited=False,
                full_trajectory_replayed=False,hardware_execution=False)


def compare(baseline,candidate):
    need(baseline['accepted'] is True and candidate['accepted'] is True,'Only accepted solution denominator')
    for record in (baseline,candidate):
        e=record['endpoint']
        need(record['gates']==GATES and e['endpoint_joint_pass'] is True and
             0<=e['true_projected_relative_residual']<=GATES['residual'] and
             0<=e['charge_max_abs_error']<=GATES['charge_max_abs'] and
             0<=e['scaled_neutrality']<=GATES['neutrality'],'Fixed accepted endpoint comparison')
    for k in ('problem','problem_identity','unit','timing_scope','gates'):
        need(baseline[k]==candidate[k],'Comparable '+k)
    need(baseline['unit']=='simulator_cycles' and baseline['timing_scope']==SCOPE,'Exact allowed measurement unit and bracket')
    a,b=baseline['cycles'],candidate['cycles']
    need(type(a) is int and type(b) is int and a>0 and b>0,'Positive integer cycle denominator')
    return dict(baseline=baseline['id'],candidate=candidate['id'],cycles_saved=a-b,
                cycle_saving_percent=100*(a-b)/a,ratio=a/b,
                causal_speedup_established=False,matched_contemporaneous_repetitions=False)


def verify(root,manifest_sha):
    root=root.resolve();manifest_raw=read(root/'MANIFEST.json')
    need(isinstance(manifest_sha,str) and len(manifest_sha)==64 and identity(manifest_raw)['sha256']==manifest_sha,
         'Explicit external manifest SHA256 anchor')
    m=strict_json(manifest_raw)
    need(m['schema']==SCHEMA and m['full_research_archive'] is False,'Known subset schema')
    cases=m['cases'];need(len(cases)==len(SPECS) and {c['id'] for c in cases}==set(SPECS),'Exactly seven fixed cases')
    for c in cases:need(tuple(c[k] for k in ('problem','abi','width','height'))==SPECS[c['id']],'Fixed case geometry')
    need(len(m['files'])<=100 and sum(x['bytes'] for x in m['files'].values())<=24*1024**2,'Bounded evidence inventory')
    raws={}
    for path,record in m['files'].items():
        raw=read(confined(root,path));need(identity(raw)=={k:record[k] for k in ('bytes','sha256')},'Manifest identity '+path)
        raws[path]=raw
    need(set(m['problems'])=={'water3000','cho105'},'Fixed problem set')
    problems={name:load_problem(name,files,raws) for name,files in m['problems'].items()}
    results={c['id']:evaluate_case(c,problems[c['problem']],raws) for c in cases}
    comparisons={
        'selective_vs_ordinary':compare(results['ordinary_abi32'],results['selective_abi30_first']),
        'selective_vs_best_accurate':compare(results['accurate_abi29'],results['selective_abi30_first']),
        'ordinary_vs_best_accurate':compare(results['accurate_abi29'],results['ordinary_abi32'])}
    for arm in ('selective','accurate'):
        a,b=[results[arm+'_abi30_'+suffix] for suffix in ('first','repeat')]
        need(a['cycles']==b['cycles'] and a['endpoint']==b['endpoint'],'Saved repeat reproduces endpoint and cycles')
    saved=strict_json(raws['records/saved-comparison.json'])
    for name,old in [('selective_vs_ordinary','selective_vs_ordinary'),
                     ('selective_vs_best_accurate','selective_vs_best_preserved_accurate'),
                     ('ordinary_vs_best_accurate','ordinary_vs_best_preserved_accurate')]:
        need(comparisons[name]['cycles_saved']==saved[old]['cycles_saved'] and
             math.isclose(comparisons[name]['cycle_saving_percent'],saved[old]['cycle_saving_percent'],abs_tol=1e-12),
             'Saved comparison arithmetic agrees')
    return dict(status='PASS_COMPACT_RAW_ENDPOINT_RECOMPUTATION',manifest_sha256=manifest_sha,
                cases=results,comparisons=comparisons,
                reference_checks={k:v['reference_check'] for k,v in problems.items()},
                integrity_files_checked=len(raws),selected_raw_transfers_decoded=5*len(cases),
                original_operator_reconstruction='All initialized represented entries for both problems',
                full_research_archive=False,full_native_custody_reaudited=False,
                saved_custody_records='Included for traceability, not newly reaudited',
                first_last_H_product_replay=False,division_sqrt_certification=False,
                full_trajectory_replay=False,water_full_runtime_matrix_readback=False,
                full_size_speedup_established=False,publication_claim=False,
                implementation_independence='New reader code; same author and frozen source data, not external review',
                reference_recomputed=False,reference_kkt_rechecked=True,
                environment=dict(python=platform.python_version(),numpy=np.__version__,platform=platform.platform()))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--bundle',type=Path,default=Path(__file__).resolve().parent)
    p.add_argument('--manifest-sha256',required=True)
    p.add_argument('--output',type=Path)
    args=p.parse_args()
    if args.output is not None:need(not args.output.exists(),'Fresh no-clobber output')
    started=time.monotonic()
    try:
        result=verify(args.bundle,args.manifest_sha256);code=0
    except Exception as exc:
        result=dict(status='FAIL_COMPACT_READER',error=repr(exc),publication_claim=False);code=2
    result['reader_wall_seconds_not_performance']=time.monotonic()-started
    payload=json.dumps(result,indent=2,sort_keys=True,allow_nan=False)
    if args.output is not None:
        with args.output.open('x',encoding='utf8') as f:f.write(payload+'\n')
    print(payload)
    return code


if __name__=='__main__':raise SystemExit(main())
