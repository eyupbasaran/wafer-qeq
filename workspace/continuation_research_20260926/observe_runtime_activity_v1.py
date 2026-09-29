"""Read-only owned-runtime CPU and bounded log snapshot; never signals jobs."""
import argparse, importlib.util, json, sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('activity_adapter',HERE/'runtime_control_tools_v2/adapter.py')
a=importlib.util.module_from_spec(spec);sys.modules[spec.name]=a;spec.loader.exec_module(a)
REMOTE=r'''
import json,os,time
from pathlib import Path
root=Path(namespace)
assert os.getuid()==1000 and root.parent==Path('/home/ubuntu')
assert root.is_dir() and not root.is_symlink() and root.stat().st_uid==1000
assert Path('/proc/sys/kernel/random/boot_id').read_text().strip()==boot
owner_path=root/'logs/runtime.owner.json'
assert owner_path.is_file() and not owner_path.is_symlink()
owner=json.loads(owner_path.read_bytes())
def stat(pid):
    try:
        raw=Path('/proc')/str(pid)/'stat'; value=raw.read_text()
        f=value[value.rfind(')')+2:].split()
        return dict(pid=int(pid),comm=value[value.find('(')+1:value.rfind(')')],
            state=f[0],ppid=int(f[1]),pgid=int(f[2]),sid=int(f[3]),
            user_ticks=int(f[11]),system_ticks=int(f[12]),start_ticks=int(f[19]),rss_pages=int(f[21]))
    except (FileNotFoundError,ProcessLookupError):return None
def live():
    s=stat(owner['pid'])
    return s is not None and s['start_ticks']==owner['start_ticks'] and s['pgid']==owner['pgid'] and s['sid']==owner['pgid']
before=live(); processes=[]
if before:
    for path in Path('/proc').iterdir():
        if not path.name.isdigit():continue
        s=stat(path.name)
        if s and s['pgid']==owner['pgid'] and s['sid']==owner['pgid']:
            try:s['wait_channel']=(path/'wchan').read_text().strip()
            except (FileNotFoundError,ProcessLookupError,PermissionError):s['wait_channel']=None
            processes.append(s)
logs={}
for name in ('logs/runtime.stdout','logs/runtime.stderr'):
    path=root/name
    if not path.exists():continue
    assert path.is_file() and not path.is_symlink()
    with path.open('rb') as f:
        size=os.fstat(f.fileno()).st_size; f.seek(max(0,size-32768)); tail=f.read(32768)
    logs[name]=dict(observed_bytes=size,tail=tail.decode('utf8',errors='replace'))
print(json.dumps(dict(job=job,boot_id=boot,epoch=time.time(),clock_ticks_per_second=os.sysconf('SC_CLK_TCK'),
    owner=owner,owner_live_before=before,owner_live_after=live(),owned_processes=processes,
    logs=logs,remote_writes=0,signals_sent=0,scientific_progress_or_deadlock_proven=False)))
'''
def main():
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);args=p.parse_args()
    value=a.prepared(args.output);m=value['manifest']
    code='namespace='+repr(m['namespace'])+'\nboot='+repr(m['boot_id'])+'\njob='+repr(m['job'])+'\n'+REMOTE
    name=a.c.next_capture(args.output,'activity-v')
    capture,raw=a.c.run_once(args.output,name,value['command'],code,60)
    result=json.loads(raw);a.c.save(capture/'result.json',result)
    print(json.dumps(result,indent=2))
if __name__=='__main__':main()
