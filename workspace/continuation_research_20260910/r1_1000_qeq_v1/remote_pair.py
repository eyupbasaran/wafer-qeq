"""One matched fresh-fix QEq pair, zero integrated steps, no retries."""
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

ROOT = Path('/home/ubuntu/qeq-r1-1000-source-20260910-v1')
WORK = ROOT
BINARY = '/home/ubuntu/waferqeq-tools/lammps-c4fe7a5b/src/lmp_serial'
BINARY_SHA = 'b1f50c8155c4150e7b1292796ae10d9f67ce0c0269df1dbdb540c09eb244319b'
BINARIES = {
    'stock': (BINARY, BINARY_SHA),
    'exporter': ('/home/ubuntu/waferqeq-tools/lammps-export-c4fe/src/lmp_serial',
                 '3b67d0883989aa798177fbeded777afc61863d93f4d19b343c9939bf7943e70e'),
}
EXPECTED = {
    'original.in.water.qeq': '65f498f8c5f0490bd8f71c221c4a133460da93329f454afef5606ce92673fc87',
    'original.data.water': '6838a18d795410012ddc4810c4efdf615154de9eff75d807ed481f4a697f7f3f',
    'qeq_ff.water': '526dea2d55d748caed94734139dda66064e194f74f46eee9b0f511eead38b7d1',
    'LICENSE': 'be38e38d9482c2beae35408e413045b4363e0e067b0d9f31549047948637a7ed',
}
INPUT_NAMES = set(EXPECTED) | {'data.water','stock.in','exporter.in','snapshot-provenance.json'}
TOTAL_LIMIT = 128 * 1024**2
FILE_LIMIT = 96 * 1024**2
FREE_FLOOR = 512 * 1024**2
METADATA_RESERVE = 256 * 1024
WIRE_LIMIT = 180 * 1024**2
LIMITS = dict(cpu_seconds=60, wall_seconds=90, address_space_bytes=6*1024**3,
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


def validate_payload(payload):
    if set(payload) != {'files', 'protocol'}:
        raise ValueError('Unexpected top-level payload keys')
    if set(payload['files']) != INPUT_NAMES:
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
    if payload['protocol']['input_identities'] != {
        name: dict(size=len(data), sha256=sha(data)) for name,data in result.items()
    }:
        raise ValueError('Protocol input identity mismatch')
    if result['exporter.in'] != result['stock.in'].replace(b'qeq/reaxff ', b'qeq/reaxff/export '):
        raise ValueError('Unexpected arm difference')
    for name in ('stock.in','exporter.in'):
        runs = [line.split() for line in result[name].decode().splitlines() if line.split()[:1] == ['run']]
        if runs != [['run','0']]:
            raise ValueError('Exactly one run 0 required')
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
    resource.setrlimit(resource.RLIMIT_CPU, (60, 60))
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
                total, largest, free = sample_output(ROOT)
                record['peak_output_bytes'] = max(record['peak_output_bytes'], total)
                record['min_free_bytes'] = min(record['min_free_bytes'], free)
                if total > TOTAL_LIMIT-METADATA_RESERVE or largest > FILE_LIMIT or free < FREE_FLOOR:
                    raise RuntimeError('Output/disk guard failed')
                if child.poll() is not None:
                    if group_members(child.pid):
                        raise RuntimeError('Live owned descendants after leader exit')
                    record['known_terminated'] = True
                    break
                if time.monotonic()-start >= 90:
                    raise TimeoutError('Source arm wall limit reached')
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
    write_json(ROOT/'result.json', record)
    manifest = inventory(ROOT)
    if sum(x['size'] for x in manifest.values()) > TOTAL_LIMIT-METADATA_RESERVE:
        raise RuntimeError('Final output exceeds bounded retrieval allowance; partials retained remotely')
    write_json(ROOT/'evidence-manifest.json', manifest)
    all_files = inventory(ROOT)
    files = {name: dict(meta, base64=base64.b64encode((ROOT/name).read_bytes()).decode())
             for name, meta in all_files.items()}
    envelope = dict(schema='qeq-r1-1000-source-pair-v1', result=record, manifest=manifest,
                    manifest_sha256=all_files['evidence-manifest.json']['sha256'], files=files)
    wire = json.dumps(envelope, separators=(',', ':'), allow_nan=False).encode()
    if len(wire) > WIRE_LIMIT:
        raise RuntimeError('Wire cap exceeded; partials retained remotely')
    sys.stdout.buffer.write(wire)
    sys.stdout.buffer.flush()


def install_interrupt_handlers():
    def interrupted(signum, frame):
        raise InterruptedError('QEq pair parent signal '+str(signum))
    for signum in (signal.SIGTERM, signal.SIGHUP, signal.SIGINT):
        signal.signal(signum, interrupted)


def main():
    global WORK
    os.umask(0o077)
    if os.getuid() != 1000 or Path.home() != Path('/home/ubuntu') or platform.node() != 'ip-172-31-47-234':
        raise RuntimeError('Unexpected host identity')
    payload_bytes = sys.stdin.buffer.read(3*1024**2+1)
    if len(payload_bytes) > 3*1024**2:
        raise ValueError('Input wire cap exceeded')
    payload = json.loads(payload_bytes)
    files = validate_payload(payload)
    for arm,(name,wanted) in BINARIES.items():
        binary = Path(name)
        if binary.is_symlink() or not binary.is_file() or digest(binary) != wanted:
            raise RuntimeError('Binary identity mismatch: '+arm)
    if shutil.disk_usage(ROOT.parent).free < FREE_FLOOR+TOTAL_LIMIT:
        raise RuntimeError('Insufficient free space before namespace creation')
    ROOT.mkdir(mode=0o700)  # Exclusive: never reopen, remove, or reuse an old namespace.
    inputs = ROOT/'inputs'
    inputs.mkdir(mode=0o700)
    for name, data in files.items():
        with (inputs/name).open('xb') as f:
            f.write(data)
    write_json(ROOT/'protocol.json', payload['protocol'])
    record = dict(scope='R1_1000 matched fresh-fix run0 stock/exporter pair; no MD integration',
        namespace=str(ROOT), hostname=platform.node(), uid=os.getuid(),
        utc_started=datetime.now(timezone.utc).isoformat(), limits=LIMITS,
        binaries=BINARIES,
        payload_sha256=sha(payload_bytes),
        input_identities={name: dict(size=len(data), sha256=sha(data)) for name,data in files.items()},
        runs={})
    write_json(ROOT/'intent.json', record)
    install_interrupt_handlers()
    for arm,(binary,wanted) in BINARIES.items():
        WORK = ROOT/arm
        WORK.mkdir(mode=0o700)
        for target, source in (('data.water','data.water'),('qeq_ff.water','qeq_ff.water'),('in.run0',arm+'.in')):
            with (WORK/target).open('xb') as f:
                f.write(files[source])
        env = dict(PATH='/usr/bin:/bin',HOME='/home/ubuntu',LANG='C',LC_ALL='C',OMP_NUM_THREADS='1')
        if arm == 'exporter':
            (WORK/'raw').mkdir(mode=0o700)
            env['WAFERQEQ_EXPORT_DIR'] = str(WORK/'raw')
        child_record = dict(arm=arm,binary_path=binary,binary_sha256=wanted,
            command=[binary,'-in','in.run0','-log','log.lammps'],environment=env,
            namespace=str(WORK),limits=LIMITS,utc_started=datetime.now(timezone.utc).isoformat())
        write_json(WORK/'intent.json',child_record)
        record['runs'][arm] = run_child(child_record)
        write_json(WORK/'result.json',child_record)
        if not child_record['process_passed']:
            break
    record['process_passed'] = len(record['runs']) == 2 and all(r['process_passed'] for r in record['runs'].values())
    record['utc_finished'] = datetime.now(timezone.utc).isoformat()
    emit_evidence(record)
    return 0 if record['process_passed'] else 2


if __name__ == '__main__':
    raise SystemExit(main())
