"""Dormant descriptor construction/verification; no CLI, source generation or run."""
import numpy as np
ROW,H,WORDS,GROUPS=120,25,4,53
POISON=np.uint32(0xdeadbeef)

def need(v,s):
    if not bool(v):raise ValueError(s)
def decode_bits(a):
    a=np.asarray(a);need(a.dtype==np.dtype('<u4') and a.shape[-1]==4,'Four-word source masks')
    b=np.unpackbits(a.view('u1'),axis=-1,bitorder='little').astype(bool)
    need(not b[...,120:].any(),'Zero source-mask tail');return b[...,:120]
def role(group):
    need(0<=group<GROUPS,'Fixed descriptor group')
    if group==0:return 'own',None
    if group in (1,2):return 'initial',group-1
    if group<28:return 'scatter',group-3
    return 'forward',group-28
def maps_vector(local,far,prefix,owner):
    local=decode_bits(local);far=decode_bits(far);y=owner//40
    need(local.shape==(25,120) and far.shape==(26,120),'One full owner')
    need(np.array_equal(prefix,np.r_[0,np.cumsum(local.sum(axis=1))]),'Exact rank prefix')
    maps=[]
    ids=np.flatnonzero(local[y]);maps.append(np.column_stack((ids,np.arange(len(ids))+int(prefix[y]))).astype('i4'))
    for index in (y,25):
        ids=np.flatnonzero(far[index]);maps.append(np.column_stack((ids,np.arange(len(ids)))).astype('i4'))
    scatters=[];forwards=[]
    for sy in range(25):
        incoming=np.flatnonzero(local[sy]|far[sy]) if sy!=y else np.empty(0,dtype='i4')
        local_at=np.flatnonzero(local[sy,incoming]);far_at=np.flatnonzero(far[sy,incoming])
        scatters.append(np.column_stack((local_at,np.arange(len(local_at))+int(prefix[sy]))).astype('i4'))
        forwards.append(np.column_stack((far_at,np.arange(len(far_at)))).astype('i4'))
    return maps+scatters+forwards
def maps_scalar(local,far,prefix,owner):
    """Independent membership scan, no unpackbits/nonzero/searchsorted/run encoder."""
    y=owner//40
    def bit(words,sy,j):return (int(words[sy,j//32])>>(j%32))&1
    out=[[] for _ in range(53)];at=0
    for j in range(120):
        if bit(local,y,j):out[0].append((j,int(prefix[y])+at));at+=1
    for group,index in ((1,y),(2,25)):
        at=0
        for j in range(120):
            if bit(far,index,j):out[group].append((j,at));at+=1
    for sy in range(25):
        if sy==y:continue
        at=rank=forward=0
        for j in range(120):
            l,f=bit(local,sy,j),bit(far,sy,j)
            if l or f:
                if l:out[3+sy].append((at,int(prefix[sy])+rank))
                if f:out[28+sy].append((at,forward));forward+=1
                at+=1
            if l:rank+=1
    return [np.asarray(x,dtype='i4').reshape(-1,2) for x in out]
def encode_run(mapping):
    m=np.asarray(mapping);need(m.ndim==2 and m.shape[1]==2 and m.dtype.kind in 'iu','Paired entry indices')
    if not len(m):return np.empty((0,3),dtype='<u2')
    need(np.all(m>=0) and np.all(m<=65535),'u16 source/destination entries')
    need(np.all(np.diff(m.astype('i8'),axis=0)>0),'Strict monotone one-use mapping')
    cut=np.r_[0,np.flatnonzero(np.any(np.diff(m.astype('i8'),axis=0)!=1,axis=1))+1,len(m)]
    out=[]
    for a,b in zip(cut[:-1],cut[1:]):
        need(0<b-a<=65535,'Positive u16 run length');out.append((int(m[a,0]),int(m[a,1]),int(b-a)))
    return np.asarray(out,dtype='<u2').reshape(-1,3)
def expand(descriptors):
    d=np.asarray(descriptors);need(d.dtype==np.dtype('<u2') and d.ndim==2 and d.shape[1]==3,'Exact six-byte triples')
    out=[]
    for source,destination,count in d.astype('i8'):
        need(count>0 and source+count-1<=65535 and destination+count-1<=65535,'Bounded nonempty descriptor')
        out.extend((source+i,destination+i) for i in range(count))
    return np.asarray(out,dtype='i4').reshape(-1,2)
def verify(program,local,far,prefix,owner):
    d=program['descriptors'];offset=program['offsets']
    need(offset.dtype==np.dtype('<u2') and offset.shape==(54,) and int(offset[0])==0 and int(offset[-1])==len(d),'Complete53-group offset table')
    need(np.all(np.diff(offset.astype('i4'))>=0),'Monotone exact offsets')
    expected=maps_scalar(local,far,prefix,owner)
    for group,mapping in enumerate(expected):
        decoded=expand(d[int(offset[group]):int(offset[group+1])])
        need(np.array_equal(decoded,mapping),'Exact independent group mapping '+str(group))
    return True
def encode(local,far,prefix,owner):
    need(0<=owner<1000,'Fixed geometry owner')
    maps=maps_vector(local,far,prefix,owner);runs=[encode_run(m) for m in maps]
    sizes=np.asarray([len(x) for x in runs],dtype='i8');offset=np.r_[0,np.cumsum(sizes)]
    need(offset[-1]<=65535,'u16 descriptor offsets')
    descriptors=np.concatenate(runs,axis=0).astype('<u2')
    program=dict(descriptors=descriptors,offsets=offset.astype('<u2'))
    verify(program,local,far,prefix,owner)
    return program
def word_layout(group,rhs):
    need(rhs in (1,2),'Fixed active RHS')
    kind,_=role(group)
    if kind=='own':return (0,2,0,2)
    if kind=='initial':return (0,2,1,rhs)
    if kind=='scatter':return (1,rhs,0,2)
    return (1,rhs,1,rhs)
def copy_group(program,group,rhs,source,destination):
    a,b=map(int,program['offsets'][group:group+2]);sb,ss,db,ds=word_layout(group,rhs)
    need(source.dtype==destination.dtype==np.dtype('<u4'),'Bit-copy u32 words')
    for src,dst,count in program['descriptors'][a:b].astype('i8'):
        source_indices=sb+(src+np.arange(count))[:,None]*ss+np.arange(rhs)
        destination_indices=db+(dst+np.arange(count))[:,None]*ds+np.arange(rhs)
        need(np.all(source_indices<source.size) and np.all(destination_indices<destination.size),'All word addresses in bounds')
        destination[destination_indices.reshape(-1)]=source[source_indices.reshape(-1)]
    return destination
def interpret(program,inputs):
    owner,rhs,epoch=map(int,inputs['config']);y=owner//40
    verify(program,inputs['local_masks'],inputs['farther_masks'],inputs['local_rank_prefix'],owner)
    compact=np.full(int(inputs['local_rank_prefix'][-1])*2,POISON,dtype='<u4');forward=np.full((26,241),POISON,dtype='<u4')
    copy_group(program,0,rhs,inputs['own_row_bits'].reshape(-1),compact)
    def packet(group,index,sy,source):
        a,b=map(int,program['offsets'][group:group+2]);n=sum(int(x) for x in program['descriptors'][a:b,2])
        if n:forward[index,0]=np.uint32((2<<30)|(epoch<<14)|((rhs-1)<<13)|(sy<<8)|n)
        copy_group(program,group,rhs,source,forward[index])
    packet(1,y,y,inputs['own_row_bits'].reshape(-1));packet(2,25,y,inputs['own_row_bits'].reshape(-1))
    for sy in map(int,inputs['source_order']):
        source=inputs['incoming_bits'][sy];copy_group(program,3+sy,rhs,source,compact);packet(28+sy,sy,sy,source)
    return dict(compact_bits=compact.reshape(-1,2),forward_bits=forward)
def memory(program,slots):
    need(0<=slots<=3000,'Geometry compact capacity');dbytes=program['descriptors'].nbytes
    need(dbytes==6*len(program['descriptors']) and program['offsets'].nbytes==108,'Exact wire encoding sizes')
    compact=8*slots;valid=4*((slots+31)//32);row=960;packet=964
    metadata_serialized=dbytes+108+52+50+52
    metadata_current_u32=dbytes+108+104+100+104
    retained_masks=816;config_status_clocks=8*4+20*4+30*2+3*2
    micro=compact+valid+row+3*packet+metadata_current_u32+retained_masks+config_status_clocks
    halo=compact+valid+row+4*packet+metadata_current_u32+retained_masks
    return dict(descriptors=len(program['descriptors']),six_byte_descriptors=dbytes,offsets=108,
       rank_incoming_outgoing_u16=154,rank_incoming_outgoing_native_u32=308,
       metadata_serialized=metadata_serialized,metadata_native_u32_with_masks=metadata_current_u32+retained_masks,
       metadata_native_u32_mask_free_hypothetical=metadata_current_u32,
       four_byte_align_metadata_with_masks=(metadata_current_u32+retained_masks+3)//4*4,
       compact_values_stride2=compact,validity_bitmap=valid,row_values_stride2=row,packet_buffer_bytes=packet,
       microkernel_array_subtotal_with_masks=micro,halo_exchange_subtotal_with_masks=halo,
       excluded=['code','DSDs','tasks','stack','alignment outside metadata','additional halo control','matrix','solver state'],
       masks_removed_in_executable=False,compiled_fit=False,performance_claimed=False)
