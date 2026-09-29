"""One offline subprocess with a hard 600-second cap and exclusive captures."""
import json
from pathlib import Path
import subprocess
import sys
import time

HERE=Path(__file__).resolve().parent


def main():
    capture=HERE/'construction-v1'
    capture.mkdir(exist_ok=False)
    argv=[sys.executable,'-B',str(HERE/'native_bundle.py'),'--output-dir',str(HERE/'evidence-v1')]
    record={'argv':argv,'timeout_seconds':600,'automatic_retry':False,'mode':'offline CPU only'}
    started=time.perf_counter()
    with (capture/'stdout.txt').open('xb') as stdout, (capture/'stderr.txt').open('xb') as stderr:
        try:
            result=subprocess.run(argv,stdout=stdout,stderr=stderr,timeout=600,check=False)
            record['exit_code']=result.returncode
        except subprocess.TimeoutExpired:
            record['exit_code']=124
            record['timeout']=True
    record['host_wall_seconds']=time.perf_counter()-started
    with (capture/'result.json').open('x',encoding='utf-8') as handle:json.dump(record,handle,indent=2)
    print(json.dumps(record))
    return record['exit_code']


if __name__=='__main__':raise SystemExit(main())
