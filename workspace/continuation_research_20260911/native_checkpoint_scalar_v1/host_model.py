"""Explicit NumPy FP32 scalar-tail model; no I/O, H products or solver calls."""
import numpy as np

F=np.float32
N=3000
WIDTH=HEIGHT=8
SLOTS=47
ORDER=(7,0,1,2,3,4,5,6)
VALID=np.arange(64*SLOTS).reshape(8,8,SLOTS)<N
COUNTS=VALID.sum(axis=2)
TOL=F(5e-7)
U32=F(2**-24)


def need(ok,message):
    if not bool(ok):raise ValueError(message)


def same(a,b,message):
    a,b=np.asarray(a),np.asarray(b)
    need(a.dtype==b.dtype==F and a.shape==b.shape and
         np.array_equal(a.view(np.uint32),b.view(np.uint32)),message)


def pack(v):
    need(isinstance(v,np.ndarray) and v.dtype==F and v.shape==(N,) and np.isfinite(v).all(),'Finite full3000 FP32 vector')
    a=np.zeros(64*SLOTS,F);a[:N]=v
    return a.reshape(8,8,SLOTS)


def unpack(v):return np.ascontiguousarray(v).reshape(-1)[:N].copy()


def local_sum(v):
    need(v.shape==(8,8,SLOTS) and v.dtype==F,'Masked local shape')
    total=np.zeros((8,8),F)
    for j in range(SLOTS):
        mask=VALID[:,:,j]
        total[mask]=np.add(total[mask],v[:,:,j][mask],dtype=F)
    return total


def global_sum(packet):
    need(packet.shape==(8,8,3) and packet.dtype==F,'Three-lane packet')
    east=packet[:,7,:].copy()
    for x in range(7):east=np.add(east,packet[:,x,:],dtype=F)
    root=east[7].copy()
    for y in range(7):root=np.add(root,east[y],dtype=F)
    return root


def shift(v,mean):
    out=np.zeros_like(v)
    out[VALID]=np.subtract(v[VALID],mean,dtype=F)
    return out


def project_native(v):
    out=pack(v)
    for _ in range(2):
        sums=np.zeros((8,8,3),F);sums[:,:,0]=local_sum(out)
        mean=np.divide(global_sum(sums)[0],F(N),dtype=F)
        out=shift(out,mean)
    return unpack(out)


def project_original(v):
    for _ in range(2):
        total=np.sum(np.ascontiguousarray(v),dtype=F)
        mean=np.divide(total,F(N),dtype=F)
        v=np.subtract(v,mean,dtype=F)
    return v


def original(q,hq,chi):
    g=np.add(hq,chi,dtype=F)
    fresh=np.negative(project_original(g),dtype=F)
    b=np.negative(project_original(chi),dtype=F)
    norm=lambda v:np.sqrt(np.sum(np.multiply(v,v,dtype=F),dtype=F),dtype=F)
    den=norm(b);num=norm(fresh)
    eta=np.divide(num,den,dtype=F) if den else num
    sq=np.sum(np.ascontiguousarray(q),dtype=F);l1=np.sum(np.abs(q),dtype=F)
    need(l1!=0 or np.all(q==0),'Zero charge L1 contract')
    xi=np.divide(abs(sq),l1,dtype=F) if l1 else F(0)
    return dict(g=g,fresh=fresh,den=np.asarray(den),eta=np.asarray(eta),
                charge_sum=np.asarray(sq),l1=np.asarray(l1),xi=np.asarray(xi))


def tail(q,hq,chi):
    q,hq,c=pack(q),pack(hq),pack(chi)
    g0=np.zeros_like(q);g0[VALID]=np.add(hq[VALID],c[VALID],dtype=F)
    locals_=[];globals_=[];means=[]
    def reduce(a,b,c):
        packet=np.stack([local_sum(a),local_sum(b),local_sum(c)],axis=2)
        result=global_sum(packet)
        locals_.append(packet);globals_.append(result)
        return result
    p1=reduce(g0,c,q)
    m1=np.divide(p1[:2],F(N),dtype=F);means.extend(m1)
    g1,c1=shift(g0,m1[0]),shift(c,m1[1])
    p2=reduce(g1,c1,np.abs(q))
    m2=np.divide(p2[:2],F(N),dtype=F);means.extend(m2)
    g2,c2=shift(g1,m2[0]),shift(c1,m2[1])
    gs,cs=np.zeros_like(q),np.zeros_like(q)
    gs[VALID]=np.multiply(g2[VALID],g2[VALID],dtype=F)
    cs[VALID]=np.multiply(c2[VALID],c2[VALID],dtype=F)
    p3=reduce(gs,cs,np.zeros_like(q))
    num=np.sqrt(p3[0],dtype=F);den=np.sqrt(p3[1],dtype=F)
    eta=np.divide(num,den,dtype=F) if den else num
    need(p2[2]!=0 or np.all(q[VALID]==0),'Zero charge L1 contract')
    xi=np.divide(abs(p1[2]),p2[2],dtype=F) if p2[2] else F(0)
    scalars=np.array([num,den,eta,xi,p1[2],p2[2],p3[0],p3[1]],F)
    need(all(np.isfinite(v).all() for v in (g0,g1,c1,g2,c2,gs,cs,scalars)),'Finite scalar model')
    return dict(g0=g0,g1=g1,c1=c1,g2=g2,c2=c2,g2_square=gs,c2_square=cs,
                local_packets=np.asarray(locals_,F),global_packets=np.asarray(globals_,F),
                means=np.asarray(means,F),scalars=scalars,
                accepted=np.asarray(int(eta<=TOL and xi<=U32),np.uint32))
