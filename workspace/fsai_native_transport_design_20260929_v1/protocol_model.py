"""Application-level packet/cache state model, NOT SDK or fabric emulation.

Events are the expected SDK completion events. Native task22 cannot carry the
abstract event identity; arbitrary late/spurious native activation is NOT proven
safe by this model. Header corruption/oversized SDK receives are also excluded.
"""
P=35
N=105
MAX_PRODUCT_EPOCH=402

def require(ok,message):
    if not ok:raise ValueError(message)

def packet(epoch,kind,phase,purpose,source,dest,words):
    require(1<=epoch<=MAX_PRODUCT_EPOCH and kind in (4,5),'Product epoch/kind')
    require(0<=phase<220 and purpose in (0,1),'Phase/purpose')
    require(0<=source<P and 0<=dest<P and source!=dest,'Endpoints')
    require(len(words)==3 and all(0<=x<=0xffffffff for x in words),'Three u32 values')
    return [(epoch<<16)|(kind<<10)|source,(phase<<16)|(purpose<<8)|dest,*words]

class Gather:
    def __init__(self,groups,epoch,kind,purpose,operands):
        require(len(operands)==N,'All original-order input words')
        self.groups=groups;self.epoch=epoch;self.kind=kind;self.purpose=purpose
        self.operands=tuple(operands);self.cache=[[None]*N for _ in range(P)]
        self.seen=[{owner} for owner in range(P)]
        self.expected=[{owner} for owner in range(P)]
        for group in groups:
            for source,dest in group:self.expected[dest].add(source)
        for owner in range(P):self.cache[owner][3*owner:3*owner+3]=self.operands[3*owner:3*owner+3]
        self.phase=-1;self.pending={};self.done=False;self.joins=[];self.received=0;self.sent=0;self.errors=0

    def begin(self,phase):
        require(not self.done and not self.pending and phase==self.phase+1,'Drain and ordered phase transition')
        require(phase==len(self.joins),'Previous common join required')
        require(phase<len(self.groups),'Phase range')
        self.phase=phase
        for source,dest in self.groups[phase]:
            require(source not in self.pending and dest not in self.pending,'At most one local role')
            self.pending[source]=('send',dest)
            self.pending[dest]=('recv',source)
        self.sent=self.received=0

    def receive(self,owner,words):
        require(owner in self.pending and self.pending[owner][0]=='recv','Armed receive required')
        source=self.pending[owner][1]
        expected=packet(self.epoch,self.kind,self.phase,self.purpose,source,owner,[0,0,0])
        valid=(len(words)==5 and words[:2]==expected[:2] and
            all(0<=w<=0xffffffff and (w&0x7f800000)!=0x7f800000 for w in words[2:]) and
            source not in self.seen[owner])
        if valid:
            self.cache[owner][source*3:source*3+3]=words[2:]
            self.seen[owner].add(source)
        else:self.errors+=1
        # Complete/count physical reception even on invalid application content.
        # Predetermined following traffic may drain; acceptance remains false.
        del self.pending[owner];self.received+=1
        return valid

    def send_done(self,owner):
        require(owner in self.pending and self.pending[owner][0]=='send','Armed send required')
        del self.pending[owner];self.sent+=1

    def join(self):
        require(not self.pending,'No local async buffer release before all completions')
        require(len(self.joins)==self.phase,'Exactly one common join')
        count=len(self.groups[self.phase])
        require(self.sent==self.received==count,'Common census must match')
        self.joins.append((self.sent,self.received,self.errors))

    def finish(self):
        require(not self.done and len(self.joins)==len(self.groups) and not self.pending,'Every phase completed')
        require(self.errors==0,'Sticky packet error prevents acceptance after drain')
        require(self.seen==self.expected,'Exact source-owner coverage')
        self.done=True
        return self.cache

def execute(groups,epoch,kind,purpose,operands,reverse=False):
    machine=Gather(groups,epoch,kind,purpose,operands)
    for phase,group in enumerate(groups):
        machine.begin(phase)
        events=[]
        for source,dest in group:
            words=packet(epoch,kind,phase,purpose,source,dest,list(operands[3*source:3*source+3]))
            events += [('recv',dest,words),('send',source,None)]
        for role,owner,words in (reversed(events) if reverse else events):
            if role=='recv':machine.receive(owner,words)
            else:machine.send_done(owner)
        machine.join()
    machine.finish()
    return machine
