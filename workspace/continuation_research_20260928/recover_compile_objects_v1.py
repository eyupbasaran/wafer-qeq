"""One read-only recovery of exactly the two failed-object paths in compiler stderr."""
import base64
import hashlib
import importlib.util
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ADAPTER = HERE / 'sdk_resident_compile_tools_v1/adapter.py'
PIN = '52908f6ab1d8501510c20b145ae196a943332352102e084ff47b57a4da858fe4'
assert hashlib.sha256(ADAPTER.read_bytes()).hexdigest() == PIN
spec = importlib.util.spec_from_file_location('object_recovery_adapter', ADAPTER)
a = importlib.util.module_from_spec(spec)
spec.loader.exec_module(a)
c, _ = a.dependencies()
root = HERE / 'sdk_resident_compile_v1'
p = a.prepared(c, root)
REMOTE = r'''
import base64, hashlib, json, os, pathlib, stat
assert pathlib.Path('/proc/sys/kernel/random/boot_id').read_text().strip() == 'f8e6ec29-0289-483e-b26e-de0fb325fd54'
assert os.getuid() == 1000
parent = pathlib.Path('/tmp/cslc-7fcdd5')
records = []
for name in ('cslc-a26957678328.o', 'cslc-86cec6c760ec.o'):
    path = parent / name
    item = dict(path=str(path), exists=False)
    try:
        d = parent.lstat()
        assert stat.S_ISDIR(d.st_mode) and d.st_uid == os.getuid()
        s = path.lstat()
        assert stat.S_ISREG(s.st_mode) and s.st_uid == os.getuid()
        assert 0 < s.st_size <= 16 * 1048576
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
        with os.fdopen(fd, 'rb') as f:
            assert os.fstat(f.fileno()).st_ino == s.st_ino
            data = f.read(16 * 1048576 + 1)
        assert len(data) == s.st_size and data.startswith(b'\x7fELF')
        item.update(exists=True, bytes=len(data), sha256=hashlib.sha256(data).hexdigest(), base64=base64.b64encode(data).decode())
    except FileNotFoundError:
        pass
    records.append(item)
print(json.dumps(dict(status='PASS_EXACT_OBJECT_READ_ONLY_OBSERVATION', remote_writes=0, records=records)))
'''
capture, raw = c.run_once(root, 'failed-object-observation-v1', p['command'], REMOTE, 60)
result = json.loads(raw)
for item in result['records']:
    if item['exists']:
        data = base64.b64decode(item.pop('base64'), validate=True)
        assert len(data) == item['bytes'] and hashlib.sha256(data).hexdigest() == item['sha256']
        c.save_bytes(capture / Path(item['path']).name, data)
c.save(capture / 'result.json', result)
print(json.dumps(result, indent=2))
