"""Bounded read-only byte audit of the five local 2 October archive checkpoints."""
import datetime as dt
import hashlib
import json
from pathlib import Path
import shutil
import time

R = Path(__file__).resolve().parent
W = R.parent
PUBLICATIONS = ['conp_native_publication_20261002_v1','openmm_stopping_publication_20261002_v1',
                'openmm_followup_publication_20261002_v1','openmm_disorder_publication_20261002_v1',
                'openmm_review_publication_20261002_v1']
START = time.monotonic()
BOUND = 480


def check_bound():
    if time.monotonic()-START > BOUND:
        raise TimeoutError('Eight-minute preservation audit bound reached')


def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        while block := f.read(1024*1024):
            check_bound()
            h.update(block)
    return h.hexdigest()


def save(name, data):
    with (R/name).open('x',encoding='utf-8') as f:
        json.dump(data,f,indent=2)


def main():
    now = dt.datetime.now(dt.timezone.utc)
    assert (dt.datetime.fromisoformat('2026-10-02T09:00:00+00:00')-now).total_seconds()>900
    assert shutil.disk_usage(W).free > 8*1024**3
    assert not (R/'ADMISSION.json').exists()
    save('ADMISSION.json',{'utc':now.isoformat(),'bound_seconds':BOUND,'publications':PUBLICATIONS,
          'activity':'Read local archive files and manifest-listed source files; create audit records only; no solve, MD, VM or remote action.'})
    cache, publications, changes, missing, unlisted = {}, [], [], [], []
    total_rows, total_logical_bytes = 0, 0
    for directory in PUBLICATIONS:
        pub = W/directory
        receipt = json.loads((pub/'ARCHIVE_RECEIPT.json').read_text())
        archive = pub/receipt['archive']
        assert archive.stat().st_size == receipt['archive_bytes']
        assert sha(archive) == receipt['archive_sha256']
        manifest_path = pub/'MANIFEST.json'
        assert sha(manifest_path) == receipt['manifest_sha256']
        manifest = json.loads(manifest_path.read_text())
        rows = manifest['files']
        expected = {}
        for row in rows:
            check_bound()
            source = row.get('source',row['path'])
            p = (W/source).resolve()
            assert W.resolve() in p.parents and not p.is_symlink()
            expected[source] = row
            total_rows += 1
            total_logical_bytes += row['bytes']
            if not p.is_file():
                missing.append({'publication':directory,'path':source})
                continue
            s = p.stat()
            key = (str(p),s.st_size,s.st_mtime_ns)
            if key not in cache:
                cache[key] = sha(p)
            if s.st_size != row['bytes'] or cache[key] != row['sha256']:
                changes.append({'publication':directory,'path':source,'expected_sha256':row['sha256'],
                                'observed_sha256':cache[key],'expected_bytes':row['bytes'],'observed_bytes':s.st_size})
        studies = manifest.get('studies',manifest.get('complete_new_studies',[]))
        for study in studies:
            for p in (W/study).rglob('*'):
                check_bound()
                if p.is_file() and p.relative_to(W).as_posix() not in expected:
                    unlisted.append({'publication':directory,'path':p.relative_to(W).as_posix()})
        result = {'publication':directory,'archive_sha256':receipt['archive_sha256'],
                  'archive_bytes':receipt['archive_bytes'],'manifest_rows':len(rows),
                  'studies_membership_checked':len(studies),'elapsed_seconds':time.monotonic()-START}
        publications.append(result)
        save(directory+'.json',result)
        print(json.dumps(result),flush=True)
    result = {'utc':dt.datetime.now(dt.timezone.utc).isoformat(),
              'status':'LOCAL_CUSTODY_CHECK_PASSED' if not(changes or missing or unlisted) else 'CUSTODY_DIFFERENCES_REQUIRE_REVIEW',
              'publications':publications,'manifest_rows':total_rows,'logical_bytes_including_duplicates':total_logical_bytes,
              'unique_file_versions_hashed':len(cache),'changed_files':changes,'missing_files':missing,
              'unlisted_files_in_complete_studies':unlisted,'elapsed_seconds':time.monotonic()-START,
              'scope':'Five preserved archive and manifest hashes plus manifest-listed local source bytes and available complete-study membership. Not a new restoration, scientific rerun, current remote download, OS/dependency image or independent reproduction.'}
    save('RESULT.json',result)
    print(json.dumps({k:v for k,v in result.items() if k!='publications'}),flush=True)


if __name__ == '__main__':
    try:
        main()
    except BaseException as exc:
        if not (R/'FAILURE.json').exists():
            save('FAILURE.json',{'utc':dt.datetime.now(dt.timezone.utc).isoformat(),
                                'error':type(exc).__name__,'message':str(exc),'seconds':time.monotonic()-START})
        raise
