"""Offline copy/order model, not SDK, timing, router, or instruction emulation."""
import argparse
from collections import deque
import hashlib
import json
from pathlib import Path
import random
import sys
sys.dont_write_bytecode=True
import numpy as np


def need(ok,label):
    if not bool(ok):raise ValueError(label)


def sha(a):return hashlib.sha256(a.tobytes()).hexdigest()


class Retirement:
    """One local stage; duplicate callbacks cannot count as the other stream."""
    def __init__(self):self.send=False;self.recv=False;self.pending=False
    def retire(self,send):
        need(not self.pending,'No callback after stage scheduled')
        need(not (self.send if send else self.recv),'No duplicate stream retirement')
        if send:self.send=True
        else:self.recv=True
        self.pending=self.send and self.recv
        return self.pending


def request(w,h,owner,axis,k,send,state):
    """Return (directed edge, global word base, extent), or a boundary no-op."""
    y,x=divmod(owner,w)
    if axis==1:
        length=3
        if send and state==0:
            return ((owner,owner+1),3*(w*y+x-k),length) if x<w-1 and k<=x else None
        if send and state==1:
            return ((owner,owner-1),3*(w*y+x+k),length) if x>0 and x+k<w else None
        if not send and state==0:
            return ((owner-1,owner),3*(w*y+x-k-1),length) if x>k else None
        if not send and state==1:
            return ((owner+1,owner),3*(w*y+x+k+1),length) if x+k+1<w else None
    elif axis==2:
        length=3*w
        if send and state==0:
            return ((owner,owner+w),length*(y-k),length) if y<h-1 and k<=y else None
        if send and state==1:
            return ((owner,owner-w),length*(y+k),length) if y>0 and y+k<h else None
        if not send and state==0:
            return ((owner-w,owner),length*(y-k-1),length) if y>k else None
        if not send and state==1:
            return ((owner+w,owner),length*(y+k+1),length) if y+k+1<h else None
    raise ValueError('Known axis and stream state')


def inputs(w,h,epoch):
    owners=w*h;v=np.arange(3*owners,dtype='u4').reshape(owners,3)
    bits=np.uint32(0x3f000000)+(v*17+np.uint32(epoch*7919))
    bits[::2]^=np.uint32(0x80000000)
    # Corners, row boundaries, both signed zeros and changed values between epochs.
    for owner in (0,w-1,w,owners-w,owners-1):
        bits[owner,0]=np.uint32(0x80000000 if (owner+epoch)%2 else 0)
        bits[owner,1]=np.uint32(0 if (owner+epoch)%2 else 0x80000000)
    return bits


class Simulation:
    def __init__(self,w,h,policy):
        need(w>1 and h>1,'Two nontrivial dimensions')
        self.w=w;self.h=h;self.o=w*h;self.n=3*self.o;self.policy=policy
        self.data=np.zeros((self.o,self.n),dtype='u4')
        self.tags=np.full((self.o,self.n),-1,dtype='i4')
        self.completed=np.zeros(self.o,dtype='u4')
        self.random=random.Random(int(policy.rsplit('_',1)[1])) if policy.startswith('random_') else None

    def run_epoch(self,source,epoch):
        need(source.shape==(self.o,3) and source.dtype==np.dtype('u4'),'Three explicit owner words')
        need(np.all(self.completed==epoch-1),'Sequential repeated epochs')
        expected=source.reshape(self.n).copy();expected[(expected&np.uint32(0x7fffffff))==0]=0
        self.data.fill(0);self.tags.fill(-1)
        for owner in range(self.o):
            base=3*owner;self.data[owner,base:base+3]=expected[base:base+3]
            self.tags[owner,base:base+3]=np.arange(base,base+3)
        axis=[1]*self.o;stage=[0]*self.o;send_state=[0]*self.o;recv_state=[0]*self.o
        retired=[Retirement() for _ in range(self.o)];stages=np.zeros((self.o,2),dtype='u4')
        self.events=[] if self.random else deque();sends={};recvs={}
        counts=dict(events=0,messages=0,payload_words=0,horizontal_messages=0,vertical_messages=0,
            send_retired_first=0,receive_retired_first=0,completed_owners=0)
        row_live=self.o;column_live=0;row_stage_skew=False;axes_overlap=False
        def push(task,owner):self.events.append((task,owner))
        def push_callbacks(src,dst):
            order=((0,src),(1,dst)) if self.policy!='fifo_recv_first' else ((1,dst),(0,src))
            for task,owner in order:push(task,owner)
        def issue(desc,send):
            edge,base,length=desc
            need(0<=base and base+length<=self.n,'Bounded contiguous descriptor')
            own=sends if send else recvs;other=recvs if send else sends
            need(edge not in own,'One outstanding descriptor per directed stream')
            own[edge]=(base,length)
            if edge not in other:return
            sb,sl=sends.pop(edge);rb,rl=recvs.pop(edge)
            need((sb,sl)==(rb,rl),'Send/receive owner and extent agree without stage barrier')
            src,dst=edge;word_ids=np.arange(sb,sb+sl)
            need(np.array_equal(self.tags[src,sb:sb+sl],word_ids),'Every sent word already arrived from its correct owner')
            need(np.all(self.tags[dst,sb:sb+sl]==-1),'Every remote word written exactly once')
            self.data[dst,sb:sb+sl]=self.data[src,sb:sb+sl]
            self.tags[dst,sb:sb+sl]=self.tags[src,sb:sb+sl]
            counts['messages']+=1;counts['payload_words']+=sl
            counts['horizontal_messages' if sl==3 else 'vertical_messages']+=1
            push_callbacks(src,dst)
        for owner in range(self.o):push(0,owner);push(1,owner)
        cap=20*self.o*(self.w+self.h)
        while self.events:
            if self.random:
                index=self.random.randrange(len(self.events));self.events[index],self.events[-1]=self.events[-1],self.events[index]
                task,owner=self.events.pop()
            else:task,owner=self.events.popleft()
            counts['events']+=1;need(counts['events']<=cap,'Finite event bound')
            need(axis[owner] in (1,2),'No event after local gather completion')
            if task in (0,1):
                send=task==0;states=send_state if send else recv_state
                need(not retired[owner].pending and not (retired[owner].send if send else retired[owner].recv),'Stream callback must still be live')
                state=states[owner]
                if state<2:
                    states[owner]+=1;desc=request(self.w,self.h,owner,axis[owner],stage[owner],send,state)
                    if desc is None:push(task,owner)
                    else:issue(desc,send)
                else:
                    need(state==2,'Two directional operations before retirement')
                    if not retired[owner].send and not retired[owner].recv:
                        counts['send_retired_first' if send else 'receive_retired_first']+=1
                    if retired[owner].retire(send):push(2,owner)
            else:
                need(task==2 and retired[owner].pending and retired[owner].send and retired[owner].recv,'Both streams retired before stage advancement')
                stages[owner,axis[owner]-1]+=1;stage[owner]+=1
                if axis[owner]==1 and stage[owner]==self.w-1:
                    axis[owner]=2;stage[owner]=0;row_live-=1;column_live+=1
                elif axis[owner]==2 and stage[owner]==self.h-1:
                    need(tuple(stages[owner])==(self.w-1,self.h-1),'Exact local stage census')
                    axis[owner]=0;column_live-=1;self.completed[owner]+=1;counts['completed_owners']+=1
                    continue
                need(stage[owner]<(self.w-1 if axis[owner]==1 else self.h-1),'No excess stage')
                retired[owner]=Retirement();send_state[owner]=recv_state[owner]=0
                push(0,owner);push(1,owner)
                axes_overlap|=row_live>0 and column_live>0
                if not row_stage_skew and row_live==self.o:row_stage_skew=len(set(stage))>1
        need(not sends and not recvs and counts['completed_owners']==self.o,'No deadlock, unfinished messages, or missing completion')
        need(np.all(self.completed==epoch) and np.all(stages[:,0]==self.w-1) and np.all(stages[:,1]==self.h-1),'All owner epochs/stages complete once')
        need(np.all(self.tags==np.arange(self.n)),'Complete owner identity on every replica')
        need(np.all(self.data==expected),'All replicas equal all normalized input words bitwise')
        need(counts['payload_words']==self.n*(self.o-1),'Exact full-replication payload ledger')
        need(counts['send_retired_first']+counts['receive_retired_first']==self.o*(self.w+self.h-2),'Exactly one retirement order per stage')
        return dict(epoch=epoch,input_sha256=sha(source),expected_vector_sha256=sha(expected),all_replica_sha256=sha(self.data),
            all_owner_bits_equal=True,all_owner_tags_equal=True,row_stage_skew_observed=row_stage_skew,
            row_and_column_overlap_observed=axes_overlap,**counts)


def run(output):
    output=Path(output);need(not output.exists(),'Fresh model evidence directory')
    records=[]
    for policy in ('fifo_send_first','fifo_recv_first','random_17','random_43'):
        model=Simulation(40,25,policy);epochs=[]
        for epoch in (1,2):epochs.append(model.run_epoch(inputs(40,25,epoch),epoch))
        need(epochs[0]['input_sha256']!=epochs[1]['input_sha256'],'Distinct repeated owner words')
        records.append(dict(policy=policy,epochs=epochs))
    need(any(e['row_and_column_overlap_observed'] for r in records for e in r['epochs']),'Exercise asynchronous axis overlap')
    result=dict(status='PASS_OFFLINE_EXCHANGE_ORDER_MODEL_ONLY',width=40,height=25,owners=1000,words_per_owner=3,
        policies=records,source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        complete_replicas_checked_per_epoch=1000,words_checked_per_epoch=3000000,
        callback_order_model='Separate independently scheduled send/receive completion callbacks; no global stage barrier',
        abstraction='Atomic matching message copies with rendezvous backpressure; not flit/router/queue-depth/instruction emulation',
        exhaustive_all_schedules=False,sdk_execution=False,native_correctness_proven=False,performance_claimed=False)
    output.mkdir()
    with (output/'result.json').open('x') as f:json.dump(result,f,indent=2)
    print(json.dumps(result,indent=2))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);run(p.parse_args().output)
