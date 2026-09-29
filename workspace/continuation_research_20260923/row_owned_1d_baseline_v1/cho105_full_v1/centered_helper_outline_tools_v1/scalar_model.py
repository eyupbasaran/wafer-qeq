"""FP32 scalar/error reference only; never models CSL calls, DSRs or stack."""
import numpy as np
F=np.float32
def regular(v):
 bits=int(F(v).view('u4'));mag=bits&0x7fffffff
 return bits&0x7f800000!=0x7f800000 and (mag==0 or mag>=0x00800000)
def error(counters):
 for j in range(3):
  if counters[j]<65535:counters[j]+=1
def checked(v,counters):
 if not regular(v):error(counters);return F(0)
 return F(v)
def add(a,b,counters):
 with np.errstate(all='ignore'):v=np.add(F(a),F(b),dtype=F)
 return checked(v,counters)
def mul(a,b,counters):
 with np.errstate(all='ignore'):v=np.multiply(F(a),F(b),dtype=F)
 return checked(v,counters)
