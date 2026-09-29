"""Complete periodic pair reconstruction; no exported edges or source-engine calls.

The taper coefficient and Horner expressions are reused from the reviewed
waferqeq.reaxff_qeq helper, corresponding to pinned LAMMPS c4fe7a5b.
"""
import re
import math
import numpy as np
from scipy.sparse import coo_matrix


def require(condition,message):
    if not bool(condition):raise ValueError(message)


def taper_coefficients(cutlo,cuthi):
    require(np.isfinite(cutlo) and np.isfinite(cuthi) and 0<=cutlo<cuthi,'valid taper bounds')
    a=float(cutlo);b=float(cuthi)
    a2,a3=a*a,a*a*a;b2,b3=b*b,b*b*b;d7=(b-a)**7
    return np.array([
        (-35.0*a3*b2*b2+21.0*a2*b3*b2-7.0*a*b3*b3+b3*b3*b)/d7,
        140.0*a3*b3/d7,-210.0*(a3*b2+a2*b3)/d7,
        140.0*(a3*b+3.0*a2*b2+a*b3)/d7,
        -35.0*(a3+9.0*a2*b+9.0*a*b2+b3)/d7,
        84.0*(a2+3.0*a*b+b2)/d7,-70.0*(a+b)/d7,20.0/d7],dtype=np.float64)


def evaluate_taper(distance,coefficients):
    r=np.asarray(distance,dtype=np.float64);tap=np.asarray(coefficients,dtype=np.float64)
    require(tap.shape==(8,) and np.isfinite(tap).all(),'finite taper coefficients')
    result=np.full_like(r,tap[7])
    for index in range(6,-1,-1):result=result*r+tap[index]
    return result


def forcefield_parameters(text):
    lines=text.splitlines();parameters={}
    for k,line in enumerate(lines):
        if re.match(r'^\s*(?:H|O|X)\s+',line):
            first=line.split();require(len(first)==9 and k+3<len(lines),'forcefield atom record')
            symbol=first[0];require(symbol not in parameters,'duplicate forcefield symbol')
            subsequent=[lines[k+j].split() for j in range(1,4)]
            require(all(len(row)==8 for row in subsequent),'forcefield continuation records')
            all_values=[float(v) for v in first[1:]]+[float(v) for row in subsequent for v in row]
            require(np.isfinite(all_values).all(),'finite forcefield atom record')
            second=subsequent[0]
            parameters[symbol]=dict(gamma=float(first[6]),chi=float(second[5]),
                                    eta_effective=2.0*float(second[6]))
    require(set(parameters)=={'H','O','X'},'pinned forcefield symbol inventory')
    for p in parameters.values():require(p['gamma']>0 and p['eta_effective']>0,'positive QEq parameters')
    return parameters


def wrap_positions(x,origin,lengths):
    x=np.asarray(x,dtype=np.float64);origin=np.asarray(origin,dtype=np.float64)
    lengths=np.asarray(lengths,dtype=np.float64)
    require(x.ndim==2 and x.shape[1]==3 and np.isfinite(x).all(),'finite positions')
    require(origin.shape==(3,) and lengths.shape==(3,) and np.isfinite(origin).all() and
            np.isfinite(lengths).all() and (lengths>0).all(),'finite positive orthorhombic box')
    upper=origin+lengths
    # Match the independently prepared data convention without consuming it.
    wrapped=np.empty_like(x)
    for i,row in enumerate(x):
        for k in range(3):
            value=float(row[k]);length=float(lengths[k]);lo=float(origin[k]);hi=float(upper[k])
            image=math.floor((value-lo)/length);value-=image*length
            if value>=hi:value-=length
            if value<lo:value+=length
            wrapped[i,k]=value
    require(((wrapped>=origin)&(wrapped<upper)).all(),'wrapped coordinates in cell')
    delta=wrapped-x;delta-=np.rint(delta/lengths)*lengths
    require(np.max(np.abs(delta),initial=0.)<=2e-12,'periodic wrapping equivalence')
    return wrapped,float(np.max(np.abs(delta),initial=0.))


def assemble(n,edges,values,eta):
    i,j=edges.T if len(edges) else (np.empty(0,dtype=np.int64),np.empty(0,dtype=np.int64))
    diagonal=np.arange(n,dtype=np.int64)
    matrix=coo_matrix((np.concatenate((values,values,eta)),
        (np.concatenate((i,j,diagonal)),np.concatenate((j,i,diagonal)))),shape=(n,n)).tocsr()
    matrix.sum_duplicates();matrix.eliminate_zeros();matrix.sort_indices()
    require(np.isfinite(matrix.data).all(),'finite assembled matrix')
    require(np.array_equal(matrix.diagonal(),eta),'unchanged physical diagonal')
    return matrix


def reconstruct(x,origin,lengths,eta,gamma,guard=lambda:None,cutoff=10.):
    """Examine all unordered pairs, retaining every closed-cutoff raw edge.

    Pair IDs are zero-based row indices. Displacement points from lower row/ID
    to higher row/ID. Distinct periodic images cannot coexist inside the cutoff
    because every cell length is strictly larger than twice the cutoff.
    """
    x=np.asarray(x,dtype=np.float64);eta=np.asarray(eta,dtype=np.float64)
    gamma=np.asarray(gamma,dtype=np.float64);lengths=np.asarray(lengths,dtype=np.float64)
    n=len(x)
    require(1<=n<=3000 and eta.shape==(n,) and gamma.shape==(n,),'bounded parameter shapes')
    require(np.isfinite(eta).all() and np.isfinite(gamma).all() and (eta>0).all() and
            (gamma>0).all(),'finite positive diagonal/shielding')
    require(np.isfinite(cutoff) and cutoff>0 and (lengths>2*cutoff).all(),'unique periodic image premise')
    wrapped,wrap_error=wrap_positions(x,origin,lengths)
    edges=[];displacements=[];squared=[];examined=0;cutoff_squared=cutoff*cutoff
    nearest_margin=float('inf');minimum_separation=float('inf')
    for i in range(n-1):
        guard()
        displacement=wrapped[i+1:]-wrapped[i]
        displacement-=np.rint(displacement/lengths)*lengths
        # Exact source association: (dx*dx+dy*dy)+dz*dz, then <=swb*swb.
        r2=displacement[:,0]*displacement[:,0]+displacement[:,1]*displacement[:,1]
        r2=r2+displacement[:,2]*displacement[:,2]
        require(np.isfinite(r2).all() and (r2>1e-24).all(),'distinct noncoincident positions')
        nearest_margin=min(nearest_margin,float(np.min(np.abs(r2-cutoff_squared))))
        minimum_separation=min(minimum_separation,float(np.sqrt(np.min(r2))))
        keep=np.flatnonzero(r2<=cutoff_squared)
        examined+=len(r2)
        if len(keep):
            edges.append(np.column_stack((np.full(len(keep),i,dtype=np.int64),keep+i+1)))
            displacements.append(displacement[keep]);squared.append(r2[keep])
    edge_rows=np.concatenate(edges) if edges else np.empty((0,2),dtype=np.int64)
    displacement=np.concatenate(displacements) if displacements else np.empty((0,3),dtype=np.float64)
    r2=np.concatenate(squared) if squared else np.empty(0,dtype=np.float64)
    distance=np.sqrt(r2);tap=taper_coefficients(0.,cutoff)
    i,j=edge_rows.T if len(edge_rows) else (np.empty(0,dtype=np.int64),np.empty(0,dtype=np.int64))
    shielding=np.power(gamma[i]*gamma[j],-1.5)
    denominator=distance*distance*distance+shielding
    denominator=np.power(denominator,1.0/3.0)
    values=evaluate_taper(distance,tap)*14.4/denominator
    require(np.isfinite(values).all() and examined==n*(n-1)//2,'complete finite pair reconstruction')
    guard();matrix=assemble(n,edge_rows,values,eta);guard()
    return matrix,dict(edge_rows=edge_rows,displacements=displacement,distance_squared=r2,
                      distances=distance,values=values),wrapped,dict(
        pairs_examined=examined,raw_pairs=len(edge_rows),raw_zero_values=int(np.count_nonzero(values==0)),
        cutoff_squared=cutoff_squared,cutoff_comparison='r_squared <= cutoff_squared',
        nearest_cutoff_squared_margin=None if n==1 else nearest_margin,
        minimum_pair_separation=None if n==1 else minimum_separation,
        unique_image_premise=True,periodic_wrapping_max_abs=wrap_error)
