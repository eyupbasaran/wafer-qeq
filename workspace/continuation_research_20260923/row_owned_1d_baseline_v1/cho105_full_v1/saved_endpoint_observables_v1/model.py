"""Original QEq energy and fixed-charge coordinate gradient; no solver calls."""
import numpy as np
EPS=np.finfo('f8').eps

def need(v,label):
    if not bool(v):raise ValueError(label)

def kernel(r,gamma_i,gamma_j,cutoff=10.):
    """Independent normalized cutlo=0 polynomial and its analytic derivative."""
    r=np.asarray(r,dtype='f8');gi=np.asarray(gamma_i,dtype='f8');gj=np.asarray(gamma_j,dtype='f8')
    need(np.isfinite(r).all() and np.all(r>0) and np.all(r<=cutoff) and cutoff>0,'Admitted positive edge radii')
    need(np.all(gi>0) and np.all(gj>0) and np.isfinite(gi).all() and np.isfinite(gj).all(),'Finite positive shielding parameters')
    x=r/cutoff;a=(gi*gj)**(-1.5);u=r*r*r+a
    taper=1.-35.*x**4+84.*x**5-70.*x**6+20.*x**7
    dtaper=(-140.*x**3+420.*x**4-420.*x**5+140.*x**6)/cutoff
    scale=14.4/u**(1./3.)
    h=scale*taper;dh=scale*(dtaper-taper*r*r/u)
    # Conservative rounding allowance includes cancellation in normalized taper.
    condition=1.+35.*abs(x)**4+84.*abs(x)**5+70.*abs(x)**6+20.*abs(x)**7
    allowance=512.*EPS*np.maximum(1.,scale)*condition
    return h,dh,allowance

def edge_matrix(n,eta,ii,jj,values):
    h=np.diag(np.asarray(eta,dtype='f8').copy())
    for i,j,v in zip(ii,jj,values):
        h[i,j]+=v;h[j,i]+=v
    return h

def force(q,ii,jj,displacements,derivative):
    """-partial E_QEq/partial position at fixed q and cell, in eV/angstrom."""
    q=np.asarray(q,dtype='f8');d=np.asarray(displacements,dtype='f8')
    need(np.isfinite(q).all() and d.shape==(len(ii),3),'Finite charges and full edge displacement table')
    r=np.linalg.norm(d,axis=1);pair=q[ii]*q[jj]*derivative/r
    f=np.zeros((len(q),3),dtype='f8')
    # np.add.at retains every half-edge, including repeated periodic images.
    np.add.at(f,ii,pair[:,None]*d);np.add.at(f,jj,-pair[:,None]*d)
    need(np.isfinite(f).all(),'Finite fixed-charge force')
    return f

def reference_check(h,chi,ref):
    q=ref['q_kkt'];aux=ref['q_aux'];lam=float(np.asarray(ref['lambda_kkt']).reshape(-1)[0])
    need(q.shape==aux.shape==chi.shape and q.dtype==aux.dtype==np.dtype('f8'),'Original saved FP64 reference shapes')
    residual=h@q+chi+lam
    scale=max(1.,np.linalg.norm(chi),np.linalg.norm(h@q),abs(lam)*np.sqrt(len(q)))
    need(np.max(np.abs(q-aux))<=1e-10 and abs(q.sum())<=1e-10
        and np.linalg.norm(residual)<=1e-12*scale,'Saved KKT/auxiliary formulation agreement, neutrality and KKT residual')
    return dict(aux_kkt_max_abs=float(np.max(np.abs(q-aux))),charge_sum=float(q.sum()),
        KKT_residual_l2=float(np.linalg.norm(residual)),lambda_eV_per_e=lam)

def quality(h,chi,q,qref):
    g=h@q+chi;pg=g-g.mean();pchi=chi-chi.mean();den=float(np.linalg.norm(pchi))
    need(den>0,'Nonzero original projected chi')
    return dict(projected_gradient_l2_eV_per_e=float(np.linalg.norm(pg)),
        projected_gradient_max_abs_eV_per_e=float(np.max(np.abs(pg))),
        projected_relative_residual=float(np.linalg.norm(pg)/den),
        charge_max_abs_error_e=float(np.max(np.abs(q-qref))),
        charge_RMSE_e=float(np.sqrt(np.mean((q-qref)**2))),charge_sum_e=float(q.sum()),
        scaled_neutrality=float(abs(q.sum())/max(1.,np.abs(q).sum())))

def observables(h,chi,q,qref,lam,ii,jj,d,dh):
    q=np.asarray(q,dtype='f8');qref=np.asarray(qref,dtype='f8');e=q-qref
    e0=float(chi@qref+.5*qref@h@qref);energy=float(chi@q+.5*q@h@q)
    quadratic=float(.5*e@h@e);neutrality=float(-lam*e.sum())
    reference_residual=float(e@(h@qref+chi+lam))
    stable=quadratic+neutrality+reference_residual
    difference=energy-e0;allowance=128*EPS*max(1.,abs(energy),abs(e0))
    need(abs(difference-stable)<=allowance,'Energy difference/decomposition identity')
    f=force(q,ii,jj,d,dh);fref=force(qref,ii,jj,d,dh);df=f-fref
    # Independent product-difference evaluation reduces subtraction cancellation.
    factors=(q[ii]-qref[ii])*qref[jj]+qref[ii]*(q[jj]-qref[jj])+(q[ii]-qref[ii])*(q[jj]-qref[jj])
    stable_df=np.zeros_like(f);pair=factors*dh/np.linalg.norm(d,axis=1)
    np.add.at(stable_df,ii,pair[:,None]*d);np.add.at(stable_df,jj,-pair[:,None]*d)
    need(np.max(np.abs(df-stable_df))<=256*EPS*max(1.,np.max(np.abs(fref)),np.max(np.abs(f))), 'Force difference/product-difference identity')
    metrics=dict(energy_eV=energy,reference_energy_eV=e0,raw_energy_difference_eV=difference,
        stable_energy_difference_eV=stable,energy_abs_error_eV=abs(stable),energy_abs_error_per_atom_eV=abs(stable)/len(q),
        energy_quadratic_eV=quadratic,energy_neutrality_term_eV=neutrality,
        reference_KKT_roundoff_term_eV=reference_residual,raw_vs_stable_difference_eV=difference-stable,
        raw_energy_gap_assumed_nonnegative=False,charge_defect_relative_reference_e=float(e.sum()),
        fixed_charge_force_component_RMSE_eV_per_angstrom=float(np.sqrt(np.mean(stable_df**2))),
        fixed_charge_force_component_max_abs_eV_per_angstrom=float(np.max(np.abs(stable_df))),
        fixed_charge_force_atom_vector_max_eV_per_angstrom=float(np.linalg.norm(stable_df,axis=1).max()),
        reference_fixed_charge_force_component_RMSE_eV_per_angstrom=float(np.sqrt(np.mean(fref**2))),
        fixed_charge_force_net_vector_eV_per_angstrom=f.sum(axis=0).tolist(),
        original_H64_quality=quality(h,chi,q,qref))
    return metrics,dict(q=q,q_reference=qref,charge_error=e,force=f,reference_force=fref,force_error=stable_df)

def frame_model(arrays,source,frame):
    ids=arrays['atom_ids'];n=len(ids);index={int(tag):k for k,tag in enumerate(ids)}
    need(n==105 and len(index)==n and np.array_equal(ids,source['atom_ids']),'Complete original atom order')
    start,end=map(int,source['edge_offsets'][frame:frame+2]);ii=np.array([index[int(t)] for t in source['edge_tag_i'][start:end]])
    jj=np.array([index[int(t)] for t in source['edge_tag_j'][start:end]]);d=source['edge_displacement'][start:end].copy()
    chi=source['source_chi'][frame];eta=source['source_eta'][frame];gamma=source['source_gamma'][frame]
    cell=arrays['cell'][frame];positions=arrays['positions'][frame];pbc=arrays['pbc'][frame]
    need(np.array_equal(cell,np.diag([25.,25.,25.])) and np.all(pbc),'Explicit orthogonal25angstrom periodic cell')
    need(float(source['cutoff_lower'][frame])==0. and float(source['cutoff_upper'][frame])==10.,'Exact cutlo0/cuthi10')
    # Orientation is x_j(image)-x_i; verify integer images without changing them.
    image_float=(d-(positions[jj]-positions[ii]))/25.;image=np.rint(image_float)
    need(np.max(np.abs(image_float-image))<=256*EPS*max(1.,np.max(np.abs(positions))),'Recorded displacement sign and lattice images')
    r=np.linalg.norm(d,axis=1);need(np.all(r>1e-8) and np.all(r<10.-1e-6),'Away from zero distance/cutoff discontinuities')
    values,dh,tol=kernel(r,gamma[ii],gamma[jj]);original=source['edge_value'][start:end]
    need(np.all(np.abs(values-original)<=tol),'Independent pair kernel matches every exported H64 edge')
    h=edge_matrix(n,eta,ii,jj,original)
    need(np.array_equal(h,arrays['hessian'][frame]) and np.array_equal(chi,arrays['electronegativity'][frame]),'Every exact source H64/chi coefficient recovered')
    unordered=np.minimum(ii,jj)*n+np.maximum(ii,jj)
    info=dict(frame=frame,n=n,edge_count=len(ii),self_image_edges=int(np.count_nonzero(ii==jj)),
        repeated_endpoint_pair_edges=int(len(ii)-len(set(map(int,unordered)))),
        edge_multiplicities_preserved=True,minimum_pair_distance_angstrom=float(r.min()),
        minimum_cutoff_margin_angstrom=float(10.-r.max()),
        minimum_image_switch_margin_angstrom=float(np.min(12.5-np.abs(d))),
        coefficient_max_abs_difference_eV_per_e_squared=float(np.max(np.abs(values-original))),
        coefficient_max_fraction_of_rounding_allowance=float(np.max(np.abs(values-original)/tol)),
        complete_H64_bitwise_reconstruction=True,displacement_orientation='x_j_image-minus-x_i',
        original_source_units=dict(energy='eV',charge='elementary_charge',position='angstrom',force='eV/angstrom'))
    need(info['minimum_image_switch_margin_angstrom']>1e-6,'Away from image-switch boundaries')
    return dict(h=h,chi=chi,ii=ii,jj=jj,d=d,dh=dh,info=info)
