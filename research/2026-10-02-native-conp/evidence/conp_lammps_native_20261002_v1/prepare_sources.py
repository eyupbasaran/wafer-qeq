"""Bounded official-source retrieval. Does not execute downloaded build scripts."""
import datetime as dt
import hashlib
import json
from pathlib import Path,PurePosixPath
import shutil
import tarfile
import time
import urllib.request
import zipfile

ROOT=Path(__file__).resolve().parent
DEADLINE=dt.datetime.fromisoformat('2026-10-02T03:00:00+00:00')
MAX=512*1024**2

def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(path,obj):
    with path.open('x',encoding='utf-8') as f:json.dump(obj,f,indent=2)
def download(name,url,expected=None,size=None):
    assert shutil.disk_usage(ROOT).free>16*1024**3
    assert (DEADLINE-dt.datetime.now(dt.timezone.utc)).total_seconds()>900
    target=ROOT/'downloads'/name;target.parent.mkdir(exist_ok=True)
    start=time.monotonic();total=0
    with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'CONP-local-reproduction/1.0'}),timeout=60) as response,target.open('xb') as out:
        while True:
            assert time.monotonic()-start<600
            chunk=response.read(1024**2)
            if not chunk:break
            total+=len(chunk);assert total<=MAX
            out.write(chunk)
    sha=digest(target)
    assert expected is None or sha==expected
    assert size is None or total==size
    record=dict(name=name,url=url,sha256=sha,bytes=total,seconds=time.monotonic()-start)
    save(target.with_suffix(target.suffix+'.receipt.json'),record)
    print(json.dumps(record),flush=True)
    return target

def safe_output(dest,relative):
    p=PurePosixPath(relative)
    assert not p.is_absolute() and '..' not in p.parts and ':' not in relative
    target=dest.joinpath(*p.parts)
    assert target.resolve().is_relative_to(dest.resolve())
    target.parent.mkdir(parents=True,exist_ok=True)
    return target

def untar(path,dest,allowed):
    assert not dest.exists();dest.mkdir()
    total=0;records=[]
    with tarfile.open(path,'r:gz') as archive:
        for item in archive:
            rel='/'.join(PurePosixPath(item.name).parts[1:])
            if not rel or not allowed(rel):continue
            if item.isdir():continue
            assert item.isfile(),'selected nonregular archive entry'
            total+=item.size;assert total<2*1024**3
            out=safe_output(dest,rel)
            with archive.extractfile(item) as src,out.open('xb') as target:shutil.copyfileobj(src,target)
            records.append({'path':rel,'bytes':item.size,'sha256':digest(out)})
    return records

def unzip(path,dest):
    assert not dest.exists();dest.mkdir()
    with zipfile.ZipFile(path) as z:
        assert sum(i.file_size for i in z.infolist())<512*1024**2
        for i in z.infolist():
            if i.is_dir():continue
            out=safe_output(dest,i.filename)
            with z.open(i) as src,out.open('xb') as target:shutil.copyfileobj(src,target)

def main():
    lmp=download('lammps-6fd8b2b.tar.gz','https://codeload.github.com/lammps/lammps/tar.gz/6fd8b2b1772cd1f9cb0addd956df03401d35d193')
    lrecords=untar(lmp,ROOT/'lammps-pristine',lambda p:p.startswith(('src/','cmake/','lib/')) or p in ('LICENSE','README','CMakeLists.txt'))
    plugin=download('conp-551b0a9c.tar.gz','https://codeload.github.com/kylincaster/LAMMPS_conp-ME/tar.gz/551b0a9c96a9fbd529795da3b2c82b4c7cbe103a')
    precords=untar(plugin,ROOT/'conp-pristine',lambda p:p.startswith(('src_mod/','src_orig/','tests/')) or p in ('LICENSE','README.md','makefile'))
    assert digest(ROOT/'conp-pristine/src_mod/fix_conp_ME.cpp')=='9093a36c03e7c034f6b2badf66ca23c89572f12b3e18029f581788f4b258e66d'
    cm=download('cmake.whl','https://files.pythonhosted.org/packages/b2/92/3071f00aa91afacddcef3ab2a55c68e27b6aa80ff891a66295aac19d4340/cmake-3.29.6-py3-none-win_amd64.whl','915f9ccaa89a4578170f2f7096a90fe44e3f2c84e80e1b9e1172f8de796f75b8',36211760)
    nj=download('ninja.whl','https://files.pythonhosted.org/packages/b6/2f/a3bc50fa63fc4fe9348e15b53dc8c87febfd4e0c660fcf250c4b19a3aa3b/ninja-1.11.1.1-py2.py3-none-win_amd64.whl','95da904130bfa02ea74ff9c0116b4ad266174fafb1c707aa50212bc7859aebf1',312958)
    unzip(cm,ROOT/'cmake-tool');unzip(nj,ROOT/'ninja-tool')
    save(ROOT/'SOURCE_MANIFEST.json',{'created_utc':dt.datetime.now(dt.timezone.utc).isoformat(),'lammps':lrecords,'conp':precords})
    print(json.dumps({'lammps_files':len(lrecords),'conp_files':len(precords),'status':'SOURCES_AND_BUILD_TOOLS_READY'}),flush=True)

if __name__=='__main__':main()
