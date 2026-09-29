"""One locally owned Python process, hard cap, no automatic retry. No shell.

Used only for reviewed scripts which do not create descendants. This is not a
general process-tree supervisor and does not claim to terminate arbitrary children.
"""
import argparse
from datetime import datetime,timezone
import json
from pathlib import Path
import subprocess
import sys
import time
from common import save,sha,need

def run(args):
    need(0<args.seconds<=1200,'Bounded outer allowance')
    out=args.capture.resolve();out.mkdir()
    script=args.script.resolve()
    need(script.parent==Path(__file__).resolve().parent,'Only scoped reviewed local scripts')
    cmd=[sys.executable,'-B',str(script),*args.arguments]
    save(out/'intent.json',dict(command=cmd,cwd=str(Path.cwd().resolve()),script_sha256=sha(script),limit_seconds=args.seconds,
        started_utc=datetime.now(timezone.utc).isoformat(),known_terminated=False,no_retry=True,
        scope='single non-spawning child, no shell'))
    began=time.monotonic();child=None;timed_out=False;failure=None
    with (out/'stdout.txt').open('xb') as stdout,(out/'stderr.txt').open('xb') as stderr:
        try:
            child=subprocess.Popen(cmd,stdout=stdout,stderr=stderr,stdin=subprocess.DEVNULL,
                creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
            save(out/'process.json',dict(pid=child.pid,started_utc=datetime.now(timezone.utc).isoformat()))
            try:child.wait(timeout=args.seconds)
            except subprocess.TimeoutExpired:
                timed_out=True;child.kill();child.wait(timeout=15)
        except BaseException as exc:
            failure=repr(exc)
            if child is not None and child.poll() is None:
                child.kill();child.wait(timeout=15)
    result=dict(pid=None if child is None else child.pid,returncode=None if child is None else child.poll(),
        timed_out=timed_out,failure=failure,known_terminated=(child is None or child.poll() is not None),
        wall_seconds=time.monotonic()-began,finished_utc=datetime.now(timezone.utc).isoformat(),
        stdout_sha256=sha(out/'stdout.txt'),stderr_sha256=sha(out/'stderr.txt'))
    save(out/'result.json',result);print(json.dumps(result),flush=True)
    return 0 if result['known_terminated'] and not timed_out and failure is None and result['returncode']==0 else 2

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--capture',type=Path,required=True);p.add_argument('--seconds',type=float,required=True);p.add_argument('script',type=Path);p.add_argument('arguments',nargs=argparse.REMAINDER)
    raise SystemExit(run(p.parse_args()))
