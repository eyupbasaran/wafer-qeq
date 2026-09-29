"""Read-only DWARF4 line attribution of retained legacy mode-1 source.

Attribution is not a compiler size delta or a proof that instructions can be
removed independently. All original ELF bytes are authenticated before use.
"""
import json
from pathlib import Path
import struct
import zlib

import analyze as a


class Reader:
    def __init__(self, data): self.data, self.at = data, 0
    def take(self, n):
        a.need(0 <= n <= len(self.data)-self.at, 'Reader bounds')
        r=self.data[self.at:self.at+n]; self.at+=n; return r
    def byte(self): return self.take(1)[0]
    def leb(self, signed=False):
        v=shift=0
        while True:
            b=self.byte();v|=(b&127)<<shift;shift+=7
            a.need(shift <= 70, 'LEB bound')
            if not b&128: break
        return v-(1<<shift) if signed and b&64 else v
    def string(self):
        end=self.data.index(b'\0',self.at);return self.take(end-self.at+1)[:-1].decode()


def line_section(raw):
    h=struct.unpack_from('<HHIQQQIHHHHHH',raw,16)
    ss=[struct.unpack_from('<IIQQQQIIQQ',raw,h[5]+h[10]*i) for i in range(h[11])]
    ns=ss[h[12]];names=raw[ns[4]:ns[4]+ns[5]]
    sec=next(s for s in ss if names[s[0]:].split(b'\0',1)[0]==b'.debug_line')
    d=raw[sec[4]:sec[4]+sec[5]]
    if sec[2]&2048:
        kind,_,size,align=struct.unpack_from('<IIQQ',d)
        a.need(kind==1,'zlib compression');d=zlib.decompress(d[24:]);a.need(len(d)==size,'Uncompressed length')
    return d


def parse_lines(data):
    r=Reader(data); allrows=[]; files=[]
    while r.at < len(data):
        length=struct.unpack('<I',r.take(4))[0];end=r.at+length
        version=struct.unpack('<H',r.take(2))[0];a.need(version==4,'DWARF4')
        hl=struct.unpack('<I',r.take(4))[0];he=r.at+hl
        min_ins=r.byte();max_ops=r.byte();default_stmt=r.byte()
        line_base=struct.unpack('<b',r.take(1))[0];line_range=r.byte();opcode_base=r.byte()
        a.need(max_ops==1,'One operation per instruction')
        standard=[0]+list(r.take(opcode_base-1))
        dirs=['']
        while True:
            v=r.string()
            if not v: break
            dirs.append(v)
        unit_files=['']
        while True:
            v=r.string()
            if not v: break
            di=r.leb();r.leb();r.leb();a.need(di<len(dirs),'Directory index')
            unit_files.append((dirs[di]+'/'+v) if dirs[di] else v)
        a.need(r.at==he,'Exact line header')
        address=0;line=1;file=1
        while r.at<end:
            op=r.byte()
            if op==0:
                n=r.leb();subend=r.at+n;sub=r.byte()
                if sub==1:
                    allrows.append(dict(address=address,line=line,file=unit_files[file],end=True))
                    address=0;line=1;file=1
                elif sub==2:
                    address=int.from_bytes(r.take(n-1),'little')
                elif sub==3:
                    v=r.string();di=r.leb();r.leb();r.leb();unit_files.append(dirs[di]+'/'+v)
                elif sub==4: r.leb()
                else: r.take(subend-r.at)
                a.need(r.at==subend,'Exact extended opcode')
            elif op<opcode_base:
                if op==1: allrows.append(dict(address=address,line=line,file=unit_files[file],end=False))
                elif op==2: address+=r.leb()*min_ins
                elif op==3: line+=r.leb(True)
                elif op==4: file=r.leb()
                elif op==5: r.leb()
                elif op in (6,7,10,11): pass
                elif op==8: address+=((255-opcode_base)//line_range)*min_ins
                elif op==9: address+=struct.unpack('<H',r.take(2))[0]
                elif op==12: r.leb()
                else:
                    for _ in range(standard[op]): r.leb()
            else:
                x=op-opcode_base;address+=(x//line_range)*min_ins;line+=line_base+x%line_range
                allrows.append(dict(address=address,line=line,file=unit_files[file],end=False))
            a.need(0<file<len(unit_files),'File index')
        a.need(r.at==end,'Exact line unit')
        files.extend(unit_files[1:])
    intervals=[]
    for first,second in zip(allrows,allrows[1:]):
        if first['end']:continue
        a.need(second['address']>=first['address'],'Monotonic line sequence')
        if second['address']>first['address']:
            intervals.append({**first,'end_address':second['address'],'bytes':second['address']-first['address']})
    return intervals, sorted(set(files))


def main():
    out=a.HERE/'legacy-line-attribution-v1.json';a.need(not out.exists(),'Fresh attribution capture')
    audit=json.loads(a.pinned(a.AUDIT,a.AUDIT_SHA)); images=[]
    for im in audit['images']:
        raw=a.pinned(a.BUILD/im['file'],im['sha256']); spans,files=parse_lines(line_section(raw))
        exclusive=[]
        for s in spans:
            if s['file'].endswith('/kernel.csl') and 547<=s['line']<=557:
                exclusive.append({**s,'reason':'unreachable_Q_READY_dispatch'})
            elif s['file'].endswith('/hypersparse_spmv/pe.csl') and (
                    2233<=s['line']<=2262 or 2277<=s['line']<=2400 or s['line']==2267):
                exclusive.append({**s,'reason':'ordered_only_body_or_packet_reset'})
        unique=set()
        for s in exclusive: unique.update(range(s['address'],s['end_address']))
        images.append(dict(file=im['file'],owner=im['owner'],sha256=im['sha256'],
                           attributed_unique_bytes=len(unique),exclusive_intervals=exclusive,
                           all_line_intervals=spans,files=files))
    result=dict(schema='actual-cho105-legacy-source-line-attribution-v1',images=images,
                script=a.ident(Path(__file__).read_bytes()),audit_sha256=a.AUDIT_SHA,
                warning='DWARF instruction-source attribution only. Not a proven code-size saving, source-independent dead-code proof, or future fit certificate.',
                compiler_invocations=0,runtime_sessions=0)
    with out.open('x') as f:json.dump(result,f,indent=2,allow_nan=False)
    print(json.dumps(dict(path=str(out),sha256=a.ident(out.read_bytes())['sha256'],
                          min=min(x['attributed_unique_bytes'] for x in images),
                          max=max(x['attributed_unique_bytes'] for x in images),
                          owners=[dict(owner=x['owner'],bytes=x['attributed_unique_bytes']) for x in images]),indent=2))


if __name__=='__main__':main()
