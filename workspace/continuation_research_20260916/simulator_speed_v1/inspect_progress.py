"""One read-only observation of the already-running tuning job; no retry."""
import argparse
import importlib.util
import json
from pathlib import Path
import subprocess
import time

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('speed_host_inventory',HERE/'inspect_host.py')
host=importlib.util.module_from_spec(spec);spec.loader.exec_module(host)
REMOTE=r'''
import json,os,pathlib,time
P=pathlib.Path
assert os.getuid()==1000
assert P('/sys/devices/virtual/dmi/id/board_asset_tag').read_text().strip()=='i-05427334d0e0bf830'
root=P('/home/ubuntu/qeq-resident-pcg-clockfix50x30-threads2-20260916-runtime-v1')
assert root.is_dir() and not root.is_symlink() and root.stat().st_uid==1000
def tail(path,limit=8192):
    if not path.exists():return None
    assert path.is_file() and not path.is_symlink()
    with path.open('rb') as f:
        f.seek(max(0,path.stat().st_size-limit));return f.read(limit).decode('utf8',errors='replace')
def procs():
    rows=[]
    for p in P('/proc').glob('[0-9]*/comm'):
        try:
            name=p.read_text().strip();s=p.with_name('stat').read_text();v=s[s.rfind(')')+2:].split()
        except FileNotFoundError:continue
        if v[0]!='Z' and any(k in name.lower() for k in ('simfab','simulator','python','apptainer')):
            rows.append(dict(pid=int(p.parent.name),name=name,utime=int(v[11]),stime=int(v[12]),threads=int(v[17]),rss_pages=int(v[21])))
    return rows
a=procs();begin=time.monotonic();time.sleep(1);b=procs()
print(json.dumps(dict(status='PASS_READ_ONLY_RUNNING_JOB_OBSERVATION',
    sampled_seconds=time.monotonic()-begin,clock_ticks=os.sysconf('SC_CLK_TCK'),page_bytes=os.sysconf('SC_PAGE_SIZE'),
    before=a,after=b,runtime_log_tail=tail(root/'logs/runtime.stderr'),
    runtime_status=tail(root/'logs/runtime.status.json'),operation=tail(root/'operation.json'),
    sim_stats=tail(root/'sim_stats.json'),simconfig=tail(root/'simconfig.json'),remote_writes=0,scientific_invocations=0),indent=2))
'''

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-name',choices=['progress-observation-v1','progress-observation-v2','progress-observation-v3','progress-observation-v4','progress-observation-v5','thread1-progress-v1','thread1-progress-v2'],default='progress-observation-v1')
    parser.add_argument('--threads',type=int,choices=[1,2],default=2)
    args=parser.parse_args()
    out=HERE/args.output_name;out.mkdir(exist_ok=False)
    query=REMOTE.replace('threads2-20260916-runtime-v1','threads'+str(args.threads)+'-20260916-runtime-v1')
    compile(query,'read-only-progress','exec')
    with (out/'intent.json').open('x') as f:json.dump(dict(command=host.SSH,script=query,retries=0),f,indent=2)
    result=dict(status='FAIL_READ_ONLY_OBSERVATION',ssh_processes=1,retries=0)
    try:
        with (out/'stdout.json').open('xb') as stdout,(out/'stderr.txt').open('xb') as stderr:
            p=subprocess.run(host.SSH,input=query.encode(),stdout=stdout,stderr=stderr,timeout=30)
        result['returncode']=p.returncode
        assert p.returncode==0
        value=json.loads((out/'stdout.json').read_text())
        result.update(status=value['status'],observation=value)
    except BaseException as exc:result['error']=repr(exc)
    with (out/'result.json').open('x') as f:json.dump(result,f,indent=2)
    print(json.dumps(result,indent=2))
    return 0 if result['status'].startswith('PASS_') else 2

if __name__=='__main__':raise SystemExit(main())
