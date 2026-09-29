"""Independent saved-trace/traffic audit; no new iterative trajectory or METIS call."""
from pathlib import Path
import argparse,hashlib,json,math
import numpy as np
from scipy import sparse

HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;WORKSPACE=ROOT.parents[1]
CASES=('jacobi','identity_r3','atom_morton_r3','strength_greedy_r3')
SOURCE=WORKSPACE/'water3000_source_qualification_20260909/v1'
H_SHA='7b1213b781b8ae0104948ae60b1c346088d5784c0260fbe31eff9a113c945236'
V_SHA='48498d4f7561b66f2e0107462cf8651713596ee759e1ba06dfdfc9bdf2096e49'
REF_SHA='2752b5f70a18ee55aeed15096abf47f8050326cdc5d1a8b8e561f7207c8093ed'
CORE_SHA='b6b1045b814cc94ba8f29324f4dbda71074e6a2087e8c02bd836c2d0141897cf'
PLACE_SHA='91dae9a491bf0ccd533896180c1947b4a3fdd9c7dfd45e8fafd0b0b5877adde5'
CONTROL={'identity_r3':'45233defad7f944cb2e2fe55ed24937a7a24cb0d2468ab57402476751da802da',
 'atom_morton_r3':'026f28091f29d97c64933b5b98fbacb539f952da1135a5565a5f40a211a4273b',
 'strength_greedy_r3':'e254fafed5e2f8e1f6225f2ac1d1ccfda4d1ff48ffc2b107193fa1d9324ec86b'}
REDUCTIONS=('sum_initial_projection','norm_rhs','sum_constraint_setup','sum_constraint_action',
 'dot_rho','dot_pHp_diagnostic','dot_pnorm_diagnostic','sum_operator_projection','dot_pPHp',
 'norm_recursive','sum_certificate_projection','norm_certificate','sum_neutrality','max_charge_error')
COUNTERS=('H_krylov','H_certificate','B_setup_actions','B_recurrence_actions','C_actions','completed_updates',
 'q_axpy','r_axpy','p_axpy','C_axpy','projection_vector_subtractions','scalar_alpha_divisions','scalar_beta_divisions',
 'scalar_constraint_divisions','attempts','q_reprojections','r_reprojections','p_reprojections','residual_replacements')+REDUCTIONS

def require(ok,message):
    if not bool(ok):raise ValueError(message)
def sha(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for b in iter(lambda:f.read(1048576),b''):h.update(b)
    return h.hexdigest()
def read(path):return json.loads(Path(path).read_bytes())
def arrays(path):
    with np.load(path,allow_pickle=False) as z:return {k:z[k].copy() for k in z.files}
def same(a,b,what):require(np.array_equal(a,b),what)
def near(a,b,what):
    a=np.asarray(a);b=np.asarray(b)
    require(a.shape==b.shape and np.isfinite(a).all() and np.isfinite(b).all(),what+' shape/finite')
    # Floating verification only; custody independently authenticates exact bits.
    require(np.all(np.abs(a-b)<=3e-12*np.maximum(1.,np.maximum(np.abs(a),np.abs(b)))),what+' arithmetic')
def project(x):return x-math.fsum(x)/len(x)
def counts(c):return dict(c,H_total=c['H_krylov']+c['H_certificate'],logical_scalar_reductions=sum(c[k] for k in REDUCTIONS),B_total_actions=c['B_setup_actions']+c['B_recurrence_actions'])
def inc(c,*keys):
    for key in keys:c[key]+=1
def metrics(h,chi,q,qref,denom):
    grad=h@q+chi;stationarity=project(grad)
    return dict(true_eta=float(np.linalg.norm(stationarity)/denom),charge_error_max=float(np.max(np.abs(q-qref))),neutrality_abs=abs(math.fsum(q))),grad,stationarity
def gates(m,eta):return m['true_eta']<=eta and m['charge_error_max']<=eta and m['neutrality_abs']<=1e-10

def canonical_groups(groups,n):
    require(groups.dtype.kind in 'iu' and groups.shape==(n//3,3),'Three-row membership ABI')
    same(np.sort(groups.ravel()),np.arange(n),'Membership exact cover')
    return np.sort(groups,axis=1)

def independent_place(groups,pos,cell,origin,width,height):
    g=canonical_groups(groups,len(pos));L=np.diag(cell)
    same(cell,np.diag(L),'Orthorhombic cell');require(np.all(L>0),'Positive lengths')
    keys=[];centers=[];qs=[]
    for rows in g:
        points=pos[rows]-origin;delta=points-points[0]
        delta-=L*np.rint(delta/L);center=np.mod(np.mean(points[0]+delta,axis=0),L)
        center=np.where(center==L,0.,center);q=np.floor(center/L*1024).astype(np.int64)
        require(np.all((q>=0)&(q<1024)),'Centroid quantization');key=0
        for axis in range(3):
            for bit in range(10):key|=((int(q[axis])>>bit)&1)<<(3*bit+axis)
        keys.append(key);centers.append(center);qs.append(q)
    order=np.array(sorted(range(len(g)),key=lambda i:(keys[i],int(g[i,0]))),dtype=np.int64)
    require(len(g)==width*height,'Owner rectangle')
    return g[order],dict(group_order=order,centroid=np.array(centers)[order],morton_key=np.array(keys,dtype=np.uint64)[order],quantized_centroid=np.array(qs,dtype=np.uint64)[order])

def independent_traffic(h,groups,width,height):
    n=h.shape[0];P=len(groups);F=2*(P-1).bit_length();owner=np.empty(n,dtype=np.int64)
    for o,rows in enumerate(groups):owner[rows]=o
    se=np.zeros((P,F),dtype=np.int64);re=se.copy();sp=se.copy();rp=se.copy();out=[set() for _ in range(P)];outvals=np.zeros(P,dtype=np.int64)
    rows_result=[];halos=[]
    for o,rows in enumerate(groups):
        nnz=local=0;halo=set()
        for row in rows:
            for col in h.indices[h.indptr[row]:h.indptr[row+1]]:
                nnz+=1
                if owner[col]==o:local+=1
                else:halo.add(int(col))
        halo=sorted(halo);halos.append(halo);peers={}
        for col in halo:peers.setdefault(int(owner[col]),[]).append(col)
        hops=0
        for source,cols in peers.items():
            delta=source^o;bit=(delta&-delta).bit_length()-1;phase=2*bit+((source>>bit)&1);count=len(cols)
            require(1<=count<=3,'Three-row peer packet');se[source,phase]+=count;re[o,phase]+=count;sp[source,phase]+=1;rp[o,phase]+=1
            out[source].add(o);outvals[source]+=count;hops+=count*(abs(source%width-o%width)+abs(source//width-o//width))
        matrix=4*nnz+4*((2*nnz+3)//4)+16
        rows_result.append(dict(owner=o,rows=list(map(int,rows)),total_nnz=nnz,local_nnz=local,remote_nnz=nnz-local,
          halo_inputs=len(halo),source_peers=len(peers),unicast_scalar_word_hops=hops,csr_matrix_bytes=matrix,
          fp32_dense_triangular_factor_bytes=24,partial_matrix_two_rhs_halo_factor_bytes=matrix+8*len(halo)+24))
    for o,r in enumerate(rows_result):r.update(outbound_deliveries=int(outvals[o]),outbound_peers=len(out[o]))
    require(sum(map(len,halos))==int(outvals.sum())==int(se.sum())==int(re.sum()),'Halo conservation')
    same(sp.sum(axis=0),rp.sum(axis=0),'Packet conservation');require(not np.any((sp>0)&(rp>0)),'Disjoint phase roles')
    a=dict(owner_by_original_row=owner,groups_original_rows=groups,halo_offsets=np.r_[np.int64(0),np.cumsum([len(x) for x in halos],dtype=np.int64)],
      halo_original_columns=np.array([c for hlist in halos for c in hlist],dtype=np.int64),phase_send_entries=se,phase_receive_entries=re,phase_send_packets=sp,phase_receive_packets=rp)
    return rows_result,a

def check_traffic(report,actual,expected_rows,expected_arrays,case):
    require(report['per_owner']==expected_rows,'All independently counted per-owner fields')
    for key,value in expected_arrays.items():same(actual[key],value,'Traffic array '+key)
    s=report['summary'];P=len(expected_rows);F=expected_arrays['phase_send_entries'].shape[1]
    direct=dict(owners=P,rows=3*P,phases=F,total_nnz=sum(r['total_nnz'] for r in expected_rows),local_nnz=sum(r['local_nnz'] for r in expected_rows),
      remote_nnz=sum(r['remote_nnz'] for r in expected_rows),aggregate_unique_halo=sum(r['halo_inputs'] for r in expected_rows),
      aggregate_outbound_deliveries=sum(r['outbound_deliveries'] for r in expected_rows),aggregate_peer_packets=int(expected_arrays['phase_send_packets'].sum()),
      unicast_scalar_word_hops=sum(r['unicast_scalar_word_hops'] for r in expected_rows))
    for key,value in direct.items():require(s[key]==value,'Traffic summary '+key)
    for key in ('total_nnz','local_nnz','remote_nnz','halo_inputs','source_peers','outbound_deliveries','outbound_peers','csr_matrix_bytes','partial_matrix_two_rhs_halo_factor_bytes'):
        vals=np.array([r[key] for r in expected_rows]);require(s['maximum_'+key]==int(vals.max()),'Maximum '+key)
        require(s['owners_at_maximum_'+key]==np.flatnonzero(vals==vals.max()).tolist(),'Max owners '+key)
    phase=[]
    for j in range(F):
        se=expected_arrays['phase_send_entries'][:,j];re=expected_arrays['phase_receive_entries'][:,j];sp=expected_arrays['phase_send_packets'][:,j];rp=expected_arrays['phase_receive_packets'][:,j]
        phase.append(dict(phase=j,scalar_deliveries=int(se.sum()),packets=int(sp.sum()),max_owner_send_entries=int(se.max()),max_owner_receive_entries=int(re.max()),max_owner_send_packets=int(sp.max()),max_owner_receive_packets=int(rp.max())))
    require(s['phase_totals']==phase,'All per-phase peaks and totals')
    for key in ('compiled_code_bytes','stack_bytes','full_resident_bytes','device_fit'):require(s[key] is None,'Unresolved storage '+key)
    require(s['active_preconditioner_factor_bytes_per_owner']==(12 if case=='jacobi' else 24),'Active factor label')
    return direct

def base_action(h,groups,v,jacobi):
    if jacobi:return v/h.diagonal()
    out=np.empty_like(v)
    for rows in groups:out[rows]=np.linalg.solve(h[rows][:,rows].toarray(),v[rows])
    return out

def audit_trace(casepath,h,chi,qref,groups,case,result):
    n=len(chi);denom=float(np.linalg.norm(project(chi)));jacobi=case=='jacobi';counter={k:0 for k in COUNTERS}
    checkpoints=result['checkpoints'];require(checkpoints[0]['name']=='initial','Initial checkpoint')
    require(result['status'] in ('PASS_TIGHT_JOINT_GATE','CAP_WITHOUT_TIGHT_GATE'),'Completed saved trajectory status')
    expected_names=['initial']+[f'attempt-{i:04d}' for i in range(1,result['counts']['completed_updates']+1)]
    require([x['name'] for x in checkpoints]==expected_names,'Continuous completed trace inventory')
    raw=[]
    for item in checkpoints:
        npz=casepath/item['npz'];jp=casepath/item['json'];require(sha(npz)==item['npz_sha256'] and sha(jp)==item['json_sha256'],'Trace custody')
        record=read(jp);require(record['arrays_sha256']==sha(npz),'Trace JSON binds arrays');raw.append((arrays(npz),record))
    factor=arrays(casepath/'preconditioner.npz');require(sha(casepath/'preconditioner.npz')==result['preconditioner_sha256'],'Factor custody')
    same(factor['groups'],groups,'Factor groups');same(factor['diagonal'],h.diagonal(),'Factor source diagonal')
    if not jacobi:
        lower=factor['cholesky_lower'];require(lower.shape==(len(groups),3,3),'Factor shape')
        for i,g in enumerate(groups):
            same(lower[i],np.tril(lower[i]),'Lower triangular factor');require(np.all(np.diag(lower[i])>0),'Positive factor diagonal')
            near(lower[i]@lower[i].T,h[g][:,g].toarray(),'Independent factor reconstruction')
    # An independent batched inverse of source-derived 3x3 blocks is used only
    # as an audit witness. Never factor or invert the full source matrix here.
    inverse=None if jacobi else np.linalg.inv(np.array([h[g][:,g].toarray() for g in groups]))
    def base(v):
        if jacobi:return v/h.diagonal()
        out=np.empty_like(v);out[groups]=np.einsum('bij,bj->bi',inverse,v[groups]);return out
    w=base(np.ones(n));d=math.fsum(w)
    def constrained(r):
        br=base(r);return br-w*(math.fsum(br)/d)
    initial,ir=raw[0];same(initial['q'],np.zeros(n),'Neutral zero start');same(initial['r'],-project(chi),'Initial projected RHS')
    near(initial['constraint_w'],w,'B1');near(initial['constraint_d'],d,'Constraint denominator');same(initial['projected_chi'],project(chi),'Initial Pchi')
    near(initial['z'],constrained(initial['r']),'Initial constrained action');near(initial['rho'],np.dot(initial['r'],initial['z']),'Initial rho');same(initial['p'],initial['z'],'Initial direction')
    near(ir['denominator'],denom,'Initial fixed certificate scale')
    initial_metrics=dict(true_eta=1.,charge_error_max=float(np.max(np.abs(qref))),neutrality_abs=0.)
    for key in initial_metrics:near(ir['metrics'][key],initial_metrics[key],'Initial metric '+key)
    inc(counter,'sum_initial_projection','projection_vector_subtractions','norm_rhs','B_setup_actions','sum_constraint_setup','norm_certificate','sum_neutrality','max_charge_error')
    def count_c():inc(counter,'B_recurrence_actions','C_actions','sum_constraint_action','scalar_constraint_divisions','C_axpy','dot_rho')
    count_c();require(ir['counts']==counts(counter),'Initial complete count ledger')
    expected_q=initial['q'];expected_r=initial['r'];expected_p=initial['p'];expected_z=initial['z'];expected_rho=float(initial['rho']);milestones={'primary':None,'sensitivity':None}
    for step,(a,r) in enumerate(raw[1:],1):
        require(r['attempt']==step and r['status']=='COMPLETED_UPDATE','Completed ordered step')
        same(a['q_before'],expected_q,'Continuous q');same(a['r_before'],expected_r,'Continuous r');same(a['p'],expected_p,'Continuous p');same(a['z'],expected_z,'Continuous z');near(a['rho'],expected_rho,'Continuous rho')
        hp=h@a['p'];near(a['Hp'],hp,'Canonical Hp');php=float(np.dot(a['p'],hp));pp=float(np.dot(a['p'],a['p']));near(r['pHp'],php,'pHp');near(r['p_norm2'],pp,'p norm')
        v=project(hp);near(a['PHp'],v,'Projected operator');curv=float(np.dot(a['p'],v));near(r['pPHp'],curv,'pPHp');require(php>0 and curv>0 and pp>0 and expected_rho>0,'Positive encountered curvature')
        near(r['alpha'],expected_rho/curv,'Alpha');same(a['q_after'],a['q_before']+r['alpha']*a['p'],'q update bits');same(a['r_after'],a['r_before']-r['alpha']*a['PHp'],'r update bits')
        near(r['recursive_eta'],np.linalg.norm(a['r_after'])/denom,'Recursive eta')
        m,grad,sta=metrics(h,chi,a['q_after'],qref,denom);near(a['true_gradient'],grad,'True source gradient');near(a['true_stationarity'],sta,'True source stationarity')
        for key in m:near(r['metrics'][key],m[key],'Certificate '+key)
        inc(counter,'attempts','H_krylov','dot_pnorm_diagnostic','dot_pHp_diagnostic','sum_operator_projection','projection_vector_subtractions','dot_pPHp','scalar_alpha_divisions','q_axpy','r_axpy','completed_updates','norm_recursive','H_certificate','sum_certificate_projection','projection_vector_subtractions','norm_certificate','sum_neutrality','max_charge_error')
        for name,threshold in (('primary',1e-6),('sensitivity',1e-8)):
            if milestones[name] is None and gates(m,threshold):milestones[name]=dict(iteration=step,metrics=m.copy(),counts=counts(counter))
        terminal=step==len(raw)-1
        if not terminal:
            require(not gates(m,1e-8),'Trajectory continued after first tight joint gate')
            near(a['z_next'],constrained(a['r_after']),'Constrained action');newrho=float(np.dot(a['r_after'],a['z_next']));near(r['rho_next'],newrho,'Next rho');near(r['beta'],newrho/expected_rho,'Beta')
            require(newrho>0,'Positive next rho');same(a['p_next'],a['z_next']+r['beta']*a['p'],'p update bits')
            count_c();inc(counter,'scalar_beta_divisions','p_axpy');expected_p=a['p_next'];expected_z=a['z_next'];expected_rho=r['rho_next']
        else:require('beta' not in r and 'p_next' not in a and 'z_next' not in a,'No unneeded terminal recurrence')
        require(r['counts']==counts(counter),'Complete per-step logical count ledger')
        expected_q=a['q_after'];expected_r=a['r_after']
    require(result['counts']==counts(counter),'Final complete count ledger');require(result['last_attempt']==len(raw)-1,'Final attempted update')
    for name,expected in milestones.items():
        captured=result['milestones'][name]
        if expected is None:require(captured is None,'Unreached milestone')
        else:
            require(captured['iteration']==expected['iteration'] and captured['counts']==expected['counts'],'First joint milestone and cost')
            for key in expected['metrics']:near(captured['metrics'][key],expected['metrics'][key],'Milestone metric')
    require((result['status']=='PASS_TIGHT_JOINT_GATE')==(milestones['sensitivity'] is not None),'Terminal gate status')
    if result['status']=='CAP_WITHOUT_TIGHT_GATE':require(len(raw)-1==500,'Strict cap')
    endpoint=arrays(casepath/'endpoint.npz');require(sha(casepath/'endpoint.npz')==result['endpoint_sha256'],'Endpoint custody')
    same(endpoint['q'],expected_q,'Endpoint matches last q');same(endpoint['q_error'],expected_q-qref,'Endpoint error')
    final,_,_=metrics(h,chi,expected_q,qref,denom)
    for key in final:near(result['final_metrics'][key],final[key],'Final true metric')
    require(result['global_spd_certificate'] is False and result['performance_result'] is None,'No unsupported numerical/device claims')
    require(result['extra_reference_H_in_case']==0,'No hidden case reference solve')
    require(set(p.name for p in (casepath/'trace').iterdir())=={f'{name}.{ext}' for name in expected_names for ext in ('json','npz')},'Complete trace file inventory')
    return dict(case_id=case,status=result['status'],updates=len(raw)-1,milestones=milestones,final_metrics=final,counts=counts(counter),audited_checkpoints=len(raw))

def audit(preparation,preparation_sha,batchpath,batch_sha):
    require(sha(preparation)==preparation_sha and sha(batchpath)==batch_sha,'Parent-sealed completed preparation/batch')
    prep=read(preparation);batch=read(batchpath);proot=preparation.parent;broot=batchpath.parent
    require(prep['schema']=='saved-control-accuracy-preparation-v1' and prep['status']=='PASS_PREPARATION_NO_SOLVES','Preparation contract')
    require(prep['standard_partition_comparison_complete'] is False and batch['standard_partition_comparison_complete'] is False,'Missing standard comparison retained')
    require(prep['maximum_saved_solver_seconds']==batch['maximum_saved_solver_seconds']==480,'Saved-only budget')
    require(tuple(c['case_id'] for c in prep['cases'])==CASES and tuple(c['case_id'] for c in batch['cases'])==CASES,'Exactly four fixed saved cases')
    require(batch['status']=='COMPLETE_FOUR_SAVED_CONTROL_SCREEN' and batch['unrun_case_ids']==[],'Complete four-case capture')
    require(batch['partition_cases']==prep['partition_cases'] and len(prep['partition_cases'])==6,'Adverse partition ledger retained')
    require([r['outcome'] for r in prep['partition_cases']]==['CARDINALITY_INELIGIBLE','CARDINALITY_INELIGIBLE','TIMEOUT_NO_RETURNED_MEMBERSHIP','UNRUN_AFTER_TIMEOUT','UNRUN_AFTER_TIMEOUT','UNRUN_AFTER_TIMEOUT'],'Exact adverse states')
    for path,digest in prep['source_inputs'].items():require(sha(path)==digest,'Preserved source/custody '+path)
    for name,digest in prep['scripts'].items():require(sha(ROOT/name)==digest,'Frozen executed script '+name)
    require(prep['scripts']['solver_core.py']==CORE_SHA and prep['scripts']['placement.py']==PLACE_SHA,'Unchanged reviewed numerical core/placement')
    for rel,pin in [('validation-v1/source_hessian_csr.npz',H_SHA),('validation-v1/source_vectors.npz',V_SHA),('reference-audit-v1/reference_vectors.npz',REF_SHA)]:require(sha(SOURCE/rel)==pin,'Original problem pin')
    h=sparse.load_npz(SOURCE/'validation-v1/source_hessian_csr.npz');v=arrays(SOURCE/'validation-v1/source_vectors.npz');ref=arrays(SOURCE/'reference-audit-v1/reference_vectors.npz')
    chi=v['raw_atom_values'][:,0];qref=ref['q_kkt'];require(h.shape==(3000,3000) and h.nnz==1259866,'Source extent')
    require(sha(proot/'groups.npz')==prep['groups_sha256'] and sha(proot/'problem.npz')==prep['problem_sha256'],'Prepared vectors/groups custody')
    memberships=arrays(proot/'groups.npz');problem=arrays(proot/'problem.npz');same(problem['chi'],chi,'Source chi');same(problem['q_reference'],qref,'Independent saved KKT reference')
    reports=[];elapsed=0.;spent=126.38024930197571
    for item,process,case in zip(prep['cases'],batch['cases'],CASES):
        source_name='identity_r3' if case=='jacobi' else case
        path=WORKSPACE/'water3000_memory_feasibility_20260909/v1/counts-v1'/(source_name+'.npz');require(sha(path)==CONTROL[source_name],'Saved group pin')
        original=canonical_groups(arrays(path)['permutation_original_row'].reshape(-1,3),3000)
        placed,geo=independent_place(original,v['raw_atom_values'][:,3:6],v['cell'],v['box_origin'],40,25)
        same(memberships[case],placed,'Independent common centroid placement')
        opath=proot/item['ownership_file'];tpath=proot/item['traffic_file'];require(sha(opath)==item['ownership_sha256'] and sha(tpath)==item['traffic_sha256'],'Ownership/traffic custody')
        own=arrays(opath);same(own['original_groups'],original,'Original group cover')
        for key,value in geo.items():near(own[key],value,'Placement field '+key) if key=='centroid' else same(own[key],value,'Placement field '+key)
        expected_rows,expected_arrays=independent_traffic(h,placed,40,25);traffic=check_traffic(read(tpath),own,expected_rows,expected_arrays,case)
        require(process['case_id']==case and process['returncode']==0 and process['result_accepted'] is True,'Accepted matching child')
        require(process['allowance_seconds']==min(120.,900-spent-elapsed,480-elapsed),'Preserved child allowance')
        require(0<=process['subprocess_wall_seconds']<=process['allowance_seconds']+2,'Bounded completed child')
        elapsed+=process['subprocess_wall_seconds'];casepath=broot/case;resultpath=casepath/'result.json'
        require(sha(resultpath)==process['result_sha256'],'Result custody');result=read(resultpath)
        require(result['case_id']==case and result['preparation_sha256']==preparation_sha and result['source_matrix_sha256']==H_SHA,'Result case/problem/preparation binding')
        require(0<=result['peak_sampled_rss_bytes']<=2*1024**3,'Case sampled RSS')
        intent=read(casepath/'intent.json');require(intent['scripts']==prep['scripts'] and intent['source_matrix_sha256']==H_SHA and intent['preparation_sha256']==preparation_sha,'Case intent source binding')
        r=audit_trace(casepath,h,chi,qref,placed,case,result);r['traffic']=traffic;r['child_wall_seconds']=process['subprocess_wall_seconds'];reports.append(r)
    ledger=batch['shared_budget'];require(ledger['partition_source_case_wall_seconds']==spent and ledger['local_solver_case_wall_seconds']==elapsed and ledger['remaining_seconds']==max(0.,900-spent-elapsed),'Shared ledger including all prior partition time')
    require(ledger['completed_case_ids']==list(CASES) and elapsed<=480+2,'Fixed case list and total bound')
    return dict(status='PASS_INDEPENDENT_FOUR_SAVED_CONTROL_AUDIT',cases=reports,standard_partition_comparison_complete=False,
      preparation_sha256=preparation_sha,batch_sha256=batch_sha,shared_budget=ledger,source_matrix_sha256=H_SHA,
      scope='Independent audit of stored CPU trajectories and source-derived ownership/traffic; no new iterative solve, partition or device work.',
      limitations=['One source frame and exact-three ownership only.','Same-H64 charge oracle is numerical, not chemical validation or deployable stopping.',
       'Ordinary conventional preconditioners; incomplete METIS comparison.','Certificate H products counted separately; logical reductions are not network collectives.',
       'Structural counts and partial storage do not establish device latency, fit or novelty.'])

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--capture-complete',required=True,action='store_true')
    p.add_argument('--preparation',type=Path,required=True);p.add_argument('--preparation-sha256',required=True)
    p.add_argument('--batch',type=Path,required=True);p.add_argument('--batch-sha256',required=True);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    args.output.mkdir();r={'status':'FAIL_INDEPENDENT_SAVED_CONTROL_AUDIT'}
    try:r.update(audit(args.preparation,args.preparation_sha256,args.batch,args.batch_sha256))
    except Exception as exc:r['error']=repr(exc)
    r['audit_sha256']=sha(Path(__file__))
    with (args.output/'result.json').open('x') as f:json.dump(r,f,indent=2,allow_nan=False)
    print(json.dumps(r,indent=2));return 0 if r['status'].startswith('PASS') else 2
if __name__=='__main__':raise SystemExit(main())
