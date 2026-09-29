"""Pure source adapter: admit one observed read-only SDK mount, never own it."""
import hashlib

PARENT_SHA = '35060790e24302274164db990ababee7887fea09f7dcb757dcb663b279489de7'
EVIDENCE_SHA = '0b4d1e75f90307d5b31dc51830bddbb63ce26f9263d28d7821b16f06c709b91e'

FRAGMENT = '''# PRESERVED-SDK-MOUNT-BEGIN: exact read-only census exception, no signal ownership.
PRESERVED_MOUNT_BOOT = '41b13af5-1e8d-451a-95b9-897015cb561b'
PRESERVED_MOUNT_EXE = '/usr/libexec/apptainer/bin/squashfuse_ll'
PRESERVED_MOUNT_ARGV = [PRESERVED_MOUNT_EXE, '-f', '-o',
    'allow_other,ro,uid=1000,gid=1000,offset=40960', '/proc/self/fd/3',
    '/var/lib/apptainer/mnt/session/rootfs']
PRESERVED_MOUNT_ARGV_SHA = 'c79dfd7da731c0fbce5eec173c4a9df7bced11f5059d80369702cecd180018e4'
PRESERVED_MOUNT_PIN = dict(pid=5277, comm='squashfuse_ll', ppid=1, pgid=5277,
                           start_ticks=691426, uid=1000)

def _verified_preserved_sdk_mount(entry, record):
    import stat
    if any(record.get(k) != v for k, v in PRESERVED_MOUNT_PIN.items()):
        return False
    if entry.name != '5277':
        return False
    if (PROC/'sys/kernel/random/boot_id').read_text().strip() != PRESERVED_MOUNT_BOOT:
        return False
    argv = (entry/'cmdline').read_bytes()
    exact = b'\\0'.join(s.encode() for s in PRESERVED_MOUNT_ARGV) + b'\\0'
    if argv != exact or hashlib.sha256(argv).hexdigest() != PRESERVED_MOUNT_ARGV_SHA:
        return False
    if os.readlink(entry/'exe') != PRESERVED_MOUNT_EXE:
        return False
    image = os.stat(SDK_IMAGE, follow_symlinks=False)
    if not stat.S_ISREG(image.st_mode) or image.st_size != 3456897024:
        return False
    for fd in ('3', '4'):
        path = entry/'fd'/fd
        if os.readlink(path) != SDK_IMAGE:
            return False
        opened = os.stat(path)
        if not stat.S_ISREG(opened.st_mode) or (opened.st_dev, opened.st_ino, opened.st_size) != (image.st_dev, image.st_ino, image.st_size):
            return False
    mounts = []
    for line in (entry/'mountinfo').read_text().splitlines():
        if ' - ' not in line:
            return False
        left, right = line.split(' - ', 1)
        fields, fs = left.split(), right.split()
        if len(fields) < 6 or len(fs) < 3:
            return False
        if fields[4] == '/var/lib/apptainer/mnt/session/rootfs':
            mounts.append((fields, fs))
    if len(mounts) != 1:
        return False
    fields, fs = mounts[0]
    if ('ro' not in fields[5].split(',') or 'rw' in fields[5].split(',') or
        fs[0] != 'fuse.squashfuse_ll' or fs[1] != 'squashfuse_ll' or
        'ro' not in fs[2].split(',') or 'rw' in fs[2].split(',')):
        return False
    # Re-read exact process identity after inspecting argv, exe, and file handles.
    raw = (entry/'stat').read_text()
    fields = raw[raw.rfind(')') + 2:].split()
    if raw.split(' ', 1)[0] != '5277' or raw[raw.find('(')+1:raw.rfind(')')] != 'squashfuse_ll':
        return False
    if len(fields) < 20 or fields[0] == 'Z' or (int(fields[1]), int(fields[2]), int(fields[19])) != (1, 5277, 691426):
        return False
    lines = (entry/'status').read_text().splitlines()
    uid = next(line for line in lines if line.startswith('Uid:')).split()[1:]
    if uid != ['1000', '1000', '1000', '1000']:
        return False
    return True

def verified_preserved_sdk_mount(entry, record):
    try:
        return _verified_preserved_sdk_mount(entry, record)
    except (FileNotFoundError, ProcessLookupError):
        # A missing FD/exe/image/mount proof must not hide a still-live process.
        # Only actual PID disappearance retains the outer census skip behavior.
        (entry/'stat').read_text()
        return False
# PRESERVED-SDK-MOUNT-END

'''


def edits():
    return [
        ('def process_inventory(proc=PROC):', FRAGMENT+'def process_inventory(proc=PROC):'),
        ("                        raise ValueError('SDK mount helper identity changed during census')\n",
         "                        raise ValueError('SDK mount helper identity changed during census')\n"
         "                    record['verified_preserved_sdk_mount'] = verified_preserved_sdk_mount(entry, record)\n"),
        ("if identity in INFRA_PINS or p.get('verified_guard_probe') is True or witnessed_mount:",
         "if identity in INFRA_PINS or p.get('verified_guard_probe') is True or witnessed_mount or p.get('verified_preserved_sdk_mount') is True:"),
    ]


def adapt(raw: bytes) -> bytes:
    if hashlib.sha256(raw).hexdigest() != PARENT_SHA:
        raise ValueError('Exact preserved full-compile-v1 host admission required')
    ending = b'\r\n' if b'\r\n' in raw else b'\n'
    pairs = [(a.encode().replace(b'\n', ending), b.encode().replace(b'\n', ending)) for a, b in edits()]
    result = raw
    for old, new in pairs:
        if result.count(old) != 1:
            raise ValueError('Unique mount-admission hook')
        result = result.replace(old, new, 1)
    original = result
    for old, new in reversed(pairs):
        if original.count(new) != 1:
            raise ValueError('Unique inverse mount-admission hook')
        original = original.replace(new, old, 1)
    if original != raw:
        raise ValueError('Exact reversible host-admission derivation')
    compile(result, 'host_admission.py', 'exec')
    return result
