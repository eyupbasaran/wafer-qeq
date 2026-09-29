"""Tiny address/check model for generic CSL runs; does not execute real traces."""
import numpy as np
POISON=np.uint32(0xdeadbeef)
def need(v,s):
    if not bool(v):raise ValueError(s)
def regular(v):
    v=int(v);a=v&0x7fffffff
    return (v&0x7f800000)!=0x7f800000 and (a==0 or a>=0x00800000)
def checked_copy(descriptors,rhs,source,destination,source_base,source_stride,destination_base,destination_stride,
                 slots=None,valid=None):
    need(rhs in (1,2) and source_stride in (1,2) and destination_stride in (1,2),'Fixed RHS/strides')
    need(source.dtype==destination.dtype==np.dtype('<u4'),'Exact word arrays')
    need(not np.shares_memory(source,destination),'Disjoint native arrays')
    calls=[];copied=0
    for src,dst,n in np.asarray(descriptors,dtype='i8'):
        src,dst,n=map(int,(src,dst,n));need(src>=0 and dst>=0 and 0<n<=120 and copied<=120-n,'Run entry range')
        sl=source_base+(src+n-1)*source_stride+rhs-1;dl=destination_base+(dst+n-1)*destination_stride+rhs-1
        need(sl<len(source) and dl<len(destination),'Wide bounds before narrowing')
        if slots is not None:
            need(valid is not None and dst+n<=slots,'Compact rank/capacity')
            for j in range(n):
                need(not valid[dst+j],'Duplicate compact slot')
                for lane in range(rhs):
                    value=source[source_base+(src+j)*source_stride+lane]
                    need(regular(value) and value!=POISON,'Finite normal/zero local value')
        start_s=source_base+src*source_stride;start_d=destination_base+dst*destination_stride
        words=n*2 if rhs==2 else n;ss=1 if rhs==2 else source_stride;ds=1 if rhs==2 else destination_stride
        need(0<words<=240 and 0<ss<=2 and 0<ds<=2,'u16 extent/i8 stride')
        # Model the single linear DSD sequence, independently of paired entry indexing.
        for k in range(words):destination[start_d+k*ds]=source[start_s+k*ss]
        calls.append((start_s,start_d,words,ss,ds))
        if slots is not None:valid[dst:dst+n]=True
        copied+=n
    return copied,calls
def validate_map(program,expected,capacity):
    d=program['descriptors'];o=program['offsets'];need(d.dtype==np.dtype('<u2') and o.dtype==np.dtype('<u2'),'u16 metadata')
    need(o.shape==(54,) and d.shape==(capacity,3),'Exact declared descriptor arrays')
    need(int(o[0])==0 and np.all(np.diff(o.astype('i8'))>=0) and int(o[-1])<=capacity,'Complete group offsets')
    need(not d[int(o[-1]):].any(),'Zero unused descriptors')
    for group,pairs in enumerate(expected):
        di,end=int(o[group]),int(o[group+1]);within=0
        for source,destination in pairs:
            need(di<end and di<capacity,'Missing descriptor entry')
            src,dst,n=map(int,d[di]);need(0<n<=120 and within<n,'Positive bounded run')
            need(src+within==int(source) and dst+within==int(destination),'Exact independent mask pair')
            within+=1
            if within==n:within=0;di+=1
        need(di==end and within==0,'No extra descriptor entries')
    return True
def checked_packet_header(raw,case,rhs,sy,n):
    need(raw==((2<<30)|(case<<14)|((rhs-1)<<13)|(sy<<8)|n),'Exact packet header')
