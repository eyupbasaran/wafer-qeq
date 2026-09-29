"""Acknowledge a completely retrieved compile attempt; never confirms Stop."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
from compile_once import SSH, save

HERE = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--attempt', required=True, choices=['compile-v1', 'compile-v2', 'compile-v3'])
    parser.add_argument('--recovery', action='store_true')
    args = parser.parse_args()
    attempt = HERE / args.attempt
    if args.recovery:
        attempt = attempt / 'recovery-v1'
    result = json.loads((attempt / 'result.json').read_text())
    if result['status'] != 'PASS_COMPLETE_RETRIEVAL':
        raise ValueError('A complete verified retrieval is required')
    root = attempt / 'retrieved'
    receipt = hashlib.sha256((root / 'retrieval-manifest.json').read_bytes()).hexdigest()
    if receipt != result['receipt_sha256']:
        raise ValueError('Local receipt changed')
    manifest = json.loads((root / 'retrieval-manifest.json').read_text())
    for name, entry in manifest['files'].items():
        raw = (root / name).read_bytes()
        if len(raw) != entry['bytes'] or hashlib.sha256(raw).hexdigest() != entry['sha256']:
            raise ValueError('Local evidence changed: ' + name)
    capture = attempt / 'acknowledgement'
    capture.mkdir(exist_ok=False)
    code = 'job=' + repr(result['job']) + '\nreceipt=' + repr(receipt) + r'''
import json,pathlib,subprocess
assert pathlib.Path('/sys/devices/virtual/dmi/id/board_asset_tag').read_text().strip()=='i-05427334d0e0bf830'
guard=['sudo','-n','/usr/bin/python3','/opt/waferqeq-vm-guard/v1/guard.py']
s=json.loads(subprocess.check_output(guard+['status'],timeout=30))
assert s['state']['jobs'][job]['phase']=='awaiting_results'
s=json.loads(subprocess.check_output(guard+['received',job,'--receipt',receipt],timeout=30))
assert s['state']['jobs'][job]['phase']=='received'
assert s['state']['jobs'][job]['receipt_sha256']==receipt
print(json.dumps(s),flush=True)
'''
    save(capture / 'intent.json', dict(job=result['job'], receipt=receipt, action='received_only', ssh_processes=1))
    with (capture / 'stdout.txt').open('xb') as out, (capture / 'stderr.txt').open('xb') as err:
        child = subprocess.Popen(SSH, stdin=subprocess.PIPE, stdout=out, stderr=err)
        try:
            child.communicate(code.encode(), timeout=90)
            record = dict(returncode=child.returncode, known_terminated=True)
        except subprocess.TimeoutExpired:
            child.kill(); child.wait(timeout=5)
            record = dict(returncode=child.returncode, error='Timeout; acknowledgement state unknown; no retry')
    save(capture / 'result.json', record)
    print(json.dumps(record))
    if record['returncode'] == 0:
        state = json.loads((capture / 'stdout.txt').read_text())
        print(json.dumps(dict(job=result['job'], phase=state['state']['phase'],
                              reason=state['state']['reason'], shutdown_setting_verified=state['shutdown_setting_verified'])))
    return 0 if record['returncode'] == 0 else 2


if __name__ == '__main__':
    raise SystemExit(main())
