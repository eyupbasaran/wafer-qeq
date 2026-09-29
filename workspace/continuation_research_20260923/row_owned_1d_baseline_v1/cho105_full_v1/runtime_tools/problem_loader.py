"""Inserted into each CHO native terminal auditor; no trajectory or SDK calls."""
def load_problem():
    """Exact represented CHO105 system and independent reference; identity order."""
    m,_,_=helpers()
    root=HERE.parents[1]/'fixture_tools/fixture-v1'
    raw_result=m.read(root/'result.json')
    need(m.digest(raw_result)=='2fb1f5ae1f3a5c3dc8a5207fd68a9241c018129c0842cabadfc0ec8e34b11f1d','Exact completed CHO preparation')
    record=m.json_load(raw_result)
    need(record['status']=='PASS_COMPLETE_CHO105_SOURCE_AND_REPRESENTED_REFERENCES','Qualified complete105 input/reference preparation')
    paths=dict(h32='solver-only/h32_csr.npz',chi='solver-only/solver-inputs.npz',permutation='solver-only/permutation.npz',reference='reference/represented-reference.npz')
    raw={}
    for name,path in paths.items():
        raw[name]=m.read(root/path);need(m.ident(raw[name])==record['outputs'][path],'Frozen complete CHO audit input '+name)
    h=sparse.load_npz(io.BytesIO(raw['h32']))
    need(h.shape==(105,105) and h.dtype==np.dtype('f4') and h.nnz==4239 and h.has_canonical_format and h.has_sorted_indices,'Complete canonical CHO H32')
    v=m.archive(raw['chi']);need(set(v)=={'chi','B','w'},'Input-only chi/B/w')
    for name in v:m.vector(v[name],(105,),'<f4',name)
    need(np.array_equal(v['B'].view('u4'),v['w'].view('u4')) and np.all(v['B']>0),'Positive exact B=w')
    perm=m.archive(raw['permutation']);need(set(perm)=={'new_to_old','old_to_new'},'Closed identity permutation')
    p,inverse=(m.vector(perm[name],(105,),'<i8',name) for name in ('new_to_old','old_to_new'))
    need(np.array_equal(p,np.arange(105)) and np.array_equal(inverse,p),'Only predetermined identity ordering')
    reference=m.archive(raw['reference']);qref=m.vector(reference['q_kkt'],(105,),'<f8','reference')
    multiplier=m.vector(reference['lambda_kkt'],(),'<f8','KKT multiplier')
    auxiliary=m.vector(reference['q_aux'],(105,),'<f8','Independent auxiliary charge')
    need(np.max(np.abs(qref-auxiliary))<=1e-10*max(1.0,float(np.max(np.abs(qref)))),'Independent KKT and auxiliary references agree')
    h64=h.astype('f8');chi=v['chi'].astype('f8')
    error=m.norm(np.append(h64@qref+chi+float(multiplier),math.fsum(map(float,qref))))/m.norm(chi)
    need(error<=1e-11 and abs(math.fsum(map(float,qref)))<=1e-10,'Independent represented KKT replay')
    raw['reference_audit']=raw_result
    matrix_raw=m.read(MATRIX);need(m.digest(matrix_raw)==MATRIX_SHA,'Frozen CHO CSR initializer archive')
    a=m.archive(matrix_raw);need(set(a)=={'csr_values','csr_columns','csr_rowptr'},'Three matrix arrays')
    need(a['csr_values'].shape==(35,196) and a['csr_values'].dtype==np.dtype('f4')
        and a['csr_columns'].shape==(35,196) and a['csr_columns'].dtype==np.dtype('u2')
        and a['csr_rowptr'].shape==(35,4) and a['csr_rowptr'].dtype==np.dtype('u4'),'Exact CHO row-owned ABI')
    data=[];indices=[];ptr=[0]
    for owner in range(35):
        rp=a['csr_rowptr'][owner];end=int(rp[-1]);need(rp[0]==0 and np.all(rp[1:]>=rp[:-1]) and end<=196,'Bounded complete row pointers')
        need(np.all(a['csr_values'][owner,end:].view('u4')==0) and np.all(a['csr_columns'][owner,end:]==0),'Zero inactive padding')
        for row in range(3):
            lo,hi=map(int,rp[row:row+2]);cols=a['csr_columns'][owner,lo:hi]
            need(np.all(cols<105) and np.all(cols[1:]>cols[:-1]),'Canonical complete row columns')
            data.extend(a['csr_values'][owner,lo:hi]);indices.extend(cols);ptr.append(len(data))
    need(np.array_equal(np.asarray(data,dtype='f4').view('u4'),h.data.view('u4'))
        and np.array_equal(indices,h.indices) and np.array_equal(ptr,h.indptr),'All4239 coefficient bits and identity coordinates')
    prefix=dict(csr_values=a['csr_values'][:,:16].copy().view('u4'),csr_columns=a['csr_columns'][:,:16].copy(),csr_rowptr=a['csr_rowptr'].copy())
    return dict(h64=h64,chi=chi,reference=qref,p=p,inverse=inverse,chi32_permuted=v['chi'].copy(),B32_permuted=v['B'].copy(),
        prefix=prefix,source_identities={k:m.ident(x) for k,x in raw.items()},matrix_archive=m.ident(matrix_raw),reference_kkt_relative_residual=error,
        cpu_trace_loaded=False,complete_chemistry_system=True,source_H64_reference_used_for_solver_acceptance=False)
