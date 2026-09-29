"""Fixed synthetic fixture and independent scalar FP32 oracle; no matrix data."""
import hashlib,json
from pathlib import Path
import numpy as np
MAX=448;Q=257;POISON=np.uint32(0xdeadbeef)
SHAPES=dict(run_config=4,csr_values=MAX,csr_columns=MAX,global_q=Q,scalar_products=MAX,vector_products=MAX,output_bits=2,status=12,time_words=12)
INPUTS=('run_config','csr_values','csr_columns','global_q')
def need(v,s):
 if not bool(v):raise ValueError(s)
def bits(x):return np.float32(x).view('u4')
def regular(v):
 b=int(bits(v));m=b&0x7fffffff
 return (b&0x7f800000)!=0x7f800000 and (m==0 or m>=0x00800000)
def oracle(values,columns,q,mode):
 errors=0
 def checked(x):
  nonlocal errors
  if not regular(x):errors+=1;return np.float32(0)
  return np.float32(x)
 def add(x,y):
  with np.errstate(all='ignore'):return checked(np.float32(np.float32(x)+np.float32(y)))
 def sub(x,y):return add(x,np.uint32(int(bits(y))^0x80000000).view('f4'))
 products=[];s=np.float32(0);c=np.float32(0)
 for v,col in zip(values,columns):
  with np.errstate(all='ignore'):prod=checked(np.float32(np.float32(v)*q[int(col)]))
  products.append(bits(prod))
  if mode==0:s=add(s,prod)
  else:
   t=add(s,prod);delta=add(sub(s,t),prod) if abs(s)>=abs(prod) else add(sub(prod,t),s)
   c=add(c,delta);s=t
 return np.asarray(products,dtype='<u4'),int(bits(s if mode==0 else add(s,c))),errors
def chunk_model(values,columns,q,mode):
 # Separately materialize vector products, then use an independent scalar recurrence.
 material=[]
 with np.errstate(all='ignore'):
  for start in range(0,len(values),64):material.extend(np.multiply(q[columns[start:start+64]],values[start:start+64],dtype='f4'))
 return oracle(np.asarray(material,dtype='f4'),np.zeros(len(material),dtype='u2'),np.array([1],dtype='f4'),mode)
def fixture():
 result=[];lengths=(1,63,64,65,66,429,430,431)
 q=(np.float32(1)+np.arange(Q,dtype='f4')*np.float32(2**-12)).astype('f4')
 q[0]=np.float32(1);q[1]=np.float32(-0.0);q[2]=np.float32(0.0)
 for number,n in enumerate(lengths):
  cols=((np.arange(n,dtype='u4')*73+11)%Q).astype('u2')
  vals=(np.where(np.arange(n)%2,-1,1)*(1+(np.arange(n)%19)/31)).astype('f4')
  if n>=65:vals[62:65]=[2**24,1,-2**24];cols[62:65]=0
  if n>=66:vals[65]=np.float32(2**-20);cols[65]=0
  if n>1:vals[0]=np.float32(-0.0);cols[0]=0;vals[1]=np.float32(1);cols[1]=1
  for mode in (0,1):
   epoch=len(result)+1;vb=np.full(MAX,POISON,dtype='<u4');vb[:n]=vals.view('u4');cb=np.full(MAX,65535,dtype='<u4');cb[:n]=cols
   upload=dict(run_config=np.array([epoch,n,mode,0],dtype='<u4'),csr_values=vb,csr_columns=cb,global_q=q.view('u4').copy())
   products,out,errors=oracle(vals,cols,q,mode);need(errors==0,'All prospective fixture states admitted')
   expect=np.full(MAX,POISON,dtype='<u4');expect[:n]=products
   result.append(dict(label=f'n{n}-mode{mode}',upload=upload,products=expect,output=out,errors=errors))
 return result
def validate(item,raw):
 need(set(raw)==set(SHAPES),'Closed complete raw arrays')
 for name,n in SHAPES.items():need(raw[name].dtype==np.dtype('<u4') and raw[name].shape==(n,),'Exact raw wire ABI '+name)
 decoded={name:(v&0xffff if name in ('csr_columns','time_words') else v) for name,v in raw.items()}
 for name,v in item['upload'].items():need(np.array_equal(decoded[name],v),'All input words preserved '+name)
 epoch,n,mode,_=map(int,item['upload']['run_config']);e=item['errors']
 need(np.array_equal(decoded['status'],np.array([epoch,n,2*e,mode,epoch,n,n,e,e,1,1,0],dtype='u4')),'Exact per-path/reset/call counters')
 for name in ('scalar_products','vector_products'):need(np.array_equal(decoded[name],item['products']),'Every product and poison-tail word '+name)
 need(np.array_equal(decoded['output_bits'],np.array([item['output']]*2,dtype='u4')),'Both exact reduction outputs')
 clocks=[sum(int(decoded['time_words'][3*i+j])<<(16*j) for j in range(3)) for i in range(4)]
 need(0<clocks[1]-clocks[0]<2**47 and 0<clocks[3]-clocks[2]<2**47 and clocks[2]>=clocks[1],'Ordered finite full-path intervals')
 return dict(label=item['label'],scalar_cycles=clocks[1]-clocks[0],chunk_cycles=clocks[3]-clocks[2],all_product_and_output_bits_equal=True)
