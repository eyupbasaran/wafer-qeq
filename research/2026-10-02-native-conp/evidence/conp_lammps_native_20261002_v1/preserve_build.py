"""Preserve a new immutable binary identity and all source changes against pins."""
import argparse
import difflib
import hashlib
import json
from pathlib import Path
import shutil
from guard import ROOT,now

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--name',required=True);a=ap.parse_args()
    assert all(c.isalnum() or c in '-_' for c in a.name)
    dest=ROOT/'preserved-builds'/a.name;dest.mkdir(parents=True)
    exe=ROOT/'build-original-v1/lammps/lmp.exe'
    dll=next(ROOT.glob('libscipy_openblas-*.dll'))
    for src in (exe,dll):shutil.copy2(src,dest/src.name)
    records=[];patches=[];changed=[]
    for src in sorted((ROOT/'integrated').rglob('*')):
        if not src.is_file():continue
        rel=src.relative_to(ROOT/'integrated')
        original=ROOT/'lammps-pristine-v2'/rel
        plugin=ROOT/'conp-pristine/src_mod'/src.name
        if rel.parts[0]=='src' and len(rel.parts)==2 and src.suffix in ('.cpp','.h') and plugin.exists():original=plugin
        rec={'file':rel.as_posix(),'sha256':sha(src)}
        if original.exists():
            rec['before_sha256']=sha(original)
            if rec['sha256']!=rec['before_sha256']:
                changed.append(rel.as_posix())
                patches.extend(difflib.unified_diff(original.read_text().splitlines(True),src.read_text().splitlines(True),fromfile='pinned/'+rel.as_posix(),tofile='integrated/'+rel.as_posix()))
                copy=dest/'changed-sources'/rel;copy.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,copy)
        else:rec['new_file']=True
        records.append(rec)
    meta={'created_utc':now().isoformat(),'name':a.name,'binary_sha256':sha(exe),'dll_sha256':sha(dll),'changed_files':changed,'files':records,
          'build_repairs_sha256':sha(ROOT/'BUILD_REPAIRS.json'),'cmake_wrapper_sha256':sha(ROOT/'CMakeLists.txt'),
          'static_protocol_sha256':sha(ROOT/'static_cohort_protocol.json'),'static_input_sha256':sha(ROOT/'static_case.in')}
    (dest/'source-manifest.json').write_text(json.dumps(meta,indent=2),encoding='utf-8')
    (dest/'source-changes.patch').write_text(''.join(patches),encoding='utf-8')
    shutil.copy2(ROOT/'BUILD_REPAIRS.json',dest/'BUILD_REPAIRS.json')
    print(json.dumps({k:v for k,v in meta.items() if k!='files'}))
if __name__=='__main__':main()
