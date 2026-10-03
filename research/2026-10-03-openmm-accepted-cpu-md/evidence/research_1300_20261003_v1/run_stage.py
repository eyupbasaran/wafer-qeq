"""Transfer a fresh small stage, execute once, and retain returned evidence."""
import argparse
import base64
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
import zipfile

HERE = Path(__file__).resolve().parent

def main():
    p = argparse.ArgumentParser()
    p.add_argument('stage')
    p.add_argument('worker')
    p.add_argument('--file',action='append',default=[])
    p.add_argument('--seconds',type=int,default=180)
    p.add_argument('--arg',action='append',default=[])
    p.add_argument('--skip-suffix',action='append',default=[])
    a = p.parse_args()
    source = HERE/(a.stage+'-launch.py')
    assert not source.exists()
    stream = io.BytesIO()
    with zipfile.ZipFile(stream,'w',zipfile.ZIP_DEFLATED) as z:
        for f in [a.worker,*a.file]:
            f = Path(f).resolve()
            assert f.is_file()
            z.write(f,f.name)
    data = stream.getvalue()
    payload = dict(stage=a.stage,worker=Path(a.worker).name,seconds=a.seconds,args=a.arg,skip_suffix=a.skip_suffix,
                   archive_sha256=hashlib.sha256(data).hexdigest(),archive=base64.b64encode(data).decode())
    with source.open('x',encoding='utf-8') as f:
        f.write('PAYLOAD = '+repr(payload)+'\n'+(HERE/'stage_controller.py').read_text(encoding='utf-8'))
    subprocess.run([sys.executable,'-B',str(HERE/'ssh_once.py'),str(source),a.stage+'-capture',
                    '--ip','13.49.240.46','--seconds',str(a.seconds+75)],check=True)
    capture = HERE/(a.stage+'-capture')
    r = json.loads((capture/'stdout.txt').read_text(encoding='utf-8'))
    out = capture/'files'
    out.mkdir(exist_ok=False)
    receipt = {}
    for name, item in r['artifacts'].items():
        target = out/name
        assert target.resolve().is_relative_to(out.resolve())
        raw = base64.b64decode(item['base64'])
        assert len(raw)==item['bytes'] and hashlib.sha256(raw).hexdigest()==item['sha256']
        target.parent.mkdir(parents=True,exist_ok=True)
        with target.open('xb') as f:
            f.write(raw)
        receipt[name] = {k:v for k,v in item.items() if k!='base64'}
    with (capture/'retrieval.json').open('x',encoding='utf-8') as f:
        json.dump(receipt,f,indent=2)
    print(json.dumps({'retrieved_files':len(receipt),'path':str(out),'stage_returncode':r['returncode']}))
    if r['returncode'] != 0:
        raise SystemExit(r['returncode'] if r['returncode']>0 else 1)

if __name__ == '__main__':
    main()
