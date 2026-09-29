"""Bounded ELF64LE initialized-object reader; no SDK or execution capability."""
import hashlib,re,struct
def need(ok,msg):
    if not ok:raise ValueError(msg)
def canonical(name):return re.sub(r'^\$\$csl_base_address\$\$[0-9]+\$\$','',name)
class ELF:
    def __init__(self,data):
        self.data=data
        need(len(data)>=64 and data[:6]==b'\x7fELF\x02\x01','ELF64 little endian')
        h=struct.unpack_from('<HHIQQQIHHHHHH',data,16)
        _,_,ver,_,poff,soff,_,eh,ps,pn,ss,sn,ni=h
        need(ver==1 and eh==64 and ps==56 and ss==64 and pn>0 and sn>0,'Header shape')
        need(poff>=64 and soff>=64 and poff+ps*pn<=len(data) and soff+ss*sn<=len(data),'Table bounds')
        self.sections=[struct.unpack_from('<IIQQQQIIQQ',data,soff+ss*i) for i in range(sn)]
        self.loads=[struct.unpack_from('<IIQQQQQQ',data,poff+ps*i) for i in range(pn)]
        for s in self.sections:need(s[1]==8 or s[4]+s[5]<=len(data),'Section payload bound')
        for p in self.loads:need(p[2]+p[5]<=len(data) and (p[0]!=1 or p[5]<=p[6]),'PT_LOAD bound')
        need(0<ni<sn and self.sections[ni][1]==3,'Section names table')
        self.names=self.section_bytes(self.sections[ni]);self.symbols=[]
        for s in self.sections:
            if s[1]!=2:continue
            need(s[9]==24 and s[5]%24==0 and 0<s[6]<sn and self.sections[s[6]][1]==3,'Symtab shape')
            strings=self.section_bytes(self.sections[s[6]])
            for at in range(s[4],s[4]+s[5],24):
                idx,info,other,sec,addr,size=struct.unpack_from('<IBBHQQ',data,at)
                name=self.string(strings,idx)
                self.symbols.append(dict(name=name,canonical=canonical(name),kind=info&15,section=sec,address=addr,bytes=size))
    def section_bytes(self,s):return self.data[s[4]:s[4]+s[5]]
    @staticmethod
    def string(data,i):
        need(0<=i<len(data) and b'\0' in data[i:],'String bound')
        return data[i:].split(b'\0',1)[0].decode('utf8')
    def object(self,name,expected_bytes):
        found=[s for s in self.symbols if s['canonical']==name]
        need(len(found)==1,'Unique object '+name);sym=found[0]
        need(sym['kind']==1 and sym['bytes']==expected_bytes and 0<sym['section']<len(self.sections),'Object size/type '+name)
        s=self.sections[sym['section']];a=sym['address'];n=sym['bytes']
        need(s[1] in (1,8) and s[2]&3==3 and s[3]<=a and a+n<=s[3]+s[5]<=48128,'Writable allocated SRAM object '+name)
        covering=[p for p in self.loads if p[0]==1 and p[3]<=a and a+n<=p[3]+p[6]]
        need(covering,'PT_LOAD covers object '+name);payloads=[]
        for p in covering:
            relative=a-p[3];file_count=max(0,min(n,p[5]-relative))
            payload=self.data[p[2]+relative:p[2]+relative+file_count]+bytes(n-file_count)
            need(len(payload)==n,'Complete initialized bytes '+name)
            if s[1]==1:need(file_count==n and s[4]+a-s[3]==p[2]+relative,'PROGBITS section/load agreement '+name)
            else:need(a>=p[3]+p[5],'NOBITS zero-fill tail '+name)
            payloads.append(payload)
        need(all(b==payloads[0] for b in payloads),'Identical repeated load payload '+name)
        return payloads[0],dict(**sym,section_name=self.string(self.names,s[0]),section_type=s[1],
            sha256=hashlib.sha256(payloads[0]).hexdigest(),
            load_destination_tokens=sorted({hex(p[4]) for p in covering}),
            initialization='file-backed' if s[1]==1 else 'PT_LOAD-zero-fill')
    def functions(self):
        out=[]
        for s in self.symbols:
            if s['kind']==2 and s['bytes'] and 0<s['section']<len(self.sections):
                section=self.sections[s['section']]
                if section[2]&6==6 and section[3]<=s['address'] and s['address']+s['bytes']<=section[3]+section[5]:out.append(s)
        return out
