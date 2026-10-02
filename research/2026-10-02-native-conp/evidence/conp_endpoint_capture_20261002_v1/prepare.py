import difflib
import hashlib
import json
from pathlib import Path
import shutil
ROOT=Path(__file__).resolve().parent
OLD=ROOT.parent/'conp_lammps_native_20261002_v1'
SCALE=ROOT.parent/'conp_stopping_invariance_20261002_v1'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    assert not (ROOT/'integrated').exists()
    shutil.copytree(OLD/'integrated',ROOT/'integrated')
    saved=OLD/'preserved-builds/original-v2-manifest-corrected'
    for p in (saved/'changed-sources').rglob('*'):
        if p.is_file():shutil.copy2(p,ROOT/'integrated'/p.relative_to(saved/'changed-sources'))
    manifest=json.loads((saved/'source-manifest.json').read_text())
    for r in manifest['files']:assert sha(ROOT/'integrated'/r['file'])==r['sha256']
    for n in ['CMakeLists.txt','zig-cxx.cmd','zig-cc.cmd','zig-ar.cmd','zig-ranlib.cmd','blas-import.lib','blas.def','guard.py','build.py']:shutil.copy2(SCALE/n,ROOT/n)
    dll=next(SCALE.glob('libscipy_openblas-*.dll'));shutil.copy2(dll,ROOT/dll.name)
    p=ROOT/'integrated/src/fix_conp_ME.cpp';before=p.read_text()
    anchor='''      for (i = 0; i < localGA_num; ++i) {
        iseq     = GA_seq_arr[i];
        ecoul    = cl_atom[iseq] + kspace_eatom[iseq];'''
    assert before.count(anchor)==1
    observer='''      if(me==0) {
        printf("CAPTURE_CHECK %lld %d %a\\n",(long long)update->ntimestep,localGA_num,check_tol);
        for(int ai=0;ai<localGA_num;++ai) {
          int as=GA_seq_arr[ai];
          printf("CAPTURE_POT %d %a %a %a\\n",localGA_tag[ai],q[as],cl_atom[as]+kspace_eatom[as],localGA_Vext[ai]);
        }
        fflush(stdout);
      }
'''
    after=before.replace(anchor,observer+anchor);p.write_text(after,encoding='utf-8')
    assert after.replace(observer,'',1)==before
    (ROOT/'capture-only.patch').write_text(''.join(difflib.unified_diff(before.splitlines(True),after.splitlines(True),fromfile='original/fix_conp_ME.cpp',tofile='capture-only/fix_conp_ME.cpp')),encoding='utf-8')
    with (ROOT/'SOURCE_MANIFEST.json').open('x',encoding='utf-8') as f:json.dump({'original_manifest_sha256':sha(saved/'source-manifest.json'),'source_before_normalized_sha256':hashlib.sha256(before.encode()).hexdigest(),'capture_source_sha256':sha(p),'patch_sha256':sha(ROOT/'capture-only.patch'),'protocol_sha256':sha(ROOT/'protocol.json'),'all_other_files_verified':True},f,indent=2)
    print((ROOT/'SOURCE_MANIFEST.json').read_text())
if __name__=='__main__':main()
