"""Exclusive source-only reserved-identifier correction; no numerical changes."""
import difflib,hashlib,json,re
from pathlib import Path
HERE=Path(__file__).resolve().parent
BASE=HERE.parent;PARENT=BASE/'candidate-v1';OUTPUT=BASE/'candidate-v2'
PARENT_SHA='cb0517298b9806fd74fda8a41fd2e1a902fee86f496f02f786981d299f98386c'
KERNEL_SHA='9322cec72039ba58908b7525a53fb1011bf754785dfcb44dde3e7fbd44d49a6c'
def need(v,s):
    if not v:raise ValueError(s)
def identity(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def collect():
    raw=(PARENT/'manifest.json').read_bytes();need(identity(raw)['sha256']==PARENT_SHA,'Frozen failed-compile source candidate')
    meta=json.loads(raw);sources={}
    actual={p.relative_to(PARENT/'source').as_posix() for p in (PARENT/'source').rglob('*') if p.is_file()}
    need(actual==set(meta['sources']),'Closed original39-source inventory')
    for n,pin in meta['sources'].items():
        raw=(PARENT/'source'/n).read_bytes();need(identity(raw)==pin,'Preserved source '+n);sources[n]=raw
    hits={n:len(re.findall(rb'\bpacked\b',raw)) for n,raw in sources.items() if re.search(rb'\bpacked\b',raw)}
    need(hits=={'kernel.csl':2},'Exactly two reserved-identifier occurrences in complete source')
    old=sources['kernel.csl'];need(identity(old)['sha256']==KERNEL_SHA,'Original paired kernel')
    before=b'fn source_lane(packed: u16) u16 {\n    return if (operator_mask == 2) @as(u16, 1) else packed;\n}'
    need(old.count(before)==1 and b'packed_index' not in old,'Unique exact function and fresh identifier')
    new=re.sub(rb'\bpacked\b',b'packed_index',old)
    need(new.replace(b'packed_index',b'packed')==old,'Identifier-only reversible correction')
    sources['kernel.csl']=new
    carried={}
    for n,pin in meta['carried_parent_files'].items():
        raw=(PARENT/n).read_bytes();need(identity(raw)==pin,'Unchanged carried matrix '+n);carried[n]=raw
    result=dict(meta,sources={n:identity(v) for n,v in sources.items()},
        identifier_correction=dict(parent_manifest_sha256=PARENT_SHA,old='packed',new='packed_index',
            occurrences=2,changed_source_files=['kernel.csl'],unchanged_source_file_count=38,
            arithmetic_changed=False,layout_changed=False,abi_changed=False),
        candidate_revision=2,compiled_memory_fit_proven=False,native_qualified=False,
        source_correction_tool=identity(Path(__file__).read_bytes()))
    diff=''.join(difflib.unified_diff(old.decode().splitlines(True),new.decode().splitlines(True),fromfile='candidate-v1/kernel.csl',tofile='candidate-v2/kernel.csl'))
    return sources,carried,result,diff
def prepare():
    sources,carried,meta,diff=collect();t=json.loads((HERE/'tests-v1/result.json').read_bytes())
    need(t['passed'] is True and t['returncode']==0 and t['known_terminated'] is True and t['failure'] is None,'Bounded structural tests passed')
    meta['identifier_correction_tests']=identity((HERE/'tests-v1/result.json').read_bytes())
    OUTPUT.mkdir();(OUTPUT/'source').mkdir()
    for n,raw in sources.items():
        p=OUTPUT/'source'/n;p.parent.mkdir(parents=True,exist_ok=True)
        with p.open('xb') as f:f.write(raw)
    for n,raw in carried.items():
        with (OUTPUT/n).open('xb') as f:f.write(raw)
    with (OUTPUT/'changes.diff').open('x',encoding='utf-8') as f:f.write(diff)
    with (OUTPUT/'manifest.json').open('x',encoding='utf-8') as f:json.dump(meta,f,indent=2,sort_keys=True)
    print(json.dumps(dict(status='PASS_IDENTIFIER_ONLY_SOURCE_CORRECTION',manifest=identity((OUTPUT/'manifest.json').read_bytes()),kernel=identity(sources['kernel.csl']),compiler_calls=0,runtime_sessions=0)))
if __name__=='__main__':prepare()
