"""One stock-only R1 1000-step stage; invoked once over stdin, never retries."""
import base64
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import signal
import stat
import subprocess
import sys
import time

ROOT = Path('/home/ubuntu/qeq-heldout-r1-1000-20260910-v1')
WORK = ROOT / 'run'
BINARY = '/home/ubuntu/waferqeq-tools/lammps-c4fe7a5b/src/lmp_serial'
BINARY_SHA = 'b1f50c8155c4150e7b1292796ae10d9f67ce0c0269df1dbdb540c09eb244319b'
EXPECTED = {
    'in.water.qeq': '65f498f8c5f0490bd8f71c221c4a133460da93329f454afef5606ce92673fc87',
    'data.water': '6838a18d795410012ddc4810c4efdf615154de9eff75d807ed481f4a697f7f3f',
    'qeq_ff.water': '526dea2d55d748caed94734139dda66064e194f74f46eee9b0f511eead38b7d1',
    'LICENSE': 'be38e38d9482c2beae35408e413045b4363e0e067b0d9f31549047948637a7ed',
}
TOTAL_LIMIT = 64 * 1024**2
FILE_LIMIT = 16 * 1024**2
FREE_FLOOR = 512 * 1024**2
METADATA_RESERVE = 256 * 1024
WIRE_LIMIT = 90 * 1024**2
LIMITS = dict(cpu_seconds=600, wall_seconds=660, address_space_bytes=6*1024**3,
              per_file_bytes=FILE_LIMIT, total_output_bytes=TOTAL_LIMIT,
              free_disk_floor_bytes=FREE_FLOOR, sample_seconds=0.1,
              cleanup_seconds=10, wire_bytes=WIRE_LIMIT,
              sampled_limits_are_not_hard_quotas=True)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def write_json(path, obj):
    with path.open('x', encoding='utf8', newline='\n') as f:
        json.dump(obj, f, indent=2, allow_nan=False)
        f.write('\n')


def derive(original):
    text = original.decode('utf8').replace('\r\n', '\n')
    matches = [line for line in text.splitlines()
               if line.split() == 'thermo_style custom step temp press density vol'.split()]
    if len(matches) != 1 or text.count('run 20') != 1:
        raise ValueError('Frozen input structure mismatch')
    old = matches[0]
    thermo = [line for line in text.splitlines() if line.split() == ['thermo','10']]
    if len(thermo) != 1:
        raise ValueError('Frozen thermo cadence mismatch')
    text = text.replace(thermo[0], 'thermo 100')
    text = text.replace(old, 'thermo_style custom step atoms temp pe ke etotal press density vol\n'
                        'thermo_modify format float %.17g')
    return text.replace('run 20',
        'dump capture all custom 1000 state.dump id type x y z q vx vy vz\n'
        'dump_modify capture sort id format line "%d %d %.17g %.17g %.17g %.17g %.17g %.17g %.17g"\n'
        'run 1000').encode()


def validate_payload(payload):
    if set(payload) != {'files', 'protocol'}:
        raise ValueError('Unexpected top-level payload keys')
    if set(payload['files']) != set(EXPECTED) | {'in.pilot'}:
        raise ValueError('Unexpected input file set')
    result = {}
    for name, meta in payload['files'].items():
        if set(meta) != {'base64', 'sha256', 'size'}:
            raise ValueError('Unexpected input metadata')
        data = base64.b64decode(meta['base64'], validate=True)
        if len(data) != meta['size'] or sha(data) != meta['sha256']:
            raise ValueError('Payload identity mismatch: ' + name)
        if name in EXPECTED and sha(data) != EXPECTED[name]:
            raise ValueError('Frozen source identity mismatch: ' + name)
        result[name] = data
    if result['in.pilot'] != derive(result['in.water.qeq']):
        raise ValueError('Derived input differs from the frozen transformation')
    if sum(map(len, result.values())) > 2*1024**2:
        raise ValueError('Input package unexpectedly large')
    return result


def inventory(path):
    out = {}
    for p in sorted(path.rglob('*')):
        st = p.lstat()
        if stat.S_ISLNK(st.st_mode):
            raise ValueError('Evidence symlink forbidden')
        if stat.S_ISREG(st.st_mode):
            out[p.relative_to(path).as_posix()] = dict(size=st.st_size, sha256=digest(p))
        elif not stat.S_ISDIR(st.st_mode):
            raise ValueError('Evidence special file forbidden')
    return out


def sample_output(path):
    sizes = []
    for p in path.rglob('*'):
        st = p.lstat()
        if stat.S_ISLNK(st.st_mode) or not (stat.S_ISREG(st.st_mode) or stat.S_ISDIR(st.st_mode)):
            raise RuntimeError('Unexpected output file type')
        if stat.S_ISREG(st.st_mode):
            sizes.append(st.st_size)
    return sum(sizes), max(sizes, default=0), shutil.disk_usage(path).free


def group_members(pgid):
    """Linux own-PGID census, including a reaped leader's live descendants."""
    result = []
    for p in Path('/proc').iterdir():
        if not p.name.isdigit():
            continue
        try:
            text = (p/'stat').read_text()
            fields = text[text.rindex(')')+2:].split()
            if int(fields[2]) == pgid and fields[0] != 'Z':
                result.append(int(p.name))
        except (FileNotFoundError, ProcessLookupError):
            continue
    return result


def terminate_owned(child):
    errors = []
    for sig in (signal.SIGTERM, signal.SIGKILL):
        try:
            os.killpg(child.pid, sig)
        except ProcessLookupError:
            pass
        except Exception as exc:
            errors.append(repr(exc))
        end = time.monotonic()+5
        while time.monotonic() < end:
            child.poll()
            try:
                members = group_members(child.pid)
            except Exception as exc:
                errors.append(repr(exc))
                break  # Unknown state still proceeds to SIGKILL.
            if child.returncode is not None and not members:
                return not errors, errors
            time.sleep(0.05)
    try:
        ended = child.poll() is not None and not group_members(child.pid)
    except Exception as exc:
        errors.append(repr(exc)); ended = False
    return ended and not errors, errors


def child_limits():
    import resource
    resource.setrlimit(resource.RLIMIT_CPU, (600, 600))
    resource.setrlimit(resource.RLIMIT_AS, (6*1024**3, 6*1024**3))
    resource.setrlimit(resource.RLIMIT_FSIZE, (FILE_LIMIT, FILE_LIMIT))
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))


def run_child(record):
    import resource
    before = resource.getrusage(resource.RUSAGE_CHILDREN)
    start = time.monotonic()
    child = None
    record.update(source_process_count=0, guard_failure=None, known_terminated=False,
                  peak_output_bytes=0, min_free_bytes=shutil.disk_usage(WORK).free,
                  cleanup_errors=[])
    try:
        with (WORK/'stdout.txt').open('xb') as stdout, (WORK/'stderr.txt').open('xb') as stderr:
            child = subprocess.Popen(record['command'], cwd=WORK, env=record['environment'],
                                     stdin=subprocess.DEVNULL, stdout=stdout, stderr=stderr,
                                     start_new_session=True, preexec_fn=child_limits)
            record['source_process_count'] = 1
            record['pid'] = child.pid
            while True:
                total, largest, free = sample_output(WORK)
                record['peak_output_bytes'] = max(record['peak_output_bytes'], total)
                record['min_free_bytes'] = min(record['min_free_bytes'], free)
                if total > TOTAL_LIMIT-METADATA_RESERVE or largest > FILE_LIMIT or free < FREE_FLOOR:
                    raise RuntimeError('Output/disk guard failed')
                if child.poll() is not None:
                    if group_members(child.pid):
                        raise RuntimeError('Live owned descendants after leader exit')
                    record['known_terminated'] = True
                    break
                if time.monotonic()-start >= 660:
                    raise TimeoutError('R1_1000 wall limit reached')
                try:
                    child.wait(timeout=0.1)
                except subprocess.TimeoutExpired:
                    pass
    except BaseException as exc:
        record['guard_failure'] = repr(exc)
    finally:
        if child is not None:
            if not record['known_terminated']:
                ended, errors = terminate_owned(child)
                record['known_terminated'] = ended
                record['cleanup_errors'] = errors
            record['returncode'] = child.returncode
        else:
            record['returncode'] = None
        after = resource.getrusage(resource.RUSAGE_CHILDREN)
        record.update(elapsed_seconds=time.monotonic()-start,
                      cpu_user_seconds=after.ru_utime-before.ru_utime,
                      cpu_system_seconds=after.ru_stime-before.ru_stime,
                      utc_finished=datetime.now(timezone.utc).isoformat())
    record['process_passed'] = (record['source_process_count'] == 1 and
        record['known_terminated'] and record['returncode'] == 0 and
        record['guard_failure'] is None and not record['cleanup_errors'])
    return record


def emit_evidence(record):
    write_json(WORK/'result.json', record)
    manifest = inventory(WORK)
    if sum(x['size'] for x in manifest.values()) > TOTAL_LIMIT-METADATA_RESERVE:
        raise RuntimeError('Final output exceeds bounded retrieval allowance; partials retained remotely')
    write_json(WORK/'evidence-manifest.json', manifest)
    all_files = inventory(WORK)
    files = {name: dict(meta, base64=base64.b64encode((WORK/name).read_bytes()).decode())
             for name, meta in all_files.items()}
    envelope = dict(schema='qeq-stock-md-r1-1000-v1', result=record, manifest=manifest,
                    manifest_sha256=all_files['evidence-manifest.json']['sha256'], files=files)
    wire = json.dumps(envelope, separators=(',', ':'), allow_nan=False).encode()
    if len(wire) > WIRE_LIMIT:
        raise RuntimeError('Wire cap exceeded; partials retained remotely')
    sys.stdout.buffer.write(wire)
    sys.stdout.buffer.flush()


def install_interrupt_handlers():
    def interrupted(signum, frame):
        raise InterruptedError('R1_1000 parent signal '+str(signum))
    for signum in (signal.SIGTERM, signal.SIGHUP, signal.SIGINT):
        signal.signal(signum, interrupted)


def main():
    os.umask(0o077)
    if os.getuid() != 1000 or Path.home() != Path('/home/ubuntu') or platform.node() != 'ip-172-31-47-234':
        raise RuntimeError('Unexpected host identity')
    payload_bytes = sys.stdin.buffer.read(3*1024**2+1)
    if len(payload_bytes) > 3*1024**2:
        raise ValueError('Input wire cap exceeded')
    payload = json.loads(payload_bytes)
    files = validate_payload(payload)
    binary = Path(BINARY)
    if binary.is_symlink() or not binary.is_file() or digest(binary) != BINARY_SHA:
        raise RuntimeError('Stock binary identity mismatch')
    if shutil.disk_usage(ROOT.parent).free < FREE_FLOOR+TOTAL_LIMIT:
        raise RuntimeError('Insufficient free space before namespace creation')
    ROOT.mkdir(mode=0o700)  # Exclusive: never reopen, remove, or reuse an old namespace.
    WORK.mkdir(mode=0o700)
    for name, data in files.items():
        with (WORK/name).open('xb') as f:
            f.write(data)
    write_json(WORK/'protocol.json', payload['protocol'])
    record = dict(scope='stock-only R1 1000-step fixed snapshot stage; no exporter or candidate solver',
        namespace=str(WORK), hostname=platform.node(), uid=os.getuid(),
        utc_started=datetime.now(timezone.utc).isoformat(), limits=LIMITS,
        binary_path=BINARY, binary_sha256=BINARY_SHA,
        payload_sha256=sha(payload_bytes),
        command=[BINARY, '-in', 'in.pilot', '-log', 'log.lammps'],
        environment=dict(PATH='/usr/bin:/bin', HOME='/home/ubuntu', LANG='C',
                         LC_ALL='C', OMP_NUM_THREADS='1'),
        input_identities={name: dict(size=len(data), sha256=sha(data)) for name,data in files.items()})
    write_json(WORK/'intent.json', record)
    install_interrupt_handlers()
    record = run_child(record)
    emit_evidence(record)
    return 0 if record['process_passed'] else 2


if __name__ == '__main__':
    raise SystemExit(main())
