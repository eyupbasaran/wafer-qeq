import datetime as dt
import difflib
import hashlib
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parent
REL='platforms/reference/src/SimTKReference/ReferenceConstantPotential.cpp'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    assert json.loads((ROOT/'ORIGINAL_QUALIFICATION.json').read_text())['qualified']
    old=ROOT/'source-pristine';new=ROOT/'source-repaired'
    manifest=json.loads((ROOT/'PREPARATION.json').read_text());changed=[];files=[]
    for r in manifest['files']:
        assert sha(old/r['path'])==r['sha256']
        p=new/r['path'];h=sha(p)
        if h!=r['sha256']:changed.append(r['path'])
        files.append({'path':r['path'],'bytes':p.stat().st_size,'sha256':h})
    assert changed==[REL]
    assert len([p for p in new.rglob('*') if p.is_file()])==len(files)
    patch=''.join(difflib.unified_diff((old/REL).read_text().splitlines(True),(new/REL).read_text().splitlines(True),fromfile='a/'+REL,tofile='b/'+REL))
    with (ROOT/'guarded-exit.patch').open('x',encoding='utf-8',newline='\n') as f:f.write(patch)
    result={'utc':dt.datetime.now(dt.timezone.utc).isoformat(),'changed_source_paths':changed,'files':files,'original_source_manifest':sha(ROOT/'PREPARATION.json'),'patch_sha256':sha(ROOT/'guarded-exit.patch'),'qualification_sha256':sha(ROOT/'ORIGINAL_QUALIFICATION.json'),'scope':'Only replace false-success small-Ap exit with breakdown failure and guard nonfinite/nonpositive curvature. Actual initial/updated projected-gradient tolerance remains unchanged.'}
    with (ROOT/'REPAIR_SOURCE_MANIFEST.json').open('x',encoding='utf-8') as f:json.dump(result,f,indent=2)
    print(json.dumps({k:v for k,v in result.items() if k!='files'}),flush=True)
if __name__=='__main__':main()
