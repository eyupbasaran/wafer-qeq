"""Pinned, workspace-only source/wheel retrieval. Does not run any dynamics."""
import datetime as dt
import hashlib
import json
from pathlib import Path, PurePosixPath
import time
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parent
COMMIT = 'b399af4725573963b46d6c1083fdcf7a37615857'
WHEEL_URL = 'https://files.pythonhosted.org/packages/60/b5/cba53196079369964d1e0f616ba4bca232c71177f133388d24c0a9fca433/openmm-8.6.1-cp311-cp311-win_amd64.whl'
WHEEL_SHA = '176a4d1c65a43ce02087e72fdb056437636689aff9f9cab6027b9516934bc87d'
SOURCE_PATHS = [
    'openmmapi/include/openmm/ConstantPotentialForce.h',
    'openmmapi/src/ConstantPotentialForce.cpp',
    'openmmapi/src/ConstantPotentialForceImpl.cpp',
    'platforms/reference/include/ReferenceConstantPotential.h',
    'platforms/reference/src/SimTKReference/ReferenceConstantPotential.cpp',
    'platforms/reference/tests/TestReferenceConstantPotentialForce.cpp',
    'tests/TestConstantPotentialForce.h',
    'docs-source/licenses/Licenses.txt',
]

def now(): return dt.datetime.now(dt.timezone.utc).isoformat()
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    start = time.monotonic()
    assert dt.datetime.now(dt.timezone.utc) < dt.datetime.fromisoformat('2026-10-02T04:40:00+00:00')
    receipts = []
    def get(url, target, max_bytes):
        assert time.monotonic()-start < 540
        target.parent.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent':'static-conp-research/1.0'}), timeout=35) as response:
            with target.open('xb') as out:
                total = 0
                while chunk := response.read(1024*1024):
                    total += len(chunk)
                    assert total <= max_bytes and time.monotonic()-start < 540
                    out.write(chunk)
        receipts.append({'url':url,'path':str(target.relative_to(ROOT)),'bytes':total,'sha256':sha(target),'utc':now()})
    get('https://api.github.com/repos/openmm/openmm/git/ref/tags/8.6.1', ROOT/'tag.json', 20000)
    assert json.loads((ROOT/'tag.json').read_text())['object']['sha'] == COMMIT
    get('https://pypi.org/pypi/OpenMM/8.6.1/json', ROOT/'pypi.json', 250000)
    metadata = json.loads((ROOT/'pypi.json').read_text())
    published = next(x for x in metadata['urls'] if x['url'] == WHEEL_URL)
    assert published['digests']['sha256'] == WHEEL_SHA and published['size'] == 13163945
    for p in SOURCE_PATHS:
        get(f'https://raw.githubusercontent.com/openmm/openmm/{COMMIT}/{p}', ROOT/'source'/p, 100000)
    wheel = ROOT/'openmm-8.6.1-cp311-cp311-win_amd64.whl'
    get(WHEEL_URL, wheel, 13163945)
    assert sha(wheel) == WHEEL_SHA
    site = ROOT/'site'; site.mkdir()
    with zipfile.ZipFile(wheel) as z:
        assert sum(i.file_size for i in z.infolist()) < 150*1024**2
        for i in z.infolist():
            p=PurePosixPath(i.filename)
            assert not p.is_absolute() and '..' not in p.parts and '\\' not in i.filename
            target=site.joinpath(*p.parts).resolve()
            assert target.is_relative_to(site.resolve())
        z.extractall(site)
    manifest = [{'path':str(p.relative_to(site)),'bytes':p.stat().st_size,'sha256':sha(p)} for p in sorted(site.rglob('*')) if p.is_file()]
    result={'utc':now(),'status':'PREPARATION_ONLY_NO_SCIENTIFIC_RUN','commit':COMMIT,'retrieval':receipts,'extracted':manifest,'elapsed_seconds':time.monotonic()-start,'limits':'600 seconds preparation, no global installation, no MD, Reference CPU platform only in later separately frozen protocol'}
    with (ROOT/'PREPARATION.json').open('x',encoding='utf-8') as f: json.dump(result,f,indent=2)
    print(json.dumps({k:v for k,v in result.items() if k not in ['retrieval','extracted']}),flush=True)

if __name__ == '__main__': main()
