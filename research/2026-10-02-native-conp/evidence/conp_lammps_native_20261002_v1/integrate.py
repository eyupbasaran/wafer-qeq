"""Copy pinned inputs into a fresh build tree; no solver source changes."""
import hashlib
import json
from pathlib import Path
import shutil

ROOT=Path(__file__).resolve().parent
DLL=Path('C:/Users/eyupa/AppData/Local/Programs/Python/Python311/Lib/site-packages/scipy.libs/libscipy_openblas-64eda39e79589aedb16f58e5547eb599.dll')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    assert sha(DLL)=='64eda39e79589aedb16f58e5547eb599f0b5855505d56b9d40022e2eee354a0b'
    assert not (ROOT/'integrated').exists()
    shutil.copytree(ROOT/'lammps-pristine-v2',ROOT/'integrated')
    records=[]
    for p in sorted((ROOT/'conp-pristine/src_mod').iterdir()):
        if p.suffix not in ('.cpp','.h'):continue
        target=ROOT/'integrated/src'/p.name
        assert not target.exists(), f'Unexpected upstream conflict: {p.name}'
        shutil.copy2(p,target)
        records.append({'file':p.name,'sha256':sha(target)})
    shutil.copy2(DLL,ROOT/DLL.name)
    with (ROOT/'INTEGRATION_BASE.json').open('x',encoding='utf-8') as f:
        json.dump({'plugin_copies':records,'dll_name':DLL.name,'dll_sha256':sha(DLL),'changes':'Copies only. Upstream atom patch and any required compatibility fixes must be separately recorded.'},f,indent=2)
    print(json.dumps({'status':'INTEGRATION_BASE_COPIED','plugin_files':len(records)}))
if __name__=='__main__':main()
