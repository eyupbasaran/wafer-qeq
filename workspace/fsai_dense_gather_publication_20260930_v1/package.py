"""Freeze and archive all new evidence; preserve earlier release dependencies."""
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
import zipfile

HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
EXT=Path('D:/CodexResearch/wafer-qeq/fsai_dense_gather_20260930_v2')
STUDY=ROOT/'fsai_dense_gather_20260930_v1';OPS=ROOT/'fsai_dense_gather_storage_20260930_v2'

def need(x,s):
    if not x:raise ValueError(s)
def read(p):return json.loads(p.read_bytes())
def ident(p):
    with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(bytes=p.stat().st_size,sha256=h)
def write(p,v):
    with p.open('x',encoding='utf-8') as f:json.dump(v,f,indent=2,sort_keys=True)

def main():
    for p in (STUDY/'qualification-capture-v1/result.json',STUDY/'tests-capture-v2/result.json',
              EXT/'campaign-capture-v1/result.json',EXT/'audit-capture-v2/result.json',HERE/'ledger-capture-v1/result.json'):
        r=read(p);need(r['known_terminated'] and r['passed'] and r['returncode']==0,'Passing closure '+str(p))
    audit=read(EXT/'audit-v2/result.json');need(audit['independent_original_equation_checks']==324,'All endpoints')
    need(read(HERE/'LEDGER_RECHECK.json')['audit_sha256']==ident(EXT/'audit-v2/result.json')['sha256'],'Separate ledger binding')
    result=(STUDY/'RESULT.md').read_text(encoding='utf-8')
    for case in ('water','cho'):
        label='Water3000' if case=='water' else 'CHO105'
        for r in range(3):
            row=f"| {label} | {r} | "+' | '.join(f"{audit['totals'][case][a][r]:.6f}" for a in ('jacobi-cubic','original-fixed-cubic','dense-fixed-cubic'))+' |'
            need(row in result,'Displayed table '+row)
        for arm,h,g in [('jacobi-cubic',776 if case=='water' else 351,0),
                         ('dense-fixed-cubic',188 if case=='water' else 69,296 if case=='water' else 104)]:
            for c in audit['counters'][case][arm]:need(c['H']==h and c['factor_products']==g,'Displayed counts')
    files={};paths={}
    for base,prefix in [(STUDY,'workspace/'+STUDY.name+'/'),(OPS,'workspace/'+OPS.name+'/'),
                        (EXT,'external/'+EXT.name+'/')]:
        for p in sorted(base.rglob('*')):
            if p.is_file():
                need(not p.is_symlink(),'No symlink');name=prefix+p.relative_to(base).as_posix();files[name]=ident(p);paths[name]=p
    for name in ('verify_ledger.py','verify_archive.py','package.py','LEDGER_RECHECK.json'):
        p=HERE/name;key='workspace/'+HERE.name+'/'+name;files[key]=ident(p);paths[key]=p
    for p in sorted((HERE/'ledger-capture-v1').iterdir()):
        key='workspace/'+HERE.name+'/ledger-capture-v1/'+p.name;files[key]=ident(p);paths[key]=p
    manifest=dict(files=files,raw_new_evidence_complete=True,older_dependencies='Existing pinned E1/E2 private Releases; not duplicated',
        utc=datetime.now(timezone.utc).isoformat(),archive_manifest_excludes_itself=True)
    write(HERE/'FULL_CONTENT_MANIFEST.json',manifest)
    archive=EXT/'QEq_DENSE_GATHER_HOST_COMPLETE_20260930.zip'
    with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for name,p in paths.items():z.write(p,name)
        z.write(HERE/'FULL_CONTENT_MANIFEST.json','FULL_CONTENT_MANIFEST.json')
    for name,p in paths.items():need(ident(p)==files[name],'Unchanged while packaging')
    write(HERE/'PACKAGE_RECEIPT.json',dict(archive=str(archive),archive_identity=ident(archive),
        manifest_identity=ident(HERE/'FULL_CONTENT_MANIFEST.json'),files=len(files),raw_bytes=sum(x['bytes'] for x in files.values()),
        old_data_deleted=False,new_successful_solver_campaigns=1,failed_zero_solve_launches=1))
    print(json.dumps(read(HERE/'PACKAGE_RECEIPT.json'),indent=2))

if __name__=='__main__':main()
