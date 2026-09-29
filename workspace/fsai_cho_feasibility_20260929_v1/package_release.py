"""Lossless incremental E2 archive and source catalog; no scientific execution."""
import hashlib
import json
from pathlib import Path
import re
import shutil
import time
import zipfile
from common import HERE,ROOT,sha,save,need,check_freeze

OUT=ROOT/'fsai_cho_publication_20260929_v1'
CATALOG=ROOT/'github_publication_20260929_v1/repository'

def main():
    started=time.monotonic()
    def guard():need(time.monotonic()-started<150,'150s packaging internal bound')
    need(shutil.disk_usage(OUT).free>=4*1024**3,'Packaging free-space floor')
    a=json.loads((HERE/'audit-v1/audit.json').read_bytes());need(a['all288_accepted'],'Accepted release requires complete independent acceptance')
    need((HERE/'FINAL_REVIEW.md').is_file(),'Independent final release review exists')
    freeze=check_freeze(HERE/'FREEZE.json')
    paths={p for p in HERE.rglob('*') if p.is_file()}
    paths.update(ROOT/rel for rel in freeze['files'])
    source=json.loads((HERE/'INPUT_PREPARATION.json').read_bytes())['source_identities']
    for rel,pin in source.items():need(sha(ROOT/rel)==pin,'Original CHO source identity');paths.add(ROOT/rel)
    old=ROOT/'continuation_research_20260928/cho105_review_v1'
    paths.update([old/'prepare_reference.py',old/'reference-LOCAL-ONLY-v1/reference.npz',old/'reference-LOCAL-ONLY-v1/result.json'])
    # Include every preserved native source file named by the static dossier.
    receipt=json.loads((HERE/'native_feasibility/SOURCES.json').read_bytes())
    entries=receipt['sources']
    need(isinstance(entries,list),'Native source receipt list schema')
    for row in entries:
        p=ROOT/row['path'];need(sha(p)==row['sha256'],'Native source receipt identity');paths.add(p)
    plan=ROOT/'fsai_cho_feasibility_plan_20260929_v1'
    paths.update(p for p in plan.rglob('*') if p.is_file())
    paths.add(OUT/'RELEASE_NOTES.md')
    for rel in ('wafer-qeq/LICENSE',
      'wafer-qeq/experiments/006_cho105_sparse_wse/third_party/cerebras_allreduce/LICENSE',
      'wafer-qeq/experiments/006_cho105_sparse_wse/third_party/cerebras_allreduce/NOTICE',
      'wafer-qeq/docs/reproducibility/CHEMISTRY_LICENSE_PROVENANCE_REQUEST_2026-07-27.md'):
        paths.add(ROOT/rel)
    records=[];findings=[]
    sensitive=[('private_key',re.compile(rb'-----BEGIN (?:RSA |OPENSSH |EC )?PRIVATE KEY-----')),
      ('github_token',re.compile(rb'\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,})\b')),
      ('aws_access_key',re.compile(rb'\b(?:AKIA|ASIA)[A-Z0-9]{16}\b'))]
    for p in sorted(paths):
        guard();need(p.is_relative_to(ROOT) and not p.is_symlink(),'Contained regular source')
        rel=p.relative_to(ROOT).as_posix()
        need(p.stat().st_size<64*1024**2,'Expected bounded E2 file size')
        if p.suffix.lower() in ('.json','.md','.txt','.py','.csl','.csv','.wqeq'):
            raw=p.read_bytes()
            for name,pattern in sensitive:
                if pattern.search(raw):findings.append(dict(path=rel,pattern=name))
        records.append(dict(path=rel,bytes=p.stat().st_size,sha256=sha(p)))
    need(not findings,'Secret-pattern findings require explicit review before publication')
    save(OUT/'SECURITY_SCREEN.json',dict(status='NO_MATCHES_IN_BOUNDED_TEXT_SCREEN',patterns=[n for n,_ in sensitive],findings=findings,scope='High-confidence patterns on selected text only; not arbitrary binary secret certification',repository_must_remain_private=True))
    manifest=dict(schema='e2-complete-local-plus-audit-source-dependencies-v1',files=records,file_count=len(records),total_uncompressed_bytes=sum(v['bytes'] for v in records),
      exclusions=[],scope='Complete new E2 namespace, approved plan, exact frozen dependencies, original CHO source/input provenance, post-terminal references and all named native dossier sources. Existing E1/history remain separate preserved releases.',prior_archives_replaced=False)
    save(OUT/'ARCHIVE_MANIFEST.json',manifest)
    archive=OUT/'QEq_FSAI_CHO_E2_COMPLETE_20260929.zip'
    with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=3,allowZip64=True) as z:
        for row in records:guard();z.write(ROOT/row['path'],row['path'])
        for name in ('ARCHIVE_MANIFEST.json','SECURITY_SCREEN.json'):z.write(OUT/name,name)
    with zipfile.ZipFile(archive,'r') as z:
        need(len(z.infolist())==len(records)+2,'Complete member census')
        for name in ('ARCHIVE_MANIFEST.json','SECURITY_SCREEN.json'):
            need(hashlib.sha256(z.read(name)).hexdigest()==sha(OUT/name),'Archive metadata SHA')
        for row in records:
            guard()
            with z.open(row['path']) as f:digest=hashlib.file_digest(f,'sha256').hexdigest()
            need(digest==row['sha256'] and sha(ROOT/row['path'])==row['sha256'],'Archive member and unchanged source SHA')
    save(OUT/'ARCHIVE_RECEIPT.json',dict(status='ALL_ARCHIVE_MEMBERS_SHA256_VERIFIED',archive=archive.name,bytes=archive.stat().st_size,sha256=sha(archive),manifest_sha256=sha(OUT/'ARCHIVE_MANIFEST.json'),files=len(records),wall_seconds=time.monotonic()-started))
    copies=[]
    for row in records:
        guard()
        src=ROOT/row['path']
        if (row['path'].startswith(HERE.name+'/') or row['path'].startswith(plan.name+'/')) and src.suffix.lower() in ('.py','.md','.json','.txt','.csv'):
            dest=CATALOG/'workspace'/row['path'];need(not dest.exists(),'New catalog namespace only');dest.parent.mkdir(parents=True,exist_ok=True)
            with dest.open('xb') as f:f.write(src.read_bytes())
            need(sha(dest)==row['sha256'],'Catalog exact byte copy');copies.append(row['path'])
    evidence=CATALOG/'evidence/2026-09-29-fsai-e2';evidence.mkdir()
    for name in ('ARCHIVE_MANIFEST.json','ARCHIVE_RECEIPT.json','SECURITY_SCREEN.json'):
        with (evidence/name).open('xb') as f:f.write((OUT/name).read_bytes())
    save(OUT/'CATALOG_COPY_RECEIPT.json',dict(files=copies,exact_byte_copies=True))
    print(json.dumps(json.loads((OUT/'ARCHIVE_RECEIPT.json').read_bytes())))

if __name__=='__main__':main()
