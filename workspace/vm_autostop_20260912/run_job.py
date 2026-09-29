#!/usr/bin/python3
"""Run a foreground experiment as the caller while retaining a durable busy record."""
import argparse
from pathlib import Path
import subprocess
import sys

GUARD = ['/usr/bin/sudo', '-n', '/usr/bin/python3', '/opt/waferqeq-vm-guard/v1/guard.py']


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--job', required=True)
    p.add_argument('command', nargs=argparse.REMAINDER)
    a = p.parse_args()
    command = a.command[1:] if a.command[:1] == ['--'] else a.command
    if not command: p.error('A foreground command after -- is required')
    subprocess.run(GUARD + ['begin', a.job], check=True)
    try:
        # No shell expansion; the experimental command keeps the caller's UID.
        child = subprocess.Popen(command, start_new_session=True)
        rc = child.wait()
        # A foreground parent must not hand off work still in its process group.
        for path in Path('/proc').glob('[0-9]*/stat'):
            try: raw = path.read_text()
            except FileNotFoundError: continue
            fields = raw[raw.rfind(')') + 2:].split()
            if fields[0] != 'Z' and int(fields[2]) == child.pid:
                raise RuntimeError('Live child process group remains; keep guard ACTIVE')
    except BaseException:
        print('Guard job remains ACTIVE. Inspect the child before manually finishing it.', file=sys.stderr)
        raise
    subprocess.run(GUARD + ['finish', a.job, '--exit-code', str(rc)], check=True)
    print('Autostop remains blocked until retrieved results are acknowledged.', file=sys.stderr)
    return rc if rc >= 0 else 128 - rc


if __name__ == '__main__': sys.exit(main())
