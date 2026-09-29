"""Prepare or make exactly one bounded SSH connection for fixed R1_1000."""
import argparse
import base64
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path, PurePosixPath
import shlex
import subprocess
import threading
import time
import remote_pilot as remote

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parents[1]/'research_question_20260909/workload_pilot/acquisition_candidates/water3000-c4fe7a5b'
HOST = 'ubuntu@13.48.56.68'
KEY = Path('C:/Users/eyupa/Desktop/crbrs.pem')
STDERR_LIMIT = 1024**2


def save(path, obj):
    with path.open('x', encoding='utf8', newline='\n') as f:
        json.dump(obj, f, indent=2, allow_nan=False)
        f.write('\n')


def make_payload():
    files = {name:(SOURCE/name).read_bytes() for name in remote.EXPECTED}
    for name, wanted in remote.EXPECTED.items():
        if remote.sha(files[name]) != wanted:
            raise ValueError('Frozen input mismatch: '+name)
    files['in.pilot'] = remote.derive(files['in.water.qeq'])
    protocol = dict(sampling_protocol_sha256=remote.digest(HERE/'SAMPLING_PROTOCOL.md'),
        stage_plan_sha256=remote.digest(HERE/'PLAN.md'),
        lammps_commit='c4fe7a5bcf91f6b1ee634b1f79c55d671fa0badf',
        scope='R1_1000 stock-only fixed evolved snapshot; no fresh-fix matrix qualification yet',
        seed=4928459, steps=1000, timestep_fs=0.5, dump_steps=[0,1000],
        thermo_steps=list(range(0,1001,100)), binary_path=remote.BINARY, binary_sha256=remote.BINARY_SHA,
        shared_changes=['LF in derived input only; original bytes preserved',
                        'thermo fields/17-digit formatting and two sorted state captures',
                        'thermo cadence10 replaced by100; run20 replaced by1000; chemical/integrator settings unchanged'],
        restrictions=['one stock serial child','no exporter','no compiler or simulator',
                      'no retry','no prior evidence changes or cleanup'], limits=remote.LIMITS)
    payload = dict(protocol=protocol, files={name:dict(base64=base64.b64encode(data).decode(),
                         size=len(data), sha256=remote.sha(data)) for name,data in files.items()})
    remote.validate_payload(payload)
    return payload


def prepare():
    payload = make_payload()
    out = HERE/'prepared'
    out.mkdir()
    for name, meta in payload['files'].items():
        with (out/name).open('xb') as f:
            f.write(base64.b64decode(meta['base64']))
    save(out/'protocol.json', payload['protocol'])
    wire = json.dumps(payload, separators=(',', ':'), allow_nan=False).encode()
    with (out/'payload.json').open('xb') as f:
        f.write(wire)
    save(out/'seal.json', dict(payload_sha256=remote.sha(wire),
        remote_script_sha256=remote.digest(HERE/'remote_pilot.py'),
        launcher_sha256=remote.digest(HERE/'launch_pilot.py'),
        sampling_protocol_sha256=remote.digest(HERE/'SAMPLING_PROTOCOL.md'),
        stage_plan_sha256=remote.digest(HERE/'PLAN.md')))
    return dict(prepared=str(out), payload_bytes=len(wire), payload_sha256=remote.sha(wire))


def verify_prepared():
    wire = (HERE/'prepared/payload.json').read_bytes()
    seal = json.loads((HERE/'prepared/seal.json').read_text())
    expected = dict(payload_sha256=remote.sha(wire),
        remote_script_sha256=remote.digest(HERE/'remote_pilot.py'),
        launcher_sha256=remote.digest(HERE/'launch_pilot.py'),
        sampling_protocol_sha256=remote.digest(HERE/'SAMPLING_PROTOCOL.md'),
        stage_plan_sha256=remote.digest(HERE/'PLAN.md'))
    if seal != expected or json.loads(wire) != make_payload():
        raise ValueError('Prepared payload/source/protocol changed')
    for name, meta in json.loads(wire)['files'].items():
        if (HERE/'prepared'/name).read_bytes() != base64.b64decode(meta['base64']):
            raise ValueError('Prepared readable input changed')
    return wire, seal


def ssh_command(script):
    return ['ssh','-i',str(KEY),'-o','BatchMode=yes','-o','ConnectionAttempts=1',
            '-o','ConnectTimeout=15','-o','StrictHostKeyChecking=yes',HOST,
            'python3 -B -c '+shlex.quote(script)]


def capture(cmd, wire, directory):
    """Bound stdout bytes while retaining raw partials; one Popen, no retry."""
    fail = threading.Event()
    errors = []
    start = time.monotonic()
    result = dict(returncode=None, failure=None, known_terminated=False,
                  ssh_process_count=0, transport_limit_seconds=720,
                  active_wait_seconds=712, cleanup_reserve_seconds=8)
    child = None
    handles = []
    threads = []
    def reader(src, dst, cap):
        size = 0
        try:
            while True:
                chunk = src.read(65536)
                if not chunk:
                    break
                if size+len(chunk) > cap:
                    dst.write(chunk[:max(0, cap-size)])
                    raise RuntimeError('Transport stream exceeds cap')
                dst.write(chunk); size += len(chunk)
        except BaseException as exc:
            errors.append(repr(exc)); fail.set()
        finally:
            dst.flush()
    def writer():
        try:
            child.stdin.write(wire); child.stdin.close()
        except BaseException as exc:
            errors.append(repr(exc)); fail.set()
    try:
        for name in ('stdout.wire.json', 'stderr.raw'):
            handles.append((directory/name).open('xb'))
        child = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                 stderr=subprocess.PIPE)
        result['ssh_process_count'] = 1
        threads = [threading.Thread(target=reader,args=(child.stdout,handles[0],remote.WIRE_LIMIT),daemon=True),
                   threading.Thread(target=reader,args=(child.stderr,handles[1],STDERR_LIMIT),daemon=True),
                   threading.Thread(target=writer,daemon=True)]
        for t in threads:
            t.start()
        while child.poll() is None:
            if fail.is_set():
                raise RuntimeError('Transport stream failure')
            if time.monotonic()-start >= 712:
                raise TimeoutError('Transport deadline; no retry')
            try:
                child.wait(timeout=0.1)
            except subprocess.TimeoutExpired:
                pass
        result['returncode'] = child.returncode
        result['known_terminated'] = True
    except BaseException as exc:
        result['failure'] = repr(exc)
    finally:
        if child is not None and child.poll() is None:
            try:
                child.kill(); child.wait(timeout=5)
                result['known_terminated'] = True
            except BaseException as exc:
                errors.append('SSH termination: '+repr(exc))
        if child is not None:
            result['returncode'] = child.poll()
        for t in threads:
            t.join(timeout=1)
        live = any(t.is_alive() for t in threads)
        if live:
            errors.append('Stream worker did not stop; raw capture incomplete')
        else:
            for f in handles:
                f.close()
        result.update(stream_errors=errors, elapsed_seconds=time.monotonic()-start,
                      remote_termination_not_inferred_from_transport_failure=True)
    return result


def validate_envelope(envelope):
    if set(envelope) != {'schema','result','manifest','manifest_sha256','files'} or envelope['schema'] != 'qeq-stock-md-r1-1000-v1':
        raise ValueError('Unexpected evidence envelope')
    files = envelope['files']; manifest = envelope['manifest']
    if set(files) != set(manifest) | {'evidence-manifest.json'} or not files or len(files) > 32:
        raise ValueError('Unexpected evidence inventory')
    decoded = {}; total = 0
    for name, meta in files.items():
        p = PurePosixPath(name)
        if p.is_absolute() or len(p.parts) != 1 or name in ('.','..') or '\\' in name or ':' in name:
            raise ValueError('Unsafe evidence path')
        if set(meta) != {'base64','size','sha256'} or not isinstance(meta['size'],int) or not 0 <= meta['size'] <= remote.FILE_LIMIT:
            raise ValueError('Unexpected evidence metadata')
        data = base64.b64decode(meta['base64'], validate=True)
        total += len(data)
        if len(data) != meta['size'] or remote.sha(data) != meta['sha256'] or total > remote.TOTAL_LIMIT:
            raise ValueError('Evidence size/hash mismatch')
        if name in manifest and manifest[name] != {k:meta[k] for k in ('size','sha256')}:
            raise ValueError('Manifest entry mismatch')
        decoded[name] = data
    if remote.sha(decoded['evidence-manifest.json']) != envelope['manifest_sha256'] or json.loads(decoded['evidence-manifest.json']) != manifest:
        raise ValueError('Manifest identity mismatch')
    if 'result.json' not in decoded or json.loads(decoded['result.json']) != envelope['result']:
        raise ValueError('Result identity mismatch')
    return decoded


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('mode',choices=('prepare','launch'))
    args = ap.parse_args()
    if args.mode == 'prepare':
        print(json.dumps(prepare(), indent=2)); return 0
    wire, seal = verify_prepared()
    if not KEY.is_file():
        raise FileNotFoundError('Expected SSH key absent')
    save(HERE/'pilot-launch-intent.json', dict(utc=datetime.now(timezone.utc).isoformat(),
         host=HOST, namespace=remote.WORK.as_posix(), one_ssh_process=True, retry=False,
         transport_seconds=720, seal=seal))
    out = HERE/'pilot-transport-capture'; out.mkdir()
    record = capture(ssh_command((HERE/'remote_pilot.py').read_text(encoding='utf8')), wire, out)
    try:
        if record['stream_errors'] or not record['known_terminated']:
            raise ValueError('Incomplete transport capture')
        decoded = validate_envelope(json.loads((out/'stdout.wire.json').read_bytes()))
        target = HERE/'retrieved'; target.mkdir()
        target = target/'run'; target.mkdir()
        for name, data in decoded.items():
            with (target/name).open('xb') as f:
                f.write(data)
        record['retrieved_files'] = len(decoded)
        record['retrieved_bytes'] = sum(map(len, decoded.values()))
        record['process_passed'] = json.loads(decoded['result.json'])['process_passed']
        record['retrieved'] = str(target)
    except BaseException as exc:
        record['retrieval_failure'] = repr(exc)
    save(out/'capture.json', record)
    print(json.dumps(record, indent=2))
    return 0 if record.get('process_passed') and record['returncode'] == 0 and not record.get('failure') and not record.get('retrieval_failure') else 2


if __name__ == '__main__':
    raise SystemExit(main())
