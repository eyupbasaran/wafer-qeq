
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
