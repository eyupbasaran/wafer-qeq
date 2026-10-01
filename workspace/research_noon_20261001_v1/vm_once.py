"""One bounded controller invocation, durable intent, no lifecycle retry."""
import argparse
import datetime as dt
import hashlib
import json
import pathlib
import subprocess
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parents[1]
CONTROLLER = ROOT / 'vm_control_20260914/vm_control.py'
PIN = '2780539c3ca2622fd5ebdb1ceac490864696729417e024732b67e6544d32cc94'
DEADLINE = dt.datetime(2026, 10, 1, 9, tzinfo=dt.timezone.utc)

def main():
    p = argparse.ArgumentParser()
    p.add_argument('action', choices=['status', 'start'])
    p.add_argument('capture')
    a = p.parse_args()
    assert hashlib.sha256(CONTROLLER.read_bytes()).hexdigest() == PIN
    assert (DEADLINE - dt.datetime.now(dt.timezone.utc)).total_seconds() > 300
    out = pathlib.Path(__file__).parent / a.capture
    assert out.parent == pathlib.Path(__file__).parent
    out.mkdir(exist_ok=False)
    intent = dict(action=a.action, controller_sha256=PIN,
                  utc=dt.datetime.now(dt.timezone.utc).isoformat(),
                  timeout_seconds=285, retry=False)
    (out / 'intent.json').write_text(json.dumps(intent, indent=2), encoding='utf-8')
    start = time.monotonic()
    with (out / 'stdout.txt').open('xb') as stdout, (out / 'stderr.txt').open('xb') as stderr:
        try:
            r = subprocess.run([sys.executable, '-B', str(CONTROLLER), a.action],
                               stdout=stdout, stderr=stderr, timeout=285, check=False)
            result = dict(returncode=r.returncode, uncertain=r.returncode != 0)
        except subprocess.TimeoutExpired:
            result = dict(returncode=None, uncertain=True, timeout=True)
    result.update(wall_seconds=time.monotonic()-start, action=a.action)
    (out / 'result.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
    print(json.dumps(result))
    print((out / 'stdout.txt').read_text(encoding='utf-8'))
    if result['uncertain']:
        print('Uncertain outcome: only fresh status observation is allowed; do not repeat start.')
    return 0 if not result['uncertain'] else 2

if __name__ == '__main__':
    raise SystemExit(main())
