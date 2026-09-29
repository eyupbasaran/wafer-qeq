NAMESPACE='/home/ubuntu/qeq-checkpoint-trace2-full-20260922-attempt2-compile-v1'
ARCHIVE_SHA='12ab39ab25c86dbf19dff291693590c57e4e643156842a03ff2bbd17fc450d92'
MANIFEST_SHA='7ab6fb23b79ee692792f9fbf88f2eb851da1ec8485e4aef2d99a7b7add1f9060'
import hashlib,io,json,os,sys,tarfile
from pathlib import Path, PurePosixPath
assert Path('/sys/devices/virtual/dmi/id/board_asset_tag').read_text().strip()=='i-05427334d0e0bf830'
root=Path(NAMESPACE)
assert root.parent==Path('/home/ubuntu') and root.name.startswith('qeq-checkpoint-trace2-full-') and not root.exists()
raw=sys.stdin.buffer.read(64*1024**2+1)
assert len(raw)<=64*1024**2 and hashlib.sha256(raw).hexdigest()==ARCHIVE_SHA
with tarfile.open(fileobj=io.BytesIO(raw),mode='r:gz') as t:
    members=t.getmembers();names=[m.name for m in members]
    assert len(names)==len(set(names)) and len(names)<2000 and sum(m.size for m in members)<128*1024**2
    assert all(m.isfile() and not Path(m.name).is_absolute() and '..' not in Path(m.name).parts for m in members)
    root.mkdir(mode=0o700)
    for m in members:
        p=root/m.name;p.parent.mkdir(parents=True,exist_ok=True)
        with p.open('xb') as f:f.write(t.extractfile(m).read())
assert hashlib.sha256((root/'package-manifest.json').read_bytes()).hexdigest()==MANIFEST_SHA
os.chdir(root)
os.execv('/usr/bin/python3',['/usr/bin/python3','-B',str(root/'remote_compile.py')])
