"""Fixed 7x5/L3 FP32 reduction association; no native execution model."""
import numpy as np
WIDTH,HEIGHT,LOCAL=7,5,3

def regular(a):
    a=np.asarray(a)
    if a.dtype!=np.dtype('f4'):raise ValueError('Explicit FP32')
    magnitude=a.view('u4')&np.uint32(0x7fffffff)
    if not np.all((magnitude==0)|((magnitude>=0x00800000)&(magnitude<0x7f800000))):
        raise ValueError('Finite normal/zero arithmetic required')
    return a

def add(a,b):return regular(np.add(a,b,dtype='f4'))

def reduce_local(local):
    local=regular(local)
    if local.shape!=(35,):raise ValueError('Exactly 35 PE-local words')
    grid=local.reshape(5,7);rows=grid[:,-1].copy()
    for x in range(6):rows=add(rows,grid[:,x])
    total=rows[-1].copy()
    for y in range(4):total=add(total,rows[y])
    return np.float32(total)

def sum_rows(values):
    values=regular(values)
    if values.shape!=(105,):raise ValueError('Exactly 105 owned rows')
    rows=values.reshape(35,3)
    return reduce_local(add(add(rows[:,0],rows[:,1]),rows[:,2]))

def make_ops(base):
    class NativeAssociationOps(base):
        def sum32(self,v,purpose):
            answer=sum_rows(v)
            self.count['sum32_'+purpose]+=1
            self.count['global_scalar_reductions_fp32']+=1
            self.count['source_associated_scalar_lanes']+=1
            self.count['source_associated_local_FP32_additions']+=70
            self.count['source_associated_global_FP32_additions']+=34
            return answer
    return NativeAssociationOps
