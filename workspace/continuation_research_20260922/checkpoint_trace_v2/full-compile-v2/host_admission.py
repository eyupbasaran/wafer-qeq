"""Read-only sampled admission for this compiler on the shared existing host.

No signals, guard transitions, scheduling changes or remote calls live here.
Only the caller's process containment helper may stop its own compiler group.
"""
import hashlib
import json
import os
import time
from pathlib import Path

PROC = Path('/proc')
SCIENTIFIC = ('python', 'cs_python', 'cslc', 'ld.lld', 'clang', 'simfab',
              'simulator', 'apptainer', 'singularity', 'mpirun', 'mpiexec',
              'srun', 'lmp', 'lammps', 'gmx', 'vasp', 'julia', 'matlab',
              'runner.worker', 'runner.listener')
USER_INFRA = {'systemd', '(sd-pam)', 'sd-pam', 'dbus-daemon', 'ssh-agent',
              'sshd', 'sshd-session', 'sftp-server'}


# Exact idle infrastructure from the saved 2026-09-16T19:23:58Z snapshot.
# UID1000 is established by that snapshot's probe filter. No descendant is exempt.
INFRA_PINS = {
    (599, 632, 1000, 'runsvc.sh'),
    (639, 646, 1000, 'node'),
    (860, 700, 1000, 'Runner.Listener'),
}
SDK_IMAGE = '/home/ubuntu/software/cerebras/sdk/cs_sdk/sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif'
GUARD_PATH = '/opt/waferqeq-vm-guard/v1/guard.py'
GUARD_SHA = 'bff325b489fb89b08be88da4b1449e1fc4e8952556f77cfa5fcff39e49d7dc83'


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


# PRESERVED-SDK-MOUNT-BEGIN: exact read-only census exception, no signal ownership.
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
    exact = b'\0'.join(s.encode() for s in PRESERVED_MOUNT_ARGV) + b'\0'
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

def process_inventory(proc=PROC):
    if proc == PROC and Path('/proc/sys/kernel/random/boot_id').read_text().strip() != '41b13af5-1e8d-451a-95b9-897015cb561b':
        raise ValueError('Admission pins belong to a different boot')
    records = []
    entries = [p for p in proc.iterdir() if p.name.isdecimal()]
    if len(entries) > 4096:
        raise ValueError('Process inventory exceeds bounded census')
    for entry in entries:
        try:
            raw = (entry / 'stat').read_text()
            fields = raw[raw.rfind(')') + 2:].split()
            comm = raw[raw.find('(') + 1:raw.rfind(')')]
            uid_line = next(s for s in (entry / 'status').read_text().splitlines() if s.startswith('Uid:'))
            record = dict(pid=int(entry.name), comm=comm, state=fields[0],
                          ppid=int(fields[1]), pgid=int(fields[2]),
                          uid=int(uid_line.split()[1]), start_ticks=int(fields[19]),
                          cpu_ticks=int(fields[11])+int(fields[12]),
                          rss_bytes=max(int(fields[21]), 0)*os.sysconf('SC_PAGE_SIZE'),
                          threads=int(fields[17]))
            if record['state'] != 'Z':
                record['verified_guard_probe'] = verified_guard_probe(entry, record['uid'], comm)
                if record['uid'] == 1000 and comm == 'squashfuse_ll':
                    argv = (entry/'cmdline').read_bytes()
                    if not argv:
                        raise ValueError('SDK mount helper command line unavailable')
                    record['mount_argv_sha256'] = hashlib.sha256(argv).hexdigest()
                    record['mount_exact_image_argument'] = SDK_IMAGE.encode() in argv.rstrip(b'\0').split(b'\0')
                    # Revalidate identity and direct parent after the argv read.
                    check = (entry/'stat').read_text()
                    fields2 = check[check.rfind(')')+2:].split()
                    if (int(fields2[19]),int(fields2[1]),int(fields2[2])) != (record['start_ticks'],record['ppid'],record['pgid']):
                        raise ValueError('SDK mount helper identity changed during census')
                    record['verified_preserved_sdk_mount'] = verified_preserved_sdk_mount(entry, record)
                records.append(record)
        except (FileNotFoundError, ProcessLookupError):
            continue
        # Permission, malformed stat/status and other uncertainty fail admission.
    return records


def ancestry(records, pid):
    bypid = {p['pid']: p for p in records}
    found = set()
    while pid and pid not in found:
        if pid not in bypid:
            raise ValueError('Runner ancestry incomplete')
        found.add(pid)
        pid = bypid[pid]['ppid']
    return found


def classify(records, runner_pid, compiler=None, sdk_mounts=()):
    """No mutation. The compiler tuple is (pid/pgid, pinned start ticks)."""
    own_ancestors = ancestry(records, runner_pid)
    owned = set()
    if compiler is not None:
        pgid, start_ticks = compiler
        leader = next((p for p in records if p['pid'] == pgid), None)
        if leader is not None and leader['start_ticks'] != start_ticks:
            raise ValueError('Compiler PID identity changed')
        # Existing containment also treats surviving members of its own session
        # group as owned after leader exit. Other process groups are never owned.
        owned = {p['pid'] for p in records if p['pgid'] == pgid}
        if own_ancestors & owned:
            raise ValueError('Compiler group overlaps orchestration ancestry')
    foreign = []
    for p in records:
        if p['pid'] in own_ancestors or p['pid'] in owned:
            continue
        identity = (p['pid'],p['start_ticks'],p['uid'],p['comm'])
        witnessed_mount = any(all(p.get(k)==pin[k] for k in ('pid','start_ticks','uid','comm','pgid','mount_argv_sha256')) for pin in sdk_mounts)
        if identity in INFRA_PINS or p.get('verified_guard_probe') is True or witnessed_mount or p.get('verified_preserved_sdk_mount') is True:
            continue
        name = p['comm'].lower()
        scientific = any(key in name for key in SCIENTIFIC)
        unclassified_user_worker = p['uid'] == 1000 and name not in USER_INFRA
        if scientific or unclassified_user_worker:
            foreign.append(dict(p, reason='scientific_process' if scientific else 'unclassified_user_worker'))
    return foreign



def discover_sdk_mount(records, compiler, existing):
    """Recognize at most one directly witnessed child of our pinned SDK creator.

    This grants only a census exception, never signal ownership. argv shape is
    recorded rather than guessed; the exact digest must persist on later reads.
    """
    if compiler is None:
        return []
    pid, start = compiler
    leader = next((p for p in records if p['pid']==pid), None)
    if leader is None:
        return []
    if leader['start_ticks'] != start or leader['uid'] != 1000 or leader['pgid'] != pid:
        raise ValueError('SDK creator identity changed')
    new = []
    for p in records:
        if any(p['pid']==q['pid'] and p['start_ticks']==q['start_ticks'] for q in existing):
            continue
        if p['comm'] != 'squashfuse_ll' or p['uid'] != 1000 or p['ppid'] != pid:
            continue
        if p['pgid'] != p['pid'] or p['start_ticks'] < start or not p.get('mount_argv_sha256'):
            raise ValueError('Unproven SDK mount helper identity')
        new.append(dict(p, observed_parent_pid=pid, observed_parent_start_ticks=start,
                        admission_basis='direct_child_of_pinned_sdk_creator', signal_ownership=False))
    if len(existing)+len(new)>1:
        raise ValueError('Unexpected multiple SDK mount helpers')
    return new


def host_snapshot(records):
    mem = dict(line.split(':', 1) for line in (PROC / 'meminfo').read_text().splitlines())
    return dict(epoch=time.time(), monotonic=time.monotonic(), cpu_count=os.cpu_count(),
                loadavg=(PROC / 'loadavg').read_text().strip(),
                mem_available_bytes=int(mem['MemAvailable'].split()[0])*1024,
                pressure={k:(PROC/'pressure'/k).read_text().strip() for k in ('cpu','memory','io')},
                processes=records)


class SharedHostMonitor:
    def __init__(self, root, job, guard):
        self.root = Path(root)
        self.job = job
        self.guard = guard
        self.runner_pid = os.getpid()
        self.compiler = None
        self.sdk_mounts = []
        self.next_process = 0
        self.next_guard = 0
        self.next_snapshot = 0
        self.conflict = None
        self.started = time.monotonic()
        self.min_available = None
        self.samples = 0
        self.guard_samples = 0

    def append(self, name, value):
        with (self.root/'logs'/name).open('a', encoding='utf8') as f:
            f.write(json.dumps(value, allow_nan=False) + '\n')

    def inspect(self, phase, compiler=None, force=False):
        if self.conflict is not None:
            return self.conflict
        now = time.monotonic()
        if not force and now < self.next_process:
            return None
        self.next_process = now + 2
        try:
            records = process_inventory()
            if compiler is not None and self.compiler is None:
                owner = json.loads((self.root/'logs/compile.owner.json').read_text())
                if owner['pid'] != compiler or owner['pgid'] != compiler:
                    raise ValueError('Pinned compiler owner mismatch')
                self.compiler = (compiler, owner['start_ticks'])
            owned = self.compiler if phase == 'during' else None
            if phase == 'during':
                additions = discover_sdk_mount(records, owned, self.sdk_mounts)
                for pin in additions:
                    self.sdk_mounts.append(pin)
                    self.append('owned_sdk_mounts.jsonl', dict(epoch=time.time(),helper=pin))
            foreign = classify(records, self.runner_pid, owned, self.sdk_mounts)
            self.samples += 1
            guard_state = None
            guard_conflicts = {}
            if force or now >= self.next_guard:
                guard_state = self.guard(['--dry-run', 'status'], timeout=5)
                self.next_guard = time.monotonic() + 10
                self.guard_samples += 1
                jobs = guard_state['state']['jobs']
                guard_conflicts = {k:v for k,v in jobs.items() if k != self.job and v['phase'] != 'received'}
                if phase in ('post_begin','during','after'):
                    if self.job not in jobs or jobs[self.job]['phase'] != 'active':
                        raise ValueError('Own guard job is not active during owned operation')
            if force or now >= self.next_snapshot or foreign or guard_conflicts:
                snapshot = host_snapshot(records)
                snapshot.update(phase=phase, foreign_processes=foreign, witnessed_sdk_mounts=self.sdk_mounts,
                                foreign_guard_jobs=guard_conflicts, guard=guard_state)
                snapshot['pinned_idle_infrastructure'] = [p for p in records if (p['pid'],p['start_ticks'],p['uid'],p['comm']) in INFRA_PINS]
                self.append('host_samples.jsonl', snapshot)
                available = snapshot.get('mem_available_bytes')
                if available is not None:
                    self.min_available = available if self.min_available is None else min(self.min_available, available)
                print(json.dumps(dict(status='COMPILE_PROGRESS',phase=phase,elapsed_seconds=time.monotonic()-self.started,compiler_rss_bytes=sum(p['rss_bytes'] for p in records if owned is not None and p['pgid']==owned[0]),mem_available_bytes=available,minimum_mem_available_bytes=self.min_available,loadavg=snapshot.get('loadavg'),foreign_work_detected=bool(foreign or guard_conflicts))),flush=True)
                self.next_snapshot = time.monotonic() + 30
            if foreign or guard_conflicts:
                self.conflict = dict(reason='foreign_work_detected', phase=phase,
                                     epoch=time.time(), processes=foreign, jobs=guard_conflicts)
        except BaseException as exc:
            self.conflict = dict(reason='shared_host_inventory_uncertain', phase=phase,
                                 epoch=time.time(), error=repr(exc))
        if self.conflict:
            self.append('shared_host_conflict.jsonl', self.conflict)
        return self.conflict

    def probe(self, compiler_pid):
        return self.inspect('during', compiler=compiler_pid)

    def summary(self):
        return dict(process_samples=self.samples, guard_samples=self.guard_samples,
                    witnessed_sdk_mounts=self.sdk_mounts,
                    process_interval_seconds=2, guard_interval_seconds=10,
                    snapshot_interval_seconds=30, conflict=self.conflict,
                    sampled_only=True, host_duration_is_not_device_performance=True)
