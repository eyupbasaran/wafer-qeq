import hashlib,json,zipfile
from pathlib import Path
from datetime import datetime,timezone
import verify_archive
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
STUDY=ROOT/'standard_minres_control_20260930_v1'
EXT=Path('D:/CodexResearch/wafer-qeq/fsai_dense_gather_20260930_v2/standard_minres_control_v1')
def ident(p):
    with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(bytes=p.stat().st_size,sha256=h)
def save(p,v):
    with p.open('x',encoding='utf-8') as f:json.dump(v,f,indent=2,sort_keys=True)
def run():
    for p in [STUDY/'qualification-capture-v1/result.json',EXT/'campaign-capture-v1/result.json',EXT/'audit-capture-v1/result.json']:
        r=json.loads(p.read_bytes());assert r['passed'] and r['known_terminated']
    assert json.loads((EXT/'audit-v1/result.json').read_bytes())['independent_checks']==216
    paths={}
    for base,prefix in [(STUDY,'workspace/'+STUDY.name+'/'),(EXT,'external/')]:
        for p in sorted(base.rglob('*')):
            if p.is_file():assert not p.is_symlink();paths[prefix+p.relative_to(base).as_posix()]=p
    for p in HERE.glob('*.py'):paths['workspace/'+HERE.name+'/'+p.name]=p
    files={name:ident(p) for name,p in paths.items()};save(HERE/'MANIFEST.json',dict(files=files,older_dependencies='Prior E1/E2/dense-gather Releases; not duplicated',utc=datetime.now(timezone.utc).isoformat()))
    archive=EXT/'QEq_STANDARD_MINRES_CONTROL_COMPLETE_20260930.zip'
    with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for name,p in paths.items():z.write(p,name)
        z.write(HERE/'MANIFEST.json','MANIFEST.json')
    for name,p in paths.items():assert ident(p)==files[name]
    checked=verify_archive.check(archive);save(HERE/'ARCHIVE_VERIFICATION.json',checked)
    save(HERE/'PACKAGE_RECEIPT.json',dict(archive=str(archive),identity=ident(archive),manifest_identity=ident(HERE/'MANIFEST.json'),members=len(files)))
    print(json.dumps(checked,indent=2))
if __name__=='__main__':run()
