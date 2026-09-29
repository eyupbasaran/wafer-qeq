
import datetime,json,os,pathlib,stat
P=pathlib.Path
root=P('/home/ubuntu/qeq-full3000-operator-20260912-ordinary-runtime-v1')
assert os.getuid()==1000
assert P('/sys/devices/virtual/dmi/id/board_asset_tag').read_text().strip()=='i-05427334d0e0bf830'
assert root.is_dir() and not root.is_symlink() and root.stat().st_uid==1000
owner=json.loads((root/'logs/runtime.owner.json').read_text())
hz=os.sysconf('SC_CLK_TCK');uptime=float(P('/proc/uptime').read_text().split()[0])
processes=[]
for path in P('/proc').glob('[0-9]*/stat'):
    try:
        raw=path.read_text();a=raw[raw.rfind(')')+2:].split()
        if int(a[2])!=owner['pgid']:continue
        cpu=(int(a[11])+int(a[12]))/hz;elapsed=uptime-int(a[19])/hz
        processes.append(dict(pid=int(path.parent.name),name=raw[raw.find('(')+1:raw.rfind(')')],
             state=a[0],ppid=int(a[1]),pgid=int(a[2]),cpu_seconds=cpu,elapsed_seconds=elapsed,
             average_cpu_cores=cpu/elapsed if elapsed>0 else None,resident_bytes=int(a[21])*os.sysconf('SC_PAGE_SIZE')))
    except (FileNotFoundError,ProcessLookupError):pass
logs={}
for name in ('logs/runtime.stderr','logs/runtime.stdout','sim.log','logs/runtime.status.json'):
    path=root/name
    if not path.exists():logs[name]=dict(present=False);continue
    assert not path.is_symlink() and stat.S_ISREG(path.stat().st_mode)
    size=path.stat().st_size
    with path.open('rb') as f:
        f.seek(max(0,size-6000));tail=f.read(6000).decode('utf8',errors='replace')
    logs[name]=dict(present=True,bytes=size,tail=tail)
print(json.dumps(dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),owner=owner,
     processes=processes,logs=logs,remote_writes=0,scope='One partial read-only observation; CPU activity does not prove scientific progress.'),indent=2))
