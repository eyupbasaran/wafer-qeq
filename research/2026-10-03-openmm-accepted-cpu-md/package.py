"""One immutable local snapshot; no scientific rerun or destructive operation."""
import datetime as dt
import hashlib
import json
from pathlib import Path
import re
import shutil
import zipfile

HERE=Path(__file__).resolve().parent
WORK=HERE.parent
STUDY=WORK/'research_1300_20261003_v1'
ARCHIVE=HERE/'openmm-accepted-cpu-md-20261003-v1.zip'

def sha(path):
    digest=hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''):
            digest.update(chunk)
    return digest.hexdigest()

def save(name,value):
    with (HERE/name).open('x',encoding='utf-8') as f:
        json.dump(value,f,indent=2)

def main():
    state=json.loads((STUDY/'CURRENT_STATE.json').read_text())
    assert state['active_local_runner'] is None,'Do not freeze a mutating campaign'
    assert not ARCHIVE.exists() and not (HERE/'MANIFEST.json').exists()
    assert shutil.disk_usage(WORK).free>4*1024**3
    for name in ['production_md_comparison_v2.json','mobile_1ps_comparison_v1.json',
                 'tight_control_comparison_v1.json','tight_control_comparison_v2.json']:
        assert (STUDY/name).is_file()
    payloads=[(p.relative_to(WORK).as_posix(),p,'complete_october3_local_increment')
              for p in sorted(STUDY.rglob('*')) if p.is_file()]
    licenses=WORK/'openmm_reference_repair_20261002_v1/source-pristine'
    for rel in ['docs-source/licenses/Licenses.txt','docs-source/licenses/GPL.txt',
                'docs-source/licenses/LGPL.txt','libraries/sfmt/LICENSE.txt',
                'libraries/asmjit/asmjit/LICENSE.md']:
        p=licenses/rel
        assert p.is_file(),rel
        payloads.append(('third-party-notices/'+rel,p,'upstream_license_notice'))
    for name in ['PACKAGE_README.md','RELEASE_NOTES.md','REPORT_README.md','package.py','stage.py','publish.py']:
        p=HERE/name
        assert p.is_file(),name
        payloads.append(('archive-controls/'+name,p,'archive_control'))
    patterns=[re.compile(rb'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----'),
              re.compile(rb'\b(?:AKIA|ASIA)[A-Z0-9]{16}\b'),
              re.compile(rb'\bgh[pousr]_[A-Za-z0-9]{30,}\b'),
              re.compile(rb'github_pat_[A-Za-z0-9_]{50,}')]
    text_suffixes={'.py','.json','.txt','.md','.tex','.sh','.cpp','.h','.patch','.log','.stdout','.stderr','.toml'}
    for name,p,_ in payloads:
        assert not p.is_symlink() and p.suffix.lower() not in {'.pem','.key'},name
        assert not any(part in {'.git','.ssh','.aws'} for part in p.relative_to(WORK).parts),name
        if p.suffix.lower() in text_suffixes:
            raw=p.read_bytes()
            assert not any(pattern.search(raw) for pattern in patterns),'Credential-like payload; stop without printing content: '+name
    started=dt.datetime.now(dt.timezone.utc).isoformat()
    rows=[]
    with zipfile.ZipFile(ARCHIVE,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=4) as z:
        for name,p,role in payloads:
            before=p.stat()
            digest=hashlib.sha256()
            size=0
            with p.open('rb') as src,z.open(name,'w',force_zip64=True) as dst:
                for chunk in iter(lambda:src.read(1024*1024),b''):
                    digest.update(chunk)
                    size+=len(chunk)
                    dst.write(chunk)
            after=p.stat()
            assert size==before.st_size==after.st_size and before.st_mtime_ns==after.st_mtime_ns,'Payload changed while freezing: '+name
            rows.append({'path':name,'source':p.relative_to(WORK).as_posix(),'role':role,'bytes':size,'sha256':digest.hexdigest()})
        manifest={'utc_started':started,'utc_completed':dt.datetime.now(dt.timezone.utc).isoformat(),
                  'files':rows,'payload_files':len(rows),'payload_bytes':sum(r['bytes'] for r in rows),
                  'scope':'Every regular file in the complete local October3 research namespace at the cutoff, plus named license/archive controls. Includes failures and unexecuted preparations. Not a complete VM image or all earlier research.',
                  'previous_release':'https://github.com/eyupbasaran/wafer-qeq/releases/tag/openmm-review-handoff-20261002-v1'}
        save('MANIFEST.json',manifest)
        z.write(HERE/'MANIFEST.json','MANIFEST.json')
    receipt={'utc':dt.datetime.now(dt.timezone.utc).isoformat(),'archive':ARCHIVE.name,
             'archive_bytes':ARCHIVE.stat().st_size,'archive_sha256':sha(ARCHIVE),
             'manifest_sha256':sha(HERE/'MANIFEST.json'),'payload_files':len(rows),
             'payload_bytes':manifest['payload_bytes'],'payload_hashes_computed_during_archive_write':True,
             'source_stat_stability_checked':True,'restored_execution_or_independent_replication':False,
             'credential_pattern_scan':'No detected private-key/token/access-key payload; path references and pinned infrastructure identifiers are retained inside the private research archive.'}
    save('ARCHIVE_RECEIPT.json',receipt)
    print(json.dumps(receipt,indent=2),flush=True)

if __name__=='__main__':
    main()
