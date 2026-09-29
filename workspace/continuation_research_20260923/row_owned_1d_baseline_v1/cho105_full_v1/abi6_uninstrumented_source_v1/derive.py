"""Remove only QFP simulation prints from the exact accepted ABI6 source."""
import argparse,difflib,hashlib,json,re
from pathlib import Path
HERE=Path(__file__).resolve().parent;PARENT=HERE.parent/'source_tools/candidate-abi6-v1'
PARENT_SHA='efebf952523537f6e283cb9e55fdac2b38bbb628e3aea7cbc274c1e9cfbbd173'
KERNEL_SHA='7ce9288dea9049998df6c8dba1a87ad338c811a92eaeff749d557692bfbbf12d'
BEGIN=b'// QFP-BEGIN root simulator progress; no state mutation or fabric traffic.'
END=b'// QFP-END root simulator progress.'
CALL=re.compile(rb'qfp_root\([^\n;]+\);')
def need(v,s):
    if not v:raise ValueError(s)
def ident(b):return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def transform(raw):
    need(ident(raw)['sha256']==KERNEL_SHA,'Exact source kernel')
    need(raw.count(BEGIN)==raw.count(END)==1,'Unique print helper block')
    start=raw.index(BEGIN);end=raw.index(END)+len(END)
    need(raw[end:end+2]==b'\r\n' or raw[end:end+1]==b'\n','Exact helper trailing newline')
    end+=2 if raw[end:end+2]==b'\r\n' else 1;block=raw[start:end]
    out=raw[:start]+raw[end:];edits=[dict(before=block.decode(),after='',original_offset=start)]
    calls=0
    for line in out.splitlines(True):
        found=CALL.findall(line)
        if not found:continue
        need(len(found)==1,'Exactly one side-effect-free print call on each changed line')
        call=found[0];replacement=line.replace(call,b'',1)
        if not replacement.strip():replacement=b''
        need(out.count(line)==1,'Unique changed line')
        edits.append(dict(before=line.decode(),after=replacement.decode(),original_offset=raw.index(line)))
        out=out.replace(line,replacement,1);calls+=1
    need(calls==12 and b'qfp_' not in out and b'<simprint>' not in out,'Exactly twelve calls and helper removed')
    # Reconstruct by original byte offsets, not by ambiguous blank insertions.
    reconstructed=[];cursor=0;position=0
    for edit in sorted(edits,key=lambda e:e['original_offset']):
        off=edit['original_offset'];old=edit['before'].encode();new=edit['after'].encode()
        count=off-cursor;reconstructed.append(out[position:position+count]);position+=count
        need(out[position:position+len(new)]==new,'Exact removal map');reconstructed.append(old);position+=len(new);cursor=off+len(old)
    reconstructed.append(out[position:]);need(b''.join(reconstructed)==raw,'Inverse removal map restores exact source')
    return out,edits
def collect():
    raw=(PARENT/'manifest.json').read_bytes();need(ident(raw)['sha256']==PARENT_SHA,'Exact ABI6 candidate manifest');meta=json.loads(raw)
    sources={p.relative_to(PARENT/'source').as_posix():p.read_bytes() for p in (PARENT/'source').rglob('*') if p.is_file()}
    need(len(sources)==39 and {n:ident(b) for n,b in sources.items()}==meta['sources'],'Complete exact source inventory')
    kernel,edits=transform(sources['kernel.csl']);return meta,sources,kernel,edits
def prepare(out):
    meta,sources,kernel,edits=collect();test=json.loads((HERE/'tests-v2/result.json').read_bytes());need(test['passed'] and test['known_terminated'] and test['returncode']==0,'Bounded source tests')
    out=Path(out);out.mkdir();delta=''.join(difflib.unified_diff(sources['kernel.csl'].decode().splitlines(True),kernel.decode().splitlines(True),fromfile='accepted-ABI6-QFP/kernel.csl',tofile='uninstrumented-preview/kernel.csl'))
    report=dict(schema='cho105-ABI6-QFP-removal-source-preview-v1',status='PASS_LOCAL_SOURCE_PREVIEW_ONLY',parent_manifest_sha256=PARENT_SHA,
        kernel=ident(kernel),layout=ident(sources['layout.csl']),unchanged_other_source_files=38,removed_calls=12,removed_simprint_imports=1,
        unchanged_numerical_state_arithmetic=True,unchanged_clocks=True,ABI=6,preview_only=True,complete_candidate=False,
        native_execution=False,native_endpoint_accepted=False,timing_qualified=False,edits=edits,
        files={n:ident((HERE/n).read_bytes()) for n in ('derive.py','test_source.py','PLAN.md','tests-v2/result.json')})
    for n,b in {'kernel.csl':kernel,'layout.csl':sources['layout.csl'],'changes.diff':delta.encode(),'manifest.json':(json.dumps(report,indent=2)+'\n').encode()}.items():
        with (out/n).open('xb') as f:f.write(b)
    collect();print(json.dumps(dict(status=report['status'],manifest=ident((out/'manifest.json').read_bytes()))))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);prepare(p.parse_args().output)
