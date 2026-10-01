"""Archive complete new study evidence and source observations, not old binaries."""
import hashlib,json,zipfile
from pathlib import Path
from datetime import datetime,timezone
import verify_archive
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
STUDY=ROOT/'library_controls_20261001_v1'
ARCHIVE=HERE/'QEq_LIBRARY_HOST_CONTROLS_COMPLETE_20261001.zip'
def ident(p):
    with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(bytes=p.stat().st_size,sha256=h)
def save(p,v):
    with p.open('x',encoding='utf-8') as f:json.dump(v,f,indent=2,sort_keys=True)
def run():
    for case in ('water','cho'):
        version='v2' if case=='water' else 'v1'
        c=json.loads((STUDY/f'audit-capture-{case}-{version}/result.json').read_bytes());assert c['passed'] and c['known_terminated']
    assert (STUDY/'RESULT.md').is_file()
    files={}
    for base in (STUDY,ROOT/'noon_source_inventory_20261001_v1'):
        for p in sorted(base.rglob('*')):
            if p.is_file():
                assert not p.is_symlink() and p.suffix not in ('.pem','.dpapi','.pyc')
                files['workspace/'+p.relative_to(ROOT).as_posix()]=p
    for p in HERE.glob('*.py'):files['workspace/'+p.relative_to(ROOT).as_posix()]=p
    manifest=dict(files={n:ident(p) for n,p in files.items()},utc=datetime.now(timezone.utc).isoformat(),
        scope='All new study sources, records, raw traces, qualifications, audits and source-metadata observations including failed read-only parse capture. Prior dependencies linked, not duplicated.',
        dependencies=['research-fsai-reuse-e1-2026-09-29','research-fsai-cho-e2-2026-09-29','research-equal-stop-host-controls-2026-10-01'],numerical_replay=False)
    save(HERE/'MANIFEST.json',manifest)
    with zipfile.ZipFile(ARCHIVE,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for n,p in files.items():z.write(p,n)
        z.write(HERE/'MANIFEST.json','MANIFEST.json')
    for n,p in files.items():assert ident(p)==manifest['files'][n]
    check=verify_archive.check(ARCHIVE);save(HERE/'ARCHIVE_VERIFICATION.json',check)
    save(HERE/'PACKAGE_RECEIPT.json',dict(archive=str(ARCHIVE),identity=ident(ARCHIVE),manifest_identity=ident(HERE/'MANIFEST.json')))
    print(json.dumps(check))
if __name__=='__main__':run()
