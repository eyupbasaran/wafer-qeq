"""Tiny independent byte restoration and traversal/overwrite rejection tests."""
import hashlib,json,zipfile,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
def main():
    out=HERE/'restore-qualification-v1';out.mkdir();data=b'exact repeated bytes\x00\xff\r\n';h=hashlib.sha256(data).hexdigest()
    archive=out/'toy.zip';files={n:dict(bytes=len(data),sha256=h) for n in ('workspace/a/raw.bin','workspace/b/raw.bin')}
    with zipfile.ZipFile(archive,'x') as z:z.writestr('MANIFEST.json',json.dumps(dict(schema='qeq-lossless-content-addressed-archive-v1',files=files)));z.writestr('blobs/'+h,data)
    cmd=[sys.executable,'-B',str(HERE/'restore.py'),str(archive),str(out/'restored')]
    r=subprocess.run(cmd,capture_output=True,timeout=30);assert r.returncode==0,r.stderr
    for n in files:assert (out/'restored'/n).read_bytes()==data
    repeat=subprocess.run(cmd,capture_output=True,timeout=30);assert repeat.returncode!=0
    bad=out/'bad.zip'
    with zipfile.ZipFile(bad,'x') as z:z.writestr('MANIFEST.json',json.dumps(dict(schema='qeq-lossless-content-addressed-archive-v1',files={'../escape':dict(bytes=len(data),sha256=h)})));z.writestr('blobs/'+h,data)
    reject=subprocess.run([sys.executable,'-B',str(HERE/'restore.py'),str(bad),str(out/'refused')],capture_output=True,timeout=30)
    assert reject.returncode!=0 and not (out/'refused').exists() and not (HERE/'escape').exists()
    with (HERE/'RESTORE_QUALIFICATION.json').open('x') as f:json.dump(dict(status='PASS_LOSSLESS_DUPLICATE_RESTORE_AND_REFUSALS',logical_files=2,unique_blobs=1,overwrite_refused=True,traversal_refused=True),f,indent=2)
    print('RESTORE_QUALIFIED')
if __name__=='__main__':main()
