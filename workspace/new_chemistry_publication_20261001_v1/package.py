"""Complete new source evidence archive and closed-member integrity verification."""
import hashlib,json,zipfile,time
from pathlib import Path
from datetime import datetime,timezone
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
STUDY=ROOT/'new_chemistry_sources_20261001_v1'
ARCHIVE=HERE/'QEq_NEW_CHEMISTRY_SOURCES_COMPLETE_20261001.zip'
def ident(p):
    with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(bytes=p.stat().st_size,sha256=h)
def save(p,v):
    with p.open('x',encoding='utf8') as f:json.dump(v,f,indent=2,sort_keys=True,allow_nan=False)
def check(archive):
    with zipfile.ZipFile(archive) as z:
        members=z.namelist();assert len(members)==len(set(members))
        m=json.loads(z.read('MANIFEST.json'));assert set(members)==set(m['files'])|{'MANIFEST.json'}
        for n,pin in m['files'].items():
            h=hashlib.sha256();size=0
            with z.open(n) as f:
                for block in iter(lambda:f.read(1024**2),b''):h.update(block);size+=len(block)
            assert dict(bytes=size,sha256=h.hexdigest())==pin,n
        root='workspace/'+STUDY.name+'/'
        s=json.loads(z.read(root+'SUMMARY.json'))
        assert s['status']=='PASS_ALL_THREE_PRESCRIBED_SOURCES' and s['total_unique_frames']==48 and s['total_source_runs']==9
        assert not s['discarded_cases'] and s['candidate_runs']==0
        for case in ['AuO','FeOH3','ZnOH2']:
            assert json.loads(z.read(root+f'validation-capture-{case}-v1/result.json'))['passed']
            assert json.loads(z.read(root+f'runs-v1/{case}/acknowledgement-v1/result.json'))['status']=='PASS_EXACT_RECEIPT_ACKNOWLEDGED_UNARMED'
    return dict(status='PASS_ALL_MEMBERS_AND_48_SOURCE_REFERENCES',files=len(m['files']),uncompressed_bytes=sum(v['bytes'] for v in m['files'].values()),source_runs=9,unique_frames=48,numerical_replay=False)
def run():
    assert json.loads((STUDY/'reconcile-capture-v1/result.json').read_bytes())['passed']
    files={}
    for p in sorted(STUDY.rglob('*')):
        if p.is_file():
            assert not p.is_symlink() and p.suffix not in ('.pem','.dpapi','.pyc');files['workspace/'+p.relative_to(ROOT).as_posix()]=p
    for n in ['validate_export.py','validate_trajectory.py']:
        p=ROOT/'waferqeq-lammps-export/tools'/n;files['workspace/'+p.relative_to(ROOT).as_posix()]=p
    for p in HERE.glob('*.py'):files['workspace/'+p.relative_to(ROOT).as_posix()]=p
    save(HERE/'MANIFEST.json',dict(files={n:ident(p) for n,p in files.items()},utc=datetime.now(timezone.utc).isoformat(),
        scope='Every file from the new source campaign, all 96 raw exports and 48 separate references, original inputs, transport streams, scripts and qualification/custody captures; preserved validator dependencies included',
        dependencies=['research-library-host-controls-2026-10-01'],numerical_replay=False))
    with zipfile.ZipFile(ARCHIVE,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for n,p in files.items():z.write(p,n)
        z.write(HERE/'MANIFEST.json','MANIFEST.json')
    check_result=check(ARCHIVE);save(HERE/'ARCHIVE_VERIFICATION.json',check_result)
    save(HERE/'PACKAGE_RECEIPT.json',dict(archive=str(ARCHIVE),identity=ident(ARCHIVE),manifest_identity=ident(HERE/'MANIFEST.json')))
    print(json.dumps(check_result))
if __name__=='__main__':run()
