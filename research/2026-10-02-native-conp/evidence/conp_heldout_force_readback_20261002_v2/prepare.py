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
    pro=json.loads((ROOT/'protocol.json').read_text());now=dt.datetime.now(dt.timezone.utc)
    assert (dt.datetime.fromisoformat(pro['stage_deadline_utc'].replace('Z','+00:00'))-now).total_seconds()>pro['bounds']['whole_admission_seconds']
    shutil.copytree(OLD/'integrated',ROOT/'integrated')
    saved=OLD/'preserved-builds/original-v2-manifest-corrected'
    for p in (saved/'changed-sources').rglob('*'):
        if p.is_file():shutil.copy2(p,ROOT/'integrated'/p.relative_to(saved/'changed-sources'))
    manifest=json.loads((saved/'source-manifest.json').read_text())
    for r in manifest['files']:assert sha(ROOT/'integrated'/r['file'])==r['sha256']
    records=[];patch=[]
    for name in ['src/pppm_conp_GA.cpp','src/KSPACE/pppm.cpp']:
        p=ROOT/'integrated'/name;before=p.read_text();a='G vector (1/distance) = {:.8g}';b='G vector (1/distance) = {:.17g}'
        assert before.count(a)==1
        lines=before.replace(a,b).splitlines(True);idx=next(i for i,s in enumerate(lines) if b in s)
        lines.insert(idx+1,'    printf("EWALD_WORD %a\\n", g_ewald);\n')
        after=''.join(lines);assert after.replace('    printf("EWALD_WORD %a\\n", g_ewald);\n','').replace(b,a)==before
        p.write_text(after,encoding='utf-8');patch.extend(difflib.unified_diff(before.splitlines(True),after.splitlines(True),fromfile='original/'+name,tofile='observer/'+name));records.append({'file':name,'sha256':sha(p)})
    (ROOT/'log-precision.patch').write_text(''.join(patch),encoding='utf-8')
    for n in ['CMakeLists.txt','zig-cxx.cmd','zig-cc.cmd','zig-ar.cmd','zig-ranlib.cmd','blas-import.lib','blas.def','build.py']:shutil.copy2(SCALE/n,ROOT/n)
    shutil.copy2(HELD/'guard.py',ROOT/'guard.py');dll=next(SCALE.glob('libscipy_openblas-*.dll'));shutil.copy2(dll,ROOT/dll.name)
    out={'created_utc':now.isoformat(),'protocol_sha256':sha(ROOT/'protocol.json'),'original_manifest_sha256':sha(saved/'source-manifest.json'),'heldout_results_sha256':sha(HELD/'RESULTS.json'),'modified_sources':records,'patch_sha256':sha(ROOT/'log-precision.patch'),'all_other_sources_verified':True,'whole_bound_admitted_seconds':pro['bounds']['whole_admission_seconds']}
    with (ROOT/'SOURCE_MANIFEST.json').open('x',encoding='utf-8') as f:json.dump(out,f,indent=2)
    print(json.dumps(out))
if __name__=='__main__':main()
