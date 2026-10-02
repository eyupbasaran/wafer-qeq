"""Independent direct-Ewald/KKT implementation: no OpenMM/PME imports."""
import datetime as dt
import hashlib
import itertools
import json
import math
from pathlib import Path
import time
import numpy as np
import model as M
ROOT=Path(__file__).resolve().parent

def reciprocal_terms(bounds):
    ns=np.array([n for n in itertools.product(*[range(-k,k+1) for k in bounds]) if n!=(0,0,0)],dtype=float)
    k=2*np.pi*ns/np.array(M.BOX)
    k2=np.sum(k*k,axis=1)
    weight=4*np.pi/np.prod(M.BOX)*np.exp(-k2/(4*M.ALPHA*M.ALPHA))/k2
    return k,weight

def bonded(x):
    forces=np.zeros_like(x);energy=0.0
    for i,j in M.PAIRS[:2]:
        r=x[i]-x[j];r-=np.rint(r/M.BOX)*M.BOX;length=np.linalg.norm(r)
        energy+=M.KBOND*(length-M.R0)**2
        f=-2*M.KBOND*(length-M.R0)*r/length
        forces[i]+=f;forces[j]-=f
    a=x[33]-x[32];b=x[34]-x[32]
    a-=np.rint(a/M.BOX)*M.BOX;b-=np.rint(b/M.BOX)*M.BOX
    la=np.linalg.norm(a);lb=np.linalg.norm(b);c=np.dot(a,b)/(la*lb);s=np.sqrt(1-c*c)
    theta=np.arccos(c);energy+=M.KANGLE*(theta-M.THETA0)**2
    multiplier=2*M.KANGLE*(theta-M.THETA0)/s
    fa=multiplier*(b/(la*lb)-c*a/(la*la));fb=multiplier*(a/(la*lb)-c*b/(lb*lb))
    forces[33]+=fa;forces[34]+=fb;forces[32]-=fa+fb
    return energy,forces

def kernel(x,widths,terms):
    n=len(x);h=np.full((n,n),-np.pi/(np.prod(M.BOX)*M.ALPHA*M.ALPHA))
    h[np.diag_indices(n)]-=2*M.ALPHA/np.sqrt(np.pi)
    for i in range(32):h[i,i]+=np.sqrt(2/np.pi)/widths[i]
    for i in range(n):
        for j in range(i):
            r=x[i]-x[j];r-=np.rint(r/M.BOX)*M.BOX;distance=np.linalg.norm(r)
            if distance<M.CUT:
                w=math.hypot(widths[i],widths[j]);v=(math.erfc(M.ALPHA*distance)-(math.erfc(distance/w) if w else 0))/distance
                h[i,j]+=v;h[j,i]+=v
    for i,j in M.PAIRS:
        # OpenMM default nonperiodic exception; molecule does not cross a box.
        v=1/np.linalg.norm(x[i]-x[j]);h[i,j]-=v;h[j,i]-=v
    k,weights=terms
    for start in range(0,len(k),2048):
        phase=x@k[start:start+2048].T
        cosine=np.cos(phase);sine=np.sin(phase);w=weights[start:start+2048]
        h+=(cosine*w)@cosine.T+(sine*w)@sine.T
    return M.COULOMB*h

def solve(x,fixed,widths,potentials,terms):
    h=kernel(x,widths,terms);q=np.array(fixed,dtype=float)
    kkt=np.zeros((33,33));kkt[:32,:32]=h[:32,:32];kkt[32,:32]=1;kkt[:32,32]=1
    rhs=np.r_[np.array(potentials)-h[:32,32:]@q[32:],-sum(q[32:])]
    q[:32]=np.linalg.solve(kkt,rhs)[:32]
    eb,fb=bonded(x);grand=.5*q@h@q-np.dot(q[:32],potentials)+eb
    return q,grand,h,eb,fb

def electro_force(x,q,widths,terms):
    force=np.zeros_like(x)
    for i in range(len(x)):
        for j in range(i):
            d=x[i]-x[j];d-=np.rint(d/M.BOX)*M.BOX;r=np.linalg.norm(d)
            if r<M.CUT:
                a=M.ALPHA*r;w=math.hypot(widths[i],widths[j]);t=r/w if w else 0
                eta_term=math.erfc(t)+2/math.sqrt(math.pi)*t*math.exp(-t*t) if w else 0
                factor=(math.erfc(a)+2/math.sqrt(math.pi)*a*math.exp(-a*a)-eta_term)/r**3
                v=M.COULOMB*q[i]*q[j]*factor*d;force[i]+=v;force[j]-=v
    for i,j in M.PAIRS:
        d=x[i]-x[j];v=M.COULOMB*q[i]*q[j]*d/np.linalg.norm(d)**3
        force[i]-=v;force[j]+=v
    k,w=terms
    for start in range(0,len(k),2048):
        ks=k[start:start+2048];phase=x@ks.T;c=np.cos(phase);s=np.sin(phase)
        C=q@c;S=q@s
        force+=M.COULOMB*q[:,None]*((s*C-c*S)*w[start:start+2048])@ks
    return force

def main():
    start=time.monotonic();terms={tuple(b):reciprocal_terms(b) for b in [(16,16,24),(20,20,30)]}
    results=[]
    for charged in [False,True]:
        x,fixed,widths,potentials=M.fixture(charged);x=np.array(x)
        levels=[]
        for bounds,t in terms.items():
            q,energy,h,eb,fb=solve(x,fixed,widths,potentials,t);f=electro_force(x,q,widths,t)+fb
            residual=h[:32]@q-potentials;residual-=np.mean(residual)
            levels.append({'bounds':bounds,'charges_e':q.tolist(),'forces_kj_mol_nm':f.tolist(),'grand_energy_kj_mol':float(energy),'bonded_energy_kj_mol':float(eb),'bonded_forces_kj_mol_nm':fb.tolist(),'kernel_kj_mol_e2':h.tolist(),'projected_rms_kj_mol_e':float(np.sqrt(np.mean(residual**2))),'sum_charge_e':float(np.sum(q))})
        fd=[];t=terms[(20,20,30)]
        # Static derivatives at reoptimized charge minima, six scalar coordinates.
        for step in [1e-4,5e-5]:
            values=[]
            for i,j in [(32,0),(32,1),(33,0),(33,1),(34,0),(34,1)]:
                energies=[]
                for sign in [-1,1]:
                    moved=x.copy();moved[i,j]+=sign*step
                    energies.append(float(solve(moved,fixed,widths,potentials,t)[1]))
                values.append({'particle':i,'axis':j,'force':-(energies[1]-energies[0])/(2*step),'energies':energies})
            fd.append({'h_nm':step,'components':values})
        results.append({'charged_solute':charged,'levels':levels,'finite_differences':fd})
        print(json.dumps({'charged':charged,'seconds':time.monotonic()-start,'sumq':sum(levels[-1]['charges_e']),'residual':levels[-1]['projected_rms_kj_mol_e']}),flush=True)
    result={'utc':dt.datetime.now(dt.timezone.utc).isoformat(),'method':'independent direct Ewald lattice plus dense bordered constrained solve','numpy_version':np.__version__,'coulomb_constant':M.COULOMB,'volt_kj_mol_e':M.VOLT,'cases':results,'seconds_observational':time.monotonic()-start,'hashes':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in [Path(__file__),ROOT/'model.py',ROOT/'protocol.json']}}
    with (ROOT/'DIRECT_EWALD.json').open('x',encoding='utf-8') as out:json.dump(result,out,indent=2)

if __name__=='__main__':main()
