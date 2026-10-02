"""Freeze a small complete review increment and restore it without overwrites."""
import datetime as dt
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import zipfile

R = Path(__file__).resolve().parent
W = R.parent
STUDIES = ['openmm_exact_stopping_model_20261002_v1','openmm_review_handoff_20261002_v1']


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def save(name, value):
    with (R/name).open('x', encoding='utf-8') as f:
        json.dump(value, f, indent=2)


def main():
    now = dt.datetime.now(dt.timezone.utc)
    assert now < dt.datetime.fromisoformat('2026-10-02T08:35:00+00:00')
    assert shutil.disk_usage(W).free > 12*1024**3
    assert not (R/'MANIFEST.json').exists(), 'Never repeat uncertain packaging in place'
    rows, payloads = [], {}
    for directory, role in [(s,'complete_new_study') for s in STUDIES] + [
            ('openmm_manuscript_20261002_v1','unchanged_manuscript_dependency')]:
        for path in sorted((W/directory).rglob('*')):
            if path.is_file():
                assert not path.is_symlink()
                relative = path.relative_to(W).as_posix()
                payloads[relative] = path
                rows.append({'path':relative,'source':relative,'role':role,
                             'bytes':path.stat().st_size,'sha256':sha(path)})
    for name in ['reproduce.py','test_witness.py','requirements.txt','README.md','QUALIFICATION.json']:
        source = W/'openmm_disordered_zero_artifact_20261002_v1'/name
        relative = 'minimal-reproducer/'+name
        payloads[relative] = source
        rows.append({'path':relative,'source':source.relative_to(W).as_posix(),
                     'role':'unchanged_minimal_reproducer_dependency','bytes':source.stat().st_size,'sha256':sha(source)})
    for relative, source, role in [
            ('PACKAGE_README.md',R/'PACKAGE_README.md','package_entry_point'),
            ('PREVIOUS_PUBLICATION_RECEIPT.json',W/'openmm_disorder_publication_20261002_v1/PUBLICATION_RECEIPT.json','previous_private_upload_receipt')]:
        payloads[relative] = source
        rows.append({'path':relative,'source':source.relative_to(W).as_posix(),'role':role,
                     'bytes':source.stat().st_size,'sha256':sha(source)})
    assert sha(W/'openmm_manuscript_20261002_v1/manuscript.tex') == 'd889b6c831efee49bb640128130c7e7a0ca1de8021e7060e6c12f7e8abfdcb71'
    audit = json.loads((W/STUDIES[0]/'AUDIT.json').read_text())
    assert audit['status'] == 'SAVED_EXACT_ARITHMETIC_CHECKS_PASSED'
    assert audit['independently_checked_trace_rows'] == 102 and audit['new_OpenMM_endpoints'] == 0
    manifest = {'utc':now.isoformat(), 'schema':1, 'complete_new_studies':STUDIES,
                'files':rows,'payload_files':len(rows),'payload_bytes':sum(x['bytes'] for x in rows),
                'scope':'All files in two new exact-model/review directories plus explicitly selected unchanged dependencies. No prior full raw arrays, binary dependencies, wheel or toolchain; this is a compact critical-review packet, not the complete historical science archive.',
                'previous_release':'https://github.com/eyupbasaran/wafer-qeq/releases/tag/openmm-disorder-and-repair-20261002-v1'}
    save('MANIFEST.json',manifest)
    archive = R/'openmm-critical-review-packet-v1.zip'
    with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        z.write(R/'MANIFEST.json','MANIFEST.json')
        for name, source in payloads.items():
            z.write(source,name)
    restore = R/'restored-packet-v1'
    assert not restore.exists()
    restore.mkdir()
    with zipfile.ZipFile(archive) as z:
        assert len(z.infolist()) == len(rows)+1
        assert z.read('MANIFEST.json') == (R/'MANIFEST.json').read_bytes()
        for row in rows:
            p = (restore/row['path']).resolve()
            assert restore.resolve() in p.parents
            raw = z.read(row['path'])
            assert len(raw) == row['bytes'] and hashlib.sha256(raw).hexdigest() == row['sha256']
            assert sha(payloads[row['path']]) == row['sha256']
            p.parent.mkdir(parents=True,exist_ok=True)
            with p.open('xb') as f:
                f.write(raw)
            assert sha(p) == row['sha256']
    with (R/'restored-tests.stdout').open('xb') as out, (R/'restored-tests.stderr').open('xb') as err:
        p = subprocess.run([sys.executable,'-B',str(restore/STUDIES[0]/'test_model.py')],
                           cwd=restore/STUDIES[0],stdout=out,stderr=err,timeout=45)
    save('RESTORED_TEST_RECEIPT.json',{'returncode':p.returncode,
          'stdout_sha256':sha(R/'restored-tests.stdout'),'stderr_sha256':sha(R/'restored-tests.stderr'),
          'scope':'Nine pure-Python exact-model unit tests only; no OpenMM or independent environment.'})
    assert p.returncode == 0
    result = {'utc':dt.datetime.now(dt.timezone.utc).isoformat(),'archive':archive.name,
              'archive_bytes':archive.stat().st_size,'archive_sha256':sha(archive),
              'manifest_sha256':sha(R/'MANIFEST.json'),'payload_files':len(rows),
              'payload_bytes':manifest['payload_bytes'],'all_payload_bytes_restored_and_verified':True,
              'restored_exact_model_unit_tests':9,'new_OpenMM_calls':0,'scope':manifest['scope']}
    save('ARCHIVE_RECEIPT.json',result)
    print(json.dumps(result,indent=2))


if __name__ == '__main__':
    main()
