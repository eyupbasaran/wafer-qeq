"""Narrow read-only recognition of the authenticated VM guard and its startup.

The systemd startup case requires the exact service cgroup, root UID, parent PID1,
inherited init argv, wrapped Python comm, and root-owned pinned unit/guard files.
It never exempts arbitrary root Python, child workers, or a service-name prefix.
"""
import hashlib
from pathlib import Path

GUARD_PATH = '/opt/waferqeq-vm-guard/v1/guard.py'
GUARD_SHA = 'bff325b489fb89b08be88da4b1449e1fc4e8952556f77cfa5fcff39e49d7dc83'
SERVICE_PATH = '/etc/systemd/system/waferqeq-vm-guard.service'
SERVICE_SHA = '155f9a737937a1d0cb05683c10958a71e190e754c5b14d31a9e867bbf171a8b5'
SERVICE_CGROUP = '0::/system.slice/waferqeq-vm-guard.service'

def _pinned_root_file(path, expected_sha):
    p = Path(path)
    if not p.is_file() or p.is_symlink(): return False
    meta = p.stat()
    return (meta.st_uid == 0 and not (meta.st_mode & 0o022)
            and hashlib.sha256(p.read_bytes()).hexdigest() == expected_sha)

def verified_guard_probe(entry, uid, comm):
    name = comm[1:-1] if comm.startswith('(') and comm.endswith(')') else comm
    if uid != 0 or not name.lower().startswith('python'): return False
    if not _pinned_root_file(GUARD_PATH, GUARD_SHA): return False
    args = (entry/'cmdline').read_bytes().rstrip(b'\0').split(b'\0')
    allowed = [[b'/usr/bin/python3', GUARD_PATH.encode(), *tail]
               for tail in ([b'tick'], [b'status'], [b'--dry-run', b'status'])]
    if args in allowed: return True
    # systemd labels its pre-exec child '(python3)' while argv still belongs to
    # init. A name alone is insufficient: require the pinned guard service.
    if comm != '(python3)' or args not in ([b'/sbin/init'], [b'/usr/lib/systemd/systemd']):
        return False
    if (entry/'cgroup').read_text().strip() != SERVICE_CGROUP: return False
    raw = (entry/'stat').read_text()
    fields = raw[raw.rfind(')')+2:].split()
    if len(fields) < 20 or int(fields[1]) != 1: return False
    status = (entry/'status').read_text().splitlines()
    live_uid = next(line for line in status if line.startswith('Uid:')).split()[1:]
    if live_uid != ['0','0','0','0']: return False
    return _pinned_root_file(SERVICE_PATH, SERVICE_SHA)
