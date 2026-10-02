import datetime as dt
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import shutil
import time
import urllib.request
import zipfile

ROOT=Path(__file__).resolve().parent
COMMIT='b399af4725573963b46d6c1083fdcf7a37615857'

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    started=time.monotonic()
    assert shutil.disk_usage(ROOT).free>10*1024**3
    assert (dt.datetime.fromisoformat('2026-10-02T07:30:00+00:00')-dt.datetime.now(dt.timezone.utc)).total_seconds()>5640
    url='https://codeload.github.com/openmm/openmm/zip/'+COMMIT
    target=ROOT/'openmm-source.zip'
    with urllib.request.urlopen(url,timeout=20) as response,target.open('xb') as out:
        while data:=response.read(1024*1024):
            out.write(data)
            assert out.tell()<100*1024**2 and time.monotonic()-started<120
    pristine=ROOT/'source-pristine';pristine.mkdir()
    with zipfile.ZipFile(target) as z:
        infos=z.infolist();assert len(infos)<20000 and sum(i.file_size for i in infos)<500*1024**2
        prefix='openmm-'+COMMIT+'/'
        for info in infos:
            assert info.filename.startswith(prefix)
            rel=PurePosixPath(info.filename[len(prefix):]);assert not rel.is_absolute() and '..' not in rel.parts
            if info.is_dir():continue
            p=pristine.joinpath(*rel.parts).resolve();assert p.is_relative_to(pristine.resolve())
            p.parent.mkdir(parents=True,exist_ok=True)
            with z.open(info) as src,p.open('xb') as dst:shutil.copyfileobj(src,dst)
    old=ROOT.parent/'openmm_static_control_20261002_v1/source'
    for p in old.rglob('*'):
        if p.is_file():assert sha(p)==sha(pristine/p.relative_to(old))
    manifest=[{'path':p.relative_to(pristine).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)} for p in sorted(pristine.rglob('*')) if p.is_file()]
    result={'utc':dt.datetime.now(dt.timezone.utc).isoformat(),'url':url,'source_sha256':sha(target),'source_bytes':target.stat().st_size,'source_file_count':len(manifest),'files':manifest,'protocol_sha256':sha(ROOT/'protocol.json'),'prepare_sha256':sha(Path(__file__)),'elapsed_seconds':time.monotonic()-started}
    with (ROOT/'PREPARATION.json').open('x',encoding='utf-8') as f:json.dump(result,f,indent=2)
    print(json.dumps({k:v for k,v in result.items() if k!='files'}),flush=True)

if __name__=='__main__':main()
