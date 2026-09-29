"""Exact saved-input scalar-checkpoint replay; no H products or source loader."""
import numpy as np
import fp32_exact as f

DEAD=0xDEADBEEF
N=3000
WIDTH=HEIGHT=8
LANES=47
DENOMINATOR=f.from_float(3000.)
ETA_LIMIT=f.from_float(5e-7)
XI_LIMIT=f.from_float(2**-24)
VECTOR_NAMES=('g0','g1','g2','chi1','chi2','r','b','g2sq','chi2sq')


def need(ok,label):
    if not bool(ok):raise ValueError(label)


def fold(values):
    total=0
    for value in values:total=f.add_bits(total,int(value))
    return total


def global_sum(local):
    """Rightmost seeds each row, then bottom-right seeds its column.

    Only the broadcast source's dependency path is evaluated: 63 additions per
    lane, not the complete physical library operation count on other columns.
    n=3 carries independent lanes, not a reduction across packed lanes.
    """
    need(np.shape(local)==(8,8,3),'Three lanes on fixed 8x8 geometry')
    rows=[]
    for y in range(8):
        values=[int(v) for v in local[y,7]]
        for x in range(7):values=[f.add_bits(values[j],int(local[y,x,j])) for j in range(3)]
        rows.append(values)
    total=rows[7]
    for y in range(7):total=[f.add_bits(total[j],rows[y][j]) for j in range(3)]
    return total


def pack(vector):
    need(isinstance(vector,np.ndarray) and vector.dtype==np.float32 and vector.shape==(3000,),
         'Fixed full3000 FP32 source vector')
    out=np.zeros(3008,np.uint32);out[:3000]=vector.view(np.uint32)
    return out.reshape(8,8,47)


def project(vector,*,require_normal_or_zero=True):
    """Independent two-pass scalar association; result is NOT paired with old Hq."""
    values=pack(vector)
    with f.arithmetic_contract(require_normal_or_zero=require_normal_or_zero):
        for _ in range(2):
            local=np.zeros((8,8,3),np.uint32)
            for y in range(8):
                for x in range(8):
                    count=39 if (y,x)==(7,7) else 47
                    local[y,x,0]=fold(values[y,x,:count])
            mean=f.div_bits(global_sum(local)[0],DENOMINATOR)
            for y in range(8):
                for x in range(8):
                    count=39 if (y,x)==(7,7) else 47
                    for j in range(count):values[y,x,j]=f.sub_bits(int(values[y,x,j]),mean)
    return values.reshape(-1)[:3000].copy().view(np.float32)


def replay(input_bits,*,require_normal_or_zero=True):
    need(isinstance(input_bits,np.ndarray) and input_bits.dtype==np.uint32 and input_bits.shape==(8,8,141),
         'Fixed uint32 input q47,Hq47,chi47')
    vectors=np.full((8,8,423),DEAD,np.uint32)
    local=np.zeros((8,8,9),np.uint32);global_bits=np.zeros_like(local)
    valid=np.asarray([[min(47,max(0,3000-47*(8*y+x))) for x in range(8)] for y in range(8)],dtype=np.int64)
    with f.arithmetic_contract(require_normal_or_zero=require_normal_or_zero) as contract:
        for y in range(8):
            for x in range(8):
                count=int(valid[y,x]);q,h,c=[input_bits[y,x,k*47:(k+1)*47] for k in range(3)]
                for values in (q,h,c):
                    need(np.all(values[count:]==0),'Excluded input padding must be positive zero')
                    for value in values[:count]:f.checked_bits(int(value))
                for j in range(count):vectors[y,x,j]=f.add_bits(int(h[j]),int(c[j]))
                local[y,x,:3]=[fold(vectors[y,x,:count]),fold(c[:count]),fold(q[:count])]
        p1=global_sum(local[:,:,:3]);global_bits[:,:,:3]=p1
        mg0,mc0=[f.div_bits(v,DENOMINATOR) for v in p1[:2]]
        for y in range(8):
            for x in range(8):
                count=int(valid[y,x]);q=input_bits[y,x,:47];chi=input_bits[y,x,94:]
                for j in range(count):
                    vectors[y,x,47+j]=f.sub_bits(int(vectors[y,x,j]),mg0)
                    vectors[y,x,141+j]=f.sub_bits(int(chi[j]),mc0)
                local[y,x,3:6]=[fold(vectors[y,x,47:47+count]),fold(vectors[y,x,141:141+count]),
                                 fold(f.abs_bits(int(v)) for v in q[:count])]
        p2=global_sum(local[:,:,3:6]);global_bits[:,:,3:6]=p2
        mg1,mc1=[f.div_bits(v,DENOMINATOR) for v in p2[:2]]
        for y in range(8):
            for x in range(8):
                count=int(valid[y,x])
                for j in range(count):
                    g=f.sub_bits(int(vectors[y,x,47+j]),mg1)
                    c=f.sub_bits(int(vectors[y,x,141+j]),mc1)
                    vectors[y,x,94+j]=g;vectors[y,x,188+j]=c
                    vectors[y,x,235+j]=f.neg_bits(g);vectors[y,x,282+j]=f.neg_bits(c)
                    vectors[y,x,329+j]=f.mul_bits(g,g);vectors[y,x,376+j]=f.mul_bits(c,c)
                local[y,x,6:9]=[fold(vectors[y,x,329:329+count]),fold(vectors[y,x,376:376+count]),0]
        p3=global_sum(local[:,:,6:9]);global_bits[:,:,6:9]=p3
        num=f.sqrt_bits(p3[0]);den=f.sqrt_bits(p3[1])
        eta=f.div_bits(num,den) if f.abs_bits(den) else num
        if f.abs_bits(p2[2]):
            xi=f.div_bits(f.abs_bits(p1[2]),p2[2])
        else:
            need(all(f.abs_bits(int(input_bits[y,x,j]))==0
                     for y in range(8) for x in range(8) for j in range(int(valid[y,x]))),
                 'Zero L1 requires every valid charge to be signed zero')
            xi=0
        eta_pass=f.less_equal(eta,ETA_LIMIT);xi_pass=f.less_equal(xi,XI_LIMIT)
        scalar=np.tile(np.asarray([mg0,mc0,mg1,mc1,num,den,eta,xi],np.uint32),(8,8,1))
        gate=np.tile(np.asarray([1,int(eta_pass),int(xi_pass),int(eta_pass and xi_pass)],np.uint32),(8,8,1))
        arithmetic=dict(contract)
    return dict(vector_bits=vectors,local_sum_bits=local,global_sum_bits=global_bits,
                scalar_bits=scalar,gate_status=gate,arithmetic=arithmetic,
                interpretation='Saved q and its matching saved Hq are held fixed; no H application or solver-path qualification.')
