"""Independent fsum/Horner/explicit-edge replay of saved observable outputs."""
import json,math,time,traceback
import numpy as np
import prepare as p
PLAN_SHA='9e02b7e5fe5f406c0b5ced5df7723a041a7c4ae3d73a625cd5b1507406d04a24'
RESULT_SHA='6ef051764afb03942215a7c72a972e931606cc859e87f0b64ff6b491b288b044'

def npz(path):
    with np.load(path,allow_pickle=False) as z:return {k:z[k].copy() for k in z.files}
def close(a,b,label,absolute=2e-13):
    a=np.asarray(a,dtype='f8');b=np.asarray(b,dtype='f8')
    p.need(a.shape==b.shape and np.isfinite(a).all() and np.isfinite(b).all()
        and np.all(np.abs(a-b)<=absolute+2e-12*np.abs(b)),'Independent replay '+label)
def dot(a,b):return math.fsum(float(x)*float(y) for x,y in zip(a,b))
def matvec(h,q):return np.array([dot(row,q) for row in h],dtype='f8')

def independent_edges(arrays,source,index):
    ids={int(t):i for i,t in enumerate(arrays['atom_ids'])};lo,hi=map(int,source['edge_offsets'][index:index+2]);edges=[]
    # Ascending dimensional coefficients, evaluated with independent Horner.
    t=(1.,0.,0.,0.,-35./10.**4,84./10.**5,-70./10.**6,20./10.**7)
    h=np.diag(source['source_eta'][index].copy())
    for k in range(lo,hi):
        i=ids[int(source['edge_tag_i'][k])];j=ids[int(source['edge_tag_j'][k])]
        delta=source['edge_displacement'][k];r=math.sqrt(math.fsum(float(v)*float(v) for v in delta))
        taper=t[7]
        for coefficient in t[6::-1]:taper=taper*r+coefficient
        derivative=7*t[7]
        for power in range(6,0,-1):derivative=derivative*r+power*t[power]
        a=(float(source['source_gamma'][index,i])*float(source['source_gamma'][index,j]))**-1.5
        u=r**3+a;value=14.4*taper/u**(1/3)
        dh=14.4*(derivative/u**(1/3)-taper*r*r/u**(4/3))
        original=float(source['edge_value'][k]);close(value,original,'Horner pair value',absolute=2e-11)
        h[i,j]+=original;h[j,i]+=original;edges.append((i,j,np.asarray(delta),r,dh))
    p.need(np.array_equal(h,arrays['hessian'][index]),'Independent exact half-edge matrix reconstruction')
    return h,source['source_chi'][index],edges

def explicit_force(q,edges):
    components=[[[] for _ in range(3)] for _ in q]
    for i,j,d,r,dh in edges:
        value=float(q[i])*float(q[j])*dh/r
        for axis in range(3):
            contribution=value*float(d[axis]);components[i][axis].append(contribution);components[j][axis].append(-contribution)
    return np.array([[math.fsum(terms) for terms in xyz] for xyz in components])

def replay(h,chi,edges,q,qref,lam,reported,vectors,prefix):
    e=q-qref;he=matvec(h,e);hr=matvec(h,qref);hq=matvec(h,q)
    e0=dot(chi,qref)+.5*dot(qref,hr);energy=dot(chi,q)+.5*dot(q,hq)
    quad=.5*dot(e,he);neutral=-lam*math.fsum(map(float,e));roundoff=dot(e,hr+chi+lam)
    for key,want in dict(energy_eV=energy,reference_energy_eV=e0,raw_energy_difference_eV=energy-e0,
        energy_quadratic_eV=quad,energy_neutrality_term_eV=neutral,reference_KKT_roundoff_term_eV=roundoff,
        stable_energy_difference_eV=quad+neutral+roundoff).items():close(reported[key],want,key)
    f=explicit_force(q,edges);fr=explicit_force(qref,edges);df=f-fr
    for name,want in dict(q=q,q_reference=qref,charge_error=e,force=f,reference_force=fr,force_error=df).items():
        close(vectors[prefix+name],want,'saved '+name)
    for key,want in dict(fixed_charge_force_component_RMSE_eV_per_angstrom=math.sqrt(dot(df.ravel(),df.ravel())/df.size),
        fixed_charge_force_component_max_abs_eV_per_angstrom=float(np.abs(df).max()),
        fixed_charge_force_atom_vector_max_eV_per_angstrom=max(math.sqrt(dot(row,row)) for row in df),
        energy_abs_error_eV=abs(quad+neutral+roundoff),energy_abs_error_per_atom_eV=abs(quad+neutral+roundoff)/len(q)).items():close(reported[key],want,key)
    p.need(reported['raw_energy_gap_assumed_nonnegative'] is False,'Neutrality caveat retained')
    return dict(independent_Horner_edges=len(edges),energy_and_force_replay=True,raw_q_changed=False)

def audit():
    start=time.monotonic();out=p.HERE/'audit-result-v1.json';p.need(not out.exists(),'Exclusive saved-observable audit')
    result=dict(status='FAIL_SAVED_OBSERVABLE_REPLAY',case_denominator=6,verified_cases=0,new_solver_trajectories=0,
        new_factorizations=0,new_native_invocations=0,physical_acceptance_claim=False,full_ReaxFF_force=False,MD_stability_claim=False)
    try:
        plan=p.verify(PLAN_SHA);rd=p.Reader();saved=rd.json(p.HERE/'evaluation-v1/result.json',RESULT_SHA)
        capture=rd.json(p.HERE/'evaluation-capture-v1/result.json')
        p.need(capture['passed'] is True and capture['known_terminated'] is True and capture['returncode']==0
            and capture['failure'] is None and capture['limit_seconds']==120 and capture['processes']==1,'Closed sole bounded saved evaluation')
        cmd=capture['command'];p.need(len(cmd)==5 and cmd[1]=='-B' and cmd[2]==str((p.HERE/'run.py').resolve())
            and cmd[3:]==['--plan-sha256',PLAN_SHA],'Exact saved evaluation command')
        p.need(saved['status']=='PASS_SIX_SAVED_QEQ_OBSERVABLES_EVALUATED' and saved['case_denominator']==saved['evaluated_cases']==6
            and saved['plan_sha256']==PLAN_SHA and not saved.get('error') and not saved.get('traceback'),'All six recorded successful evaluations')
        for name in ('existing_acceptances_modified','new_acceptance_claims','full_ReaxFF_force','charge_response_derivative','MD_stability_claim','performance_claimed'):p.need(saved[name] is False,'Retained scope '+name)
        rd.read(p.HERE/'evaluation-v1/vectors.npz',saved['outputs']['vectors.npz']);v=npz(p.HERE/'evaluation-v1/vectors.npz')
        arrays=npz(plan['data']['arrays']);source=npz(plan['data']['source']);frames={};checks=[]
        for index in p.FRAMES:
            p.need(time.monotonic()-start<110,'Bounded independent saved audit')
            h,chi,edges=independent_edges(arrays,source,index);refs={k:npz(path) for k,path in plan['frames'][str(index)]['references'].items()}
            qref=refs['source']['q_kkt'];lam=float(refs['source']['lambda_kkt']);frames[index]=(h,chi,edges,qref,lam)
            replay(h,chi,edges,refs['represented']['q_kkt'],qref,lam,
                saved['frames'][str(index)]['represented_H32_reference_evaluated_under_source_H64'],v,f'frame{index}_quantization_')
        p.need([r['case_id'] for r in saved['cases']]==[r['case_id'] for r in plan['cases']],'Complete fixed endpoint order')
        for case,row in zip(plan['cases'],saved['cases']):
            q=p.read_q(case);prefix=case['case_id'].replace('-','_')+'_';p.need(np.array_equal(v[prefix+'q_raw_u32'],q.view('u4')),'Raw q bytes preserved')
            h,chi,edges,qref,lam=frames[case['frame']]
            checks.append(dict(case_id=case['case_id'],**replay(h,chi,edges,q.astype('f8'),qref,lam,row,v,prefix)))
        p.verify(PLAN_SHA);rd.finish()
        result.update(status='PASS_SIX_SAVED_OBSERVABLES_INDEPENDENTLY_REPLAYED',verified_cases=6,case_checks=checks,
            quantization_controls_replayed=4,plan_sha256=PLAN_SHA,evaluation_result_sha256=RESULT_SHA,
            saved_output_files=rd.files,independent_method='FP64 math.fsum matrix/energy, dimensional Horner taper derivative, scalar half-edge force accumulation')
    except Exception as exc:result.update(error=repr(exc),traceback=traceback.format_exc())
    result['wall_seconds_operational']=time.monotonic()-start
    with out.open('x') as f:json.dump(result,f,indent=2,allow_nan=False)
    print(json.dumps(result,indent=2));return result

if __name__=='__main__':raise SystemExit(0 if audit()['status']=='PASS_SIX_SAVED_OBSERVABLES_INDEPENDENTLY_REPLAYED' else 2)
