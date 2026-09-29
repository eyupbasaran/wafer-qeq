"""Additive syntax-only correction; no compiler, SDK, or network invocation."""
import difflib, hashlib, json
from pathlib import Path
HERE=Path(__file__).resolve().parent
PARENT=HERE.parent/'concurrent_halo_native_v1/review-v1'
PARENT_SHA='e32de3484241e11ddada946d6c4813b0d8bc1e8df2fae3d436a9ff1423a846eb'
def ident(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def need(ok,label):
    if not ok:raise ValueError(label)
def derive():
    raw=(PARENT/'manifest.json').read_bytes();need(ident(raw)['sha256']==PARENT_SHA,'Pinned failed preview')
    m=json.loads(raw);sources={};changes=[]
    for name,pin in m['sources'].items():
        old=(PARENT/'source'/name).read_bytes();need(ident(old)==pin,'Parent source '+name);new=old
        if name.startswith('metadata/'):
            need(old.count(b'pub const ')==6,'Six exact unsupported visibility qualifiers')
            new=old.replace(b'pub const ',b'const ')
            need(new.replace(b'const ',b'pub const ')==old,'Reversible qualifiers only')
        need(b'pub ' not in new,'No unsupported visibility qualifier')
        sources[name]=new
        changes.extend(difflib.unified_diff(old.decode().splitlines(True),new.decode().splitlines(True),fromfile='v1/'+name,tofile='v2/'+name))
    need(sum(ident(v)!=m['sources'][n] for n,v in sources.items())==12,'Only twelve metadata modules change')
    return m,sources,''.join(changes)
def main():
    m,sources,diff=derive();out=HERE/'review-v1';need(not out.exists(),'Exclusive corrected preview')
    result=json.loads((HERE/'tests-v1/result.json').read_bytes());need(result['returncode']==0 and result['known_terminated'] is True and result.get('failure') is None and not result.get('timed_out',False),'Bounded tests pass')
    out.mkdir()
    def put(name,raw):
        p=out/name;p.parent.mkdir(parents=True,exist_ok=True)
        with p.open('xb') as f:f.write(raw)
    for name,raw in sources.items():put('source/'+name,raw)
    for name,key in [('metadata.npz','metadata_archive'),('initializer-manifest.json','initializer_manifest')]:
        raw=(PARENT/name).read_bytes();need(ident(raw)==m[key],'Unchanged '+name);put(name,raw)
    m['sources']={n:ident(v) for n,v in sources.items()}
    m['source_correction']=dict(parent_manifest_sha256=PARENT_SHA,description='Remove exactly 72 unsupported pub qualifiers from metadata const declarations; kernel/layout/libraries and all initializer values unchanged.',
        implementation=ident((HERE/'prepare.py').read_bytes()),tests=ident((HERE/'tests-v1/result.json').read_bytes()),changed_source_files=12,changed_tokens=72)
    put('changes.diff',diff.encode());put('manifest.json',(json.dumps(m,sort_keys=True,indent=2,allow_nan=False)+'\n').encode())
    print(json.dumps(dict(status='PASS_LOCAL_SYNTAX_CORRECTION_ONLY',manifest=ident((out/'manifest.json').read_bytes()),kernel=m['sources']['kernel.csl'],source_delta=12)))
if __name__=='__main__':main()
