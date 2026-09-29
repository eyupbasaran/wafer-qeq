NAMESPACE='/home/ubuntu/qeq-checkpoint-probe-selected-20260922-compile-v1'
ARCHIVE_SHA='7db1bb99d9c257eb825e23ca92ac69b3cd3c2adb3b48ef8d28ae15664f9e28c3'
MANIFEST_SHA='f956cf2045a9bca2ef686c17a206107301d89745cc435092ade41123feb83f54'
import hashlib,io,json,os,sys,tarfile
from pathlib import Path, PurePosixPath
assert Path('/sys/devices/virtual/dmi/id/board_asset_tag').read_text().strip()=='i-05427334d0e0bf830'
root=Path(NAMESPACE)
assert root.parent==Path('/home/ubuntu') and root.name.startswith('qeq-checkpoint-probe-selected-') and not root.exists()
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
