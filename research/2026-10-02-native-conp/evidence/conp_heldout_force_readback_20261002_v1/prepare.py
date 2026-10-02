"""Freeze a log-precision-only observer build; preserve all original sources."""
import datetime as dt
import difflib
import hashlib
import json
from pathlib import Path
import shutil

ROOT=Path(__file__).resolve().parent
OLD=ROOT.parent/'conp_lammps_native_20261002_v1'
HELD=ROOT.parent/'conp_native_heldout_20261002_v1'
SCALE=ROOT.parent/'conp_stopping_invariance_20261002_v1'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    pro=json.loads((ROOT/'protocol.json').read_text())
    now=dt.datetime.now(dt.timezone.utc)
    assert (dt.datetime.fromisoformat(pro['stage_deadline_utc'].replace('Z','+00:00'))-now).total_seconds()>pro['bounds']['whole_admission_seconds']
    assert not (ROOT/'integrated').exists()
    shutil.copytree(OLD/'integrated',ROOT/'integrated')
    saved=OLD/'preserved-builds/original-v2-manifest-corrected'
    for p in (saved/'changed-sources').rglob('*'):
        if p.is_file():shutil.copy2(p,ROOT/'integrated'/p.relative_to(saved/'changed-sources'))
    manifest=json.loads((saved/'source-manifest.json').read_text())
    for r in manifest['files']:assert sha(ROOT/'integrated'/r['file'])==r['sha256']
    p=ROOT/'integrated/src/KSPACE/pppm.cpp';before=p.read_text()
    a='G vector (1/distance) = {:.8g}';b='G vector (1/distance) = {:.17g}'
    assert before.count(a)==1
    after=before.replace(a,b);p.write_text(after,encoding='utf-8')
    assert after.replace(b,a)==before
    (ROOT/'log-precision.patch').write_text(''.join(difflib.unified_diff(before.splitlines(True),after.splitlines(True),fromfile='original/pppm.cpp',tofile='precision-only/pppm.cpp')),encoding='utf-8')
    for n in ['CMakeLists.txt','zig-cxx.cmd','zig-cc.cmd','zig-ar.cmd','zig-ranlib.cmd','blas-import.lib','blas.def','build.py']:shutil.copy2(SCALE/n,ROOT/n)
    shutil.copy2(HELD/'guard.py',ROOT/'guard.py')
    dll=next(SCALE.glob('libscipy_openblas-*.dll'));shutil.copy2(dll,ROOT/dll.name)
    out={'created_utc':now.isoformat(),'protocol_sha256':sha(ROOT/'protocol.json'),'original_manifest_sha256':sha(saved/'source-manifest.json'),'heldout_results_sha256':sha(HELD/'RESULTS.json'),'modified_source_sha256':sha(p),'patch_sha256':sha(ROOT/'log-precision.patch'),'all_other_sources_verified':True,'whole_bound_admitted_seconds':pro['bounds']['whole_admission_seconds']}
    with (ROOT/'SOURCE_MANIFEST.json').open('x',encoding='utf-8') as f:json.dump(out,f,indent=2)
    print(json.dumps(out))
if __name__=='__main__':main()
