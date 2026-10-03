"""One bounded SSH operation, with intent and captured outputs; no retry."""
import argparse
import datetime as dt
import hashlib
import ipaddress
import json
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
CONFIG = json.loads((HERE.parent / 'vm_control_20260914/config.json').read_text())


def main():
    p = argparse.ArgumentParser()
    p.add_argument('source')
    p.add_argument('capture')
    p.add_argument('--ip', required=True)
    p.add_argument('--seconds', type=int, default=75)
    args = p.parse_args()
    assert str(ipaddress.IPv4Address(args.ip)) == args.ip
    source = Path(args.source).resolve()
    assert source.parent == HERE and source.is_file()
    assert 1 <= args.seconds <= 600
    capture = HERE / args.capture
    assert capture.parent == HERE
    capture.mkdir(exist_ok=False)
    raw = source.read_bytes()
    command = ['C:/Windows/System32/OpenSSH/ssh.exe', '-o', 'BatchMode=yes', '-o', 'ConnectionAttempts=1',
               '-o', 'ConnectTimeout=10', '-o', 'StrictHostKeyChecking=yes', '-o', 'HostKeyAlias=13.48.56.68',
               '-o', 'ServerAliveInterval=15', '-o', 'ServerAliveCountMax=2',
               '-i', CONFIG['ssh_key'], CONFIG['ssh_user']+'@'+args.ip, 'python3 -']
    intent = {'utc': dt.datetime.now(dt.timezone.utc).isoformat(), 'source_sha256': hashlib.sha256(raw).hexdigest(),
              'source': source.name, 'command': command, 'timeout_seconds': args.seconds, 'automatic_retry': False}
    with (capture / 'intent.json').open('x', encoding='utf-8') as f:
        json.dump(intent, f, indent=2)
    with (capture / 'source.py').open('xb') as f:
        f.write(raw)
    with (capture / 'stdout.txt').open('xb') as out, (capture / 'stderr.txt').open('xb') as err:
        try:
            done = subprocess.run(command, input=raw, stdout=out, stderr=err, timeout=args.seconds)
            result = {'returncode': done.returncode, 'uncertain': done.returncode != 0}
        except subprocess.TimeoutExpired:
            result = {'returncode': None, 'timeout': True, 'uncertain': True}
    with (capture / 'result.json').open('x', encoding='utf-8') as f:
        json.dump(result, f, indent=2)
    print(json.dumps(result))
    if not result['uncertain']:
        text = (capture / 'stdout.txt').read_text(encoding='utf-8')
        try:
            value = json.loads(text)
            print(json.dumps({k: v for k, v in value.items() if k not in ('guard', 'artifacts')}, indent=2))
            if 'guard' in value:
                s = value['guard']['state']
                print(json.dumps({'guard_busy': value['guard'].get('busy'), 'shutdown_requested': s.get('requested'),
                                  'guard_phase': s.get('phase'), 'job_count': len(s.get('jobs', {})),
                                  'unfinished_jobs': {k: v for k, v in s.get('jobs', {}).items() if v.get('phase') != 'received'}}))
        except json.JSONDecodeError:
            print(text[-6000:])
    else:
        print((capture / 'stderr.txt').read_text(encoding='utf-8')[-3000:])
        raise SystemExit(2)


if __name__ == '__main__':
    main()
