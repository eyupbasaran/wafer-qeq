"""Fixed input-only synthetic rows; no product/reduction answers."""
import numpy as np
def build():
 result=[];q=(np.float32(1)+np.arange(257,dtype='f4')*np.float32(2**-12)).astype('f4');q[0]=1;q[1]=np.float32(-0.0);q[2]=0
 for n in (1,63,64,65,66,429,430,431):
  cols=((np.arange(n,dtype='u4')*73+11)%257).astype('u2');vals=(np.where(np.arange(n)%2,-1,1)*(1+(np.arange(n)%19)/31)).astype('f4')
  if n>=65:vals[62:65]=[2**24,1,-2**24];cols[62:65]=0
  if n>=66:vals[65]=np.float32(2**-20);cols[65]=0
  if n>1:vals[0]=np.float32(-0.0);cols[0]=0;vals[1]=1;cols[1]=1
  for mode in (0,1):
   epoch=len(result)+1;vb=np.full(448,0xdeadbeef,dtype='<u4');vb[:n]=vals.view('u4');cb=np.full(448,65535,dtype='<u4');cb[:n]=cols
   result.append(dict(label=f'n{n}-mode{mode}',upload=dict(run_config=np.array([epoch,n,mode,0],dtype='<u4'),csr_values=vb,csr_columns=cb,global_q=q.view('u4').copy())))
 return result
