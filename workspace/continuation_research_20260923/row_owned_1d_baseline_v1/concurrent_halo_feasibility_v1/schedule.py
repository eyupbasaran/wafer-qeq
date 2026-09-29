"""Pruned vertical row-block forwarding; host consistency, NOT device emulation."""
from collections import deque
import hashlib
import numpy as np


def need(ok, label):
    if not bool(ok): raise ValueError(label)


def bits_hash(a): return hashlib.sha256(np.asarray(a).tobytes()).hexdigest()


def packet_header(epoch, source_row, entries, rhs):
    need(1<=epoch<=65535 and 0<=source_row<32 and 1<=entries<=255 and rhs in (1,2),'Bounded packet header fields')
    return np.uint32((2<<30)|(epoch<<14)|((rhs-1)<<13)|(source_row<<8)|entries)


def check_header(word, epoch, source_row, entries, rhs):
    need(int(word)==int(packet_header(epoch,source_row,entries,rhs)),'Packet header agreement')


def topological_summary(graph):
    """All fair atomic-rendezvous orders can progress only if this DAG is acyclic."""
    indegree={node:0 for node in graph}; depth={node:1 for node in graph}
    for node,targets in graph.items():
        for target in targets:
            need(target in graph,'Every dependency target is a message event')
            indegree[target]+=1
    ready=deque(sorted(node for node,degree in indegree.items() if degree==0)); done=0
    while ready:
        node=ready.popleft(); done+=1
        for target in sorted(graph[node]):
            depth[target]=max(depth[target],depth[node]+1)
            indegree[target]-=1
            if indegree[target]==0:ready.append(target)
    need(done==len(graph),'Acyclic message dependencies: no callback/retirement cycle')
    return dict(acyclic=True,message_events=done,dependency_edges=sum(map(len,graph.values())),
        abstract_longest_message_dependency_chain=max(depth.values(),default=0),
        graph_is_finite_queue_or_timing_model=False)


def dependency_dag(s):
    """Independent static join: stream order plus BOTH-stream local-stage retirement."""
    graph={}; claims={}
    for owner in range(s.o):
        previous=set()
        for axis,limit in ((0,s.w-1),(1,s.h-1)):
            for k in range(limit):
                terminal=[]
                for send in (True,False):
                    pending=set(previous)
                    for state in (0,1):
                        req=s.request(owner,axis,k,send,state)
                        if req is None:continue
                        src,dst,cols=req; key=(axis,k,src,dst)
                        need(owner==(src if send else dst),'Descriptor endpoint owner')
                        claim=claims.setdefault(key,{})
                        need(send not in claim,'Exactly one sender and receiver')
                        claim[send]=tuple(map(int,cols))
                        graph.setdefault(key,set())
                        for pre in pending:graph.setdefault(pre,set()).add(key)
                        pending={key}
                    # An empty stream inherits its stage prerequisites, not a false completion.
                    terminal.append(pending)
                previous=terminal[0]|terminal[1]
    need(all(set(c)=={True,False} and c[True]==c[False] for c in claims.values()),
         'Every message has reciprocal ordered columns/extent, including skipped edges')
    result=topological_summary(graph)
    result.update(reciprocal_messages_verified=True,global_stage_barriers=0,
        covers_all_fair_orders_in_atomic_rendezvous_DAG=True,native_liveness_proven=False)
    return result


class Schedule:
    def __init__(self, demand, width, height, lanes=3):
        self.w, self.h, self.l = width, height, lanes
        self.o, self.n, self.row = width*height, width*height*lanes, width*lanes
        need(width>1 and height>1 and lanes>0, 'Nontrivial rectangular geometry')
        need(demand.dtype==np.bool_ and demand.shape==(self.o,self.n), 'Demand shape/type')
        self.demand=demand.copy()
        self.cols=[]; self.slots=[]; self.needsets={}; self.actions={}
        for owner in range(self.o):
            # Owned slots exist even when not used by any local matrix row.
            self.demand[owner,owner*lanes:(owner+1)*lanes]=True
            cols=np.flatnonzero(self.demand[owner]).astype('u2')
            self.cols.append(cols)
            slots=np.full(self.n,-1,dtype='i4'); slots[cols]=np.arange(len(cols))
            self.slots.append(slots)
        need(self.n<32767 and self.row<=255 and height<=32, 'Packed u16 action and header bounds')
        for x in range(width):
            owners=np.arange(x,self.o,width)
            for sy in range(height):
                block=self.demand[owners,sy*self.row:(sy+1)*self.row]
                prefix=np.logical_or.accumulate(block,axis=0)
                suffix=np.logical_or.accumulate(block[::-1],axis=0)[::-1]
                for y in range(height):
                    owner=y*width+x
                    if sy<y:
                        values=(np.flatnonzero(suffix[y])+sy*self.row).astype('u2')
                        fwd=suffix[y+1] if y+1<height else np.zeros(self.row,dtype=bool)
                        self._record(owner,sy,values,fwd)
                    elif sy>y:
                        values=(np.flatnonzero(prefix[y])+sy*self.row).astype('u2')
                        fwd=prefix[y-1] if y else np.zeros(self.row,dtype=bool)
                        self._record(owner,sy,values,fwd)

    def _record(self,owner,sy,values,fwd):
        self.needsets[owner,sy]=values
        slot=self.slots[owner][values]
        # Low15 bits: slot+1, or zero for transit-only. High bit: forward.
        action=(np.maximum(slot+1,0).astype('u2') | (fwd[values-sy*self.row].astype('u2')<<15))
        self.actions[owner,sy]=action

    def request(self,owner,axis,k,send,state):
        y,x=divmod(owner,self.w)
        if axis==0:
            if send and state==0: source=x-k; peer=owner+1; valid=x<self.w-1 and k<=x
            elif send: source=x+k; peer=owner-1; valid=x>0 and x+k<self.w
            elif state==0: source=x-k-1; peer=owner-1; valid=x>k
            else: source=x+k+1; peer=owner+1; valid=x+k+1<self.w
            if not valid:return None
            cols=np.arange((y*self.w+source)*self.l,(y*self.w+source+1)*self.l,dtype='u2')
            return (owner,peer,cols) if send else (peer,owner,cols)
        if send and state==0: sy=y-k; peer=owner+self.w; valid=y<self.h-1 and k<=y
        elif send: sy=y+k; peer=owner-self.w; valid=y>0 and y+k<self.h
        elif state==0: sy=y-k-1; peer=owner-self.w; valid=y>k
        else: sy=y+k+1; peer=owner+self.w; valid=y+k+1<self.h
        if not valid:return None
        src,dst=(owner,peer) if send else (peer,owner)
        cols=self.needsets[dst,sy]
        if not len(cols):return None
        return src,dst,cols

    def census(self,rhs):
        need(rhs in (1,2), 'Fixed RHS width')
        records=[]; payload=0; headers=0; vertical=0; rowmsgs=0; saturation=[]
        for owner in range(self.o):
            y,x=divmod(owner,self.w); s=len(self.cols[owner]); action_words=0; max_entries=0; initial=0
            for sy in range(self.h):
                if sy!=y: action_words+=len(self.actions[owner,sy])
            for k in range(self.h-1):
                for state in (0,1):
                    req=self.request(owner,1,k,True,state)
                    if req:
                        n=len(req[2]); payload+=rhs*n; headers+=1; vertical+=1
                        saturation.append(n/self.row); max_entries=max(max_entries,n)
                        if k==0:initial+=n
                    rec=self.request(owner,1,k,False,state)
                    if rec:max_entries=max(max_entries,len(rec[2]))
            for k in range(self.w-1):
                for state in (0,1):
                    req=self.request(owner,0,k,True,state)
                    if req:payload+=rhs*self.l; rowmsgs+=1
            persistent={
                'compact_values':4*rhs*s, 'compact_global_indices':2*s,
                'arrival_bitmap':4*((s+31)//32), 'physical_row_buffer':4*rhs*self.row,
                'initial_scatter_slots':2*self.row, 'initial_pack_indices':initial,
                'initial_pack_offsets_u16':6,
                'receive_scatter_forward_actions_u16':2*action_words,
                'receive_stage_offsets_u16':4*self.h,
                'application_state_explicit_budget':128,
            }
            # Uniform per-PE four-buffer capacity covers each direction at its local maximum.
            transient={'two_tx_two_rx_packets':16*(1+rhs*max_entries)}
            records.append(dict(owner=owner,xy=[x,y],compact_slots=s,remote_slots=s-self.l,
                action_entries=action_words,max_packet_entries=max_entries,
                persistent=persistent,transient=transient,
                proposed_exchange_bytes=sum(persistent.values())+sum(transient.values())))
        baseline_payload=rhs*self.n*(self.o-1)
        return dict(rhs=rhs,per_pe=records,payload_words=payload,header_words=headers,
            total_link_words=payload+headers,horizontal_messages=rowmsgs,vertical_messages=vertical,
            exact_allgather_payload_words=baseline_payload,exact_allgather_headers=0,
            payload_ratio=payload/baseline_payload,link_word_ratio=(payload+headers)/baseline_payload,
            vertical_union_fraction_min=min(saturation,default=0),
            vertical_union_fraction_mean=float(np.mean(saturation)) if saturation else 0,
            vertical_union_fraction_max=max(saturation,default=0),
            full_source_row_packets=sum(v==1 for v in saturation),
            stages_per_pe=self.w+self.h-2,global_stage_barriers=0,
            max_exchange_bytes=max(r['proposed_exchange_bytes'] for r in records),
            metadata_and_data_only=True,compiled_fit_proven=False,cycles_predicted=False)


class Simulation:
    """Atomic edge rendezvous plus independent callback completion; not flits."""
    def __init__(self,schedule,rhs):
        self.s=schedule; self.rhs=rhs; self.completed=0

    def run(self,source,epoch,receive_first=False):
        s=self.s; need(epoch==self.completed+1, 'Sequential reset epoch')
        need(source.dtype==np.dtype('u4') and source.shape==(s.n,self.rhs), 'Input bits shape/type')
        expected=source.copy(); expected[(expected&np.uint32(0x7fffffff))==0]=0
        rows=np.full((s.o,s.row,self.rhs),0xdeadbeef,dtype='u4')
        tags=np.full((s.o,s.row),-1,dtype='i4')
        halo=[np.full((len(c),self.rhs),0xdeadbeef,dtype='u4') for c in s.cols]
        seen=[np.zeros(len(c),dtype=bool) for c in s.cols]
        for owner in range(s.o):
            _,x=divmod(owner,s.w); ids=np.arange(owner*s.l,(owner+1)*s.l)
            rows[owner,x*s.l:(x+1)*s.l]=expected[ids]; tags[owner,x*s.l:(x+1)*s.l]=ids
        axis=[0]*s.o; stage=[0]*s.o; states=[[0,0] for _ in range(s.o)]
        retired=[[False,False] for _ in range(s.o)]
        rx=[{} for _ in range(s.o)]; tx=[{} for _ in range(s.o)]
        events=deque((t,o) for o in range(s.o) for t in (0,1)); sends={}; recvs={}
        counts=dict(events=0,messages=0,payload_words=0,header_words=0,finished=0,
                    scatter_words=0,pack_words=0,local_stage_skew=False)

        def scatter(owner,cols,data):
            slots=s.slots[owner][cols]; use=slots>=0; dst=slots[use]
            need(not seen[owner][dst].any(), 'No duplicate compact write')
            halo[owner][dst]=data[use]; seen[owner][dst]=True
            counts['scatter_words']+=int(use.sum())*self.rhs

        def prep(owner,oldrx):
            y,_=divmod(owner,s.w); tx[owner]={}; rx[owner]={}
            for direction in (0,1):
                req=s.request(owner,1,stage[owner],True,direction)
                if req is None:continue
                cols=req[2]; sy=int(cols[0])//s.row
                if sy==y:
                    need(np.array_equal(tags[owner],np.arange(y*s.row,(y+1)*s.row)), 'Row buffer complete before vertical start')
                    data=rows[owner,cols-y*s.row].copy()
                else:
                    need(direction in oldrx, 'Forward only an arrived previous-stage packet')
                    oldcols,olddata=oldrx[direction]
                    action=s.actions[owner,sy]; keep=(action&0x8000)!=0
                    need(np.array_equal(oldcols[keep],cols), 'Forward subset exactly matches downstream union')
                    data=olddata[keep].copy()
                tx[owner][direction]=(cols.copy(),data)
                counts['pack_words']+=len(cols)*self.rhs

        def issue(owner,task,state,req):
            src,dst,cols=req; edge=(src,dst); own=sends if task==0 else recvs
            need(edge not in own,'At most one outstanding descriptor per edge and stream')
            own[edge]=(owner,axis[owner],stage[owner],state,cols)
            if edge not in sends or edge not in recvs:return
            so,sa,sk,ss,sc=sends.pop(edge); ro,ra,rk,rs,rc=recvs.pop(edge)
            need(sa==ra and sk==rk and np.array_equal(sc,rc), 'Reciprocal axis/stage/header/extent across local skew')
            if sa==0:
                y=src//s.w; offset=sc-y*s.row
                need(np.array_equal(tags[src,offset],sc), 'Horizontal send after source arrival')
                need(np.all(tags[dst,offset]<0), 'No duplicate row write')
                rows[dst,offset]=rows[src,offset]; tags[dst,offset]=sc
            else:
                tc,data=tx[src][ss]
                need(np.array_equal(tc,sc), 'TX buffer not clobbered')
                need(rs not in rx[dst], 'One RX packet per direction')
                # Header is conceptual exact epoch/source row/count, no arithmetic payload conversion.
                header=packet_header(epoch,int(sc[0])//s.row,len(sc),self.rhs)
                check_header(header,epoch,int(rc[0])//s.row,len(rc),self.rhs)
                rx[dst][rs]=(sc.copy(),data.copy()); counts['header_words']+=1
            counts['messages']+=1; counts['payload_words']+=len(sc)*self.rhs
            callbacks=((1,dst),(0,src)) if receive_first else ((0,src),(1,dst))
            events.extend(callbacks)

        while events:
            task,owner=events.popleft(); counts['events']+=1
            need(counts['events']<=20*s.o*(s.w+s.h), 'Bounded events')
            need(axis[owner] in (0,1), 'No post-completion callback')
            if task<2:
                need(not retired[owner][task], 'No duplicate stream retirement')
                state=states[owner][task]
                if state<2:
                    states[owner][task]+=1
                    req=s.request(owner,axis[owner],stage[owner],task==0,state)
                    if req is None:events.append((task,owner))
                    else:issue(owner,task,state,req)
                else:
                    need(state==2,'Two directions per stream'); retired[owner][task]=True
                    if all(retired[owner]):events.append((2,owner))
            else:
                need(all(retired[owner]), 'Pack/scatter only after BOTH streams retire')
                oldrx=rx[owner]
                if axis[owner]==1:
                    for cols,data in oldrx.values():scatter(owner,cols,data)
                stage[owner]+=1
                if axis[owner]==0 and stage[owner]==s.w-1:
                    y=owner//s.w; cols=np.arange(y*s.row,(y+1)*s.row,dtype='u2')
                    need(np.array_equal(tags[owner],cols), 'All row words received')
                    scatter(owner,cols,rows[owner]); axis[owner]=1; stage[owner]=0
                elif axis[owner]==1 and stage[owner]==s.h-1:
                    need(seen[owner].all(), 'Complete demand coverage')
                    need(np.array_equal(halo[owner],expected[s.cols[owner]]), 'Every demanded word bitwise correct')
                    axis[owner]=2; counts['finished']+=1; continue
                if axis[owner]==1:prep(owner,oldrx)
                states[owner]=[0,0]; retired[owner]=[False,False]
                events.extend(((0,owner),(1,owner)))
                if not counts['local_stage_skew']:
                    counts['local_stage_skew']=len(set(zip(axis,stage)))>1
        need(not sends and not recvs and counts['finished']==s.o, 'No quiescent unfinished schedule')
        census=s.census(self.rhs)
        need(counts['payload_words']==census['payload_words'] and counts['header_words']==census['header_words'], 'Independent ledger join')
        self.completed=epoch
        return dict(epoch=epoch,receive_first=receive_first,input_bits_sha256=bits_hash(source),
            compact_output_sha256=bits_hash(np.concatenate(halo)),all_demanded_bits_equal=True,
            sdk_execution=False,finite_queue_model=False,performance_claimed=False,**counts)
