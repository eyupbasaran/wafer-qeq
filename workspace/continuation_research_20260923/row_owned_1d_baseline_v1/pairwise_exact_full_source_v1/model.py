"""Tiny host model of bounded scratch/order semantics, not a native emulator."""
import numpy as np
F=np.float32


def need(ok,label):
    if not bool(ok):raise ValueError(label)


def regular(x):
    x=np.asarray(x,dtype=F);bits=x.view('u4');mag=bits&np.uint32(0x7fffffff)
    need(np.all((bits&np.uint32(0x7f800000))!=np.uint32(0x7f800000))
        and np.all((mag==0)|(mag>=np.uint32(0x00800000))),'Finite normal/zero only')
    return x


def product(a,b):
    with np.errstate(all='ignore'):return regular(np.multiply(a,b,dtype=F))


def add(a,b):
    with np.errstate(all='ignore'):return regular(np.add(a,b,dtype=F))


def row(a,b,scratch=None):
    a=np.asarray(a);b=np.asarray(b)
    need(a.dtype==b.dtype==np.dtype('f4') and a.ndim==1 and a.shape==b.shape,'Exact FP32 row input')
    regular(a);regular(b);terms=len(a);need(terms<=512,'At most512 terms')
    if scratch is None:scratch=np.empty(512,dtype=F)
    need(scratch.dtype==np.dtype('f4') and scratch.shape==(512,),'Reusable512FP32 scratch')
    leaves=1
    while leaves<terms:leaves*=2
    scratch[:leaves]=F(0)
    for j in range(terms):scratch[j]=product(a[j],b[j])
    width=leaves;adds=0
    while width>1:
        half=width//2
        for j in range(half):scratch[j]=add(scratch[2*j],scratch[2*j+1]);adds+=1
        width=half
    return scratch[0],dict(terms=terms,leaves=leaves,padding=leaves-terms,additions=adds)
