"""Remove only the two explicitly approved remote copies after fresh checks."""
import datetime
import hashlib
import json
import os
from pathlib import Path
import shutil
import socket
import stat
import subprocess
import sys

ROOT = Path('/home/ubuntu/qeq-halo-generic-spmv-20260910-v1/simfab_traces')
SPEC = [
    ('stream0', 2523801936, '29efd0740a9a98a91e945dea634c43cc9ba75d2a87105f2e27cfef707cc9e4de', 808695),
    ('stream1', 2691022568, 'aa2022af1e09b32136fec25e23fe6f265b7bde79a300eb09591c8b70b47761eb', 808696),
]

def fingerprint(s):
    return (s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns, s.st_nlink)

def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        while block := f.read(8 * 1024 * 1024):
            h.update(block)
    return h.hexdigest()

def emit(event, **fields):
    print(json.dumps(dict(event=event, **fields)), flush=True)

def main():
    if not __debug__:
        raise RuntimeError('Python optimization must be disabled for safety checks')
    assert os.getuid() == 1000 and socket.gethostname() == 'ip-172-31-47-234'
    assert ROOT.resolve(strict=True) == ROOT
    for directory in (ROOT.parent, ROOT):
        s = directory.lstat()
        assert stat.S_ISDIR(s.st_mode) and s.st_uid == 1000 and not (s.st_mode & 0o022)
    before = shutil.disk_usage(ROOT)
    names_before = sorted(p.name for p in ROOT.iterdir())
    metadata = {p.name: digest(p) for p in ROOT.iterdir()
                if p.name not in ('stream0', 'stream1') and p.is_file()}
    snapshots = {}
    for name, size, sha, inode in SPEC:
        p = ROOT / name
        s = p.lstat()
        assert p.resolve(strict=True) == p and stat.S_ISREG(s.st_mode)
        assert s.st_uid == 1000 and s.st_nlink == 1
        assert s.st_dev == 66305 and s.st_ino == inode and s.st_size == size
        assert digest(p) == sha
        assert fingerprint(p.lstat()) == fingerprint(s)
        snapshots[name] = s
    # Root access is confined to this read-only /proc census, never deletion.
    census_code = r'''import json,os
from pathlib import Path
targets={(66305,808695),(66305,808696)}
matches=[];errors=[];scanned=0
for p in Path('/proc').iterdir():
    if not p.name.isdecimal():continue
    try:
        for fd in (p/'fd').iterdir():
            try:
                s=fd.stat()
                if (s.st_dev,s.st_ino) in targets:matches.append(dict(pid=int(p.name),fd=fd.name))
            except FileNotFoundError:pass
        scanned+=1
    except FileNotFoundError:pass
    except OSError as e:errors.append(dict(pid=int(p.name),error=str(e)))
print(json.dumps(dict(uid=os.getuid(),scanned=scanned,matches=matches,errors=errors)))
'''
    census = subprocess.run(['sudo', '-n', '/usr/bin/python3', '-I', '-B', '-'],
                            input=census_code, text=True, capture_output=True, timeout=10)
    assert census.returncode == 0, 'Read-only open-file census failed: ' + census.stderr
    observed = json.loads(census.stdout)
    assert observed['uid'] == 0 and not observed['matches'] and not observed['errors'], observed
    # Both files must pass all checks before either deletion.
    for name, *_ in SPEC:
        assert fingerprint((ROOT / name).lstat()) == fingerprint(snapshots[name])
    assert sorted(p.name for p in ROOT.iterdir()) == names_before
    emit('predelete_checks_passed', uid=os.getuid(), hostname=socket.gethostname(),
         utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
         disk_before=before._asdict(), process_census=observed,
         metadata_sha256=metadata)
    # Exact filenames only. No recursion, glob, directory removal or cleanup tool.
    for name, *_ in SPEC:
        p = ROOT / name
        assert p.resolve(strict=True) == p
        assert fingerprint(p.lstat()) == fingerprint(snapshots[name])
        p.unlink()
        emit('removed', path=str(p), allocated_bytes=snapshots[name].st_blocks * 512)
    after = shutil.disk_usage(ROOT)
    assert sorted(p.name for p in ROOT.iterdir()) == [n for n in names_before if n not in ('stream0', 'stream1')]
    assert all(digest(ROOT / name) == sha for name, sha in metadata.items())
    emit('complete', removed=[str(ROOT / name) for name, *_ in SPEC],
         preserved_metadata=True, disk_after=after._asdict(),
         available_bytes_delta=after.free - before.free)

if __name__ == '__main__':
    try:
        main()
    except BaseException as exc:
        emit('failure', error=repr(exc))
        sys.exit(2)
