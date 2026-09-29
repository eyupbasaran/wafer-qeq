"""Fresh local archive verification and one bounded, captured remote operation."""
import argparse
import ast
import datetime
import hashlib
import json
from pathlib import Path
import subprocess
import time

HERE = Path(__file__).resolve().parent
ARCHIVE = HERE.parent / 'overnight_research_20260910/generic_spmv_v1/device-evidence-v1'
SPEC = [
    ('simfab_traces/stream0', 2523801936, '29efd0740a9a98a91e945dea634c43cc9ba75d2a87105f2e27cfef707cc9e4de'),
    ('simfab_traces/stream1', 2691022568, 'aa2022af1e09b32136fec25e23fe6f265b7bde79a300eb09591c8b70b47761eb'),
]

def identity(s):
    return (s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns)

def main():
    if not __debug__:
        raise RuntimeError('Python optimization must be disabled for safety checks')
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--launch', action='store_true')
    args = parser.parse_args()
    args.output.mkdir(exist_ok=False)
    def save(name, data):
        with (args.output / name).open('x', encoding='utf8') as f:
            json.dump(data, f, indent=2)
    code = (HERE / 'remove_verified_remote.py').read_bytes()
    ast.parse(code)
    manifest = json.loads((ARCHIVE / 'retrieval_manifest.json').read_bytes())
    checked = []
    # Check both complete streams and the small metadata retained with them.
    expected = SPEC + [(name, manifest[name]['bytes'], manifest[name]['sha256'])
                       for name in ('simfab_traces/metadata', 'simfab_traces/global_simdata.json')]
    for name, size, sha in expected:
        assert manifest[name] == dict(bytes=size, sha256=sha)
        p = ARCHIVE / name
        assert p.is_file() and not p.is_symlink()
        before = p.stat()
        assert before.st_size == size
        h = hashlib.sha256()
        with p.open('rb') as f:
            while block := f.read(8 * 1024 * 1024):
                h.update(block)
        assert h.hexdigest() == sha and identity(before) == identity(p.stat())
        checked.append(dict(path=str(p), bytes=size, sha256=sha))
    save('local-verification.json', checked)
    if not args.launch:
        print(json.dumps(dict(local_verification_passed=True, network_connections=0)))
        return 0
    command = ['ssh', '-i', 'C:/Users/eyupa/Desktop/crbrs.pem',
               '-o', 'BatchMode=yes', '-o', 'StrictHostKeyChecking=yes',
               '-o', 'ConnectionAttempts=1', '-o', 'ConnectTimeout=15',
               '-o', 'ServerAliveInterval=10', '-o', 'ServerAliveCountMax=2',
               'ubuntu@13.48.56.68', 'timeout -k 2s 55s /usr/bin/python3 -I -B -']
    save('intent.json', dict(command=command, remote_script_sha256=hashlib.sha256(code).hexdigest(),
                            utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                            remote_mutation='unlink only two user-approved stream files', retry=False))
    started = time.monotonic()
    result = dict(passed=False, processes=0)
    p = None
    with (args.output / 'stdout.jsonl').open('xb') as out, (args.output / 'stderr.txt').open('xb') as err:
        try:
            p = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=out, stderr=err)
            result['processes'] = 1
            p.communicate(code, timeout=70)
        except BaseException as exc:
            result['error'] = repr(exc)
        finally:
            if p is not None and p.poll() is None:
                p.kill()
                try:
                    p.communicate(timeout=5)
                except BaseException as exc:
                    result['termination_error'] = repr(exc)
    if p is not None:
        result.update(returncode=p.poll(), known_ssh_terminated=p.poll() is not None)
    events = []
    for line in (args.output / 'stdout.jsonl').read_bytes().splitlines():
        try:
            events.append(json.loads(line))
        except (ValueError, UnicodeError) as exc:
            result['error'] = 'Incomplete or invalid remote evidence: ' + repr(exc)
            break
    complete = [event for event in events if event.get('event') == 'complete']
    result.update(wall_seconds=time.monotonic()-started,
                  passed=result.get('returncode') == 0 and len(complete) == 1 and 'error' not in result,
                  completion=complete)
    save('result.json', result)
    print(json.dumps(result, indent=2))
    return 0 if result['passed'] else 2

if __name__ == '__main__':
    raise SystemExit(main())
