"""Fast FP32 source association; no simulator or native division/sqrt model."""
import numpy as np
WIDTH,HEIGHT,LOCAL=40,25,3

def regular(a):
    a=np.asarray(a)
    if a.dtype!=np.dtype('f4'):raise ValueError('Explicit FP32')
    magnitude=a.view('u4')&np.uint32(0x7fffffff)
    if not np.all((magnitude==0)|((magnitude>=0x00800000)&(magnitude<0x7f800000))):
        raise ValueError('Only finite normal/zero reduction arithmetic')
    return a

def add(a,b):return regular(np.add(a,b,dtype='f4'))

def reduce_local(local):
    local=regular(local)
    if local.shape!=(1000,):raise ValueError('1000 physical PE-local words')
    grid=local.reshape(HEIGHT,WIDTH)
    rows=grid[:,-1].copy()
    for x in range(WIDTH-1):rows=add(rows,grid[:,x])
    out=rows[-1].copy()
    for y in range(HEIGHT-1):out=add(out,rows[y])
    return np.float32(out)

def sum_rows(values):
    values=regular(values)
    if values.shape!=(3000,):raise ValueError('Three owned rows on each of1000 PEs')
    rows=values.reshape(1000,3)
    local=add(add(rows[:,0],rows[:,1]),rows[:,2])
    return reduce_local(local)

def make_ops(base):
    class NativeAssociationOps(base):
        def sum32(self,v,purpose):
            answer=sum_rows(v)
            self.count['sum32_'+purpose]+=1
            self.count['global_scalar_reductions_fp32']+=1
            self.count['source_associated_scalar_lanes']+=1
            self.count['source_associated_local_FP32_additions']+=2000
            self.count['source_associated_global_FP32_additions']+=999
            return answer
    return NativeAssociationOps
