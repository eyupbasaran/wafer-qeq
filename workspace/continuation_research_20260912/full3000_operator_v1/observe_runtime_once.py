"""Separate read-only progress observation; never launches or retries runtime."""
import json
from pathlib import Path
import subprocess
from runtime_once import SSH, save

HERE = Path(__file__).resolve().parent
REMOTE = r'''
import json,pathlib,os
P=pathlib.Path
assert P('/sys/devices/virtual/dmi/id/board_asset_tag').read_text().strip()=='i-05427334d0e0bf830'
root=P('/home/ubuntu/qeq-full3000-operator-20260912-runtime-v1')
assert root.is_dir() and not root.is_symlink() and root.stat().st_uid==1000
result={'scope':'Read-only progress snapshot; no scientific values or cycle readback','files':{}}
names=['logs/runtime.owner.json','logs/runtime.status.json','logs/runtime.stderr','operation.json','output/capture.json']
names += ['output/raw/call-'+str(i)+'.npz' for i in range(1,5)]
for name in names:
    p=root/name
    assert not p.is_symlink()
    result['files'][name]={'present':p.is_file(),'bytes':p.stat().st_size if p.is_file() else None}
p=root/'logs/runtime.stderr'
if p.is_file():
    with p.open('rb') as f:
        f.seek(max(0,p.stat().st_size-16384));raw=f.read(16384)
    events=[]
    for line in raw.decode(errors='replace').splitlines():
        try:v=json.loads(line)
        except (ValueError,TypeError):continue
        if isinstance(v,dict) and 'stage' in v:events.append({k:v.get(k) for k in ('stage','field','utc')})
    result['last_orchestration_events']=events[-12:]
p=root/'logs/runtime.owner.json'
if p.is_file():
    owner=json.loads(p.read_text());pid=owner['pid'];proc=P('/proc')/str(pid)
    result['runtime_owner']=owner
    if proc.exists():
        text=(proc/'stat').read_text();fields=text[text.rfind(')')+2:].split()
        result['owner_observation']={'pid':pid,'state':fields[0],'start_ticks_match':int(fields[19])==owner['start_ticks'],'comm':(proc/'comm').read_text().strip()}
    else:result['owner_observation']={'pid':pid,'present':False}
print(json.dumps(result),flush=True)
'''


def main():
    out=HERE/'runtime-v1/progress-observation-v1';out.mkdir(exist_ok=False)
    with (out/'remote.py').open('x',encoding='utf8') as f:f.write(REMOTE)
    with (out/'stdout.txt').open('xb') as stdout,(out/'stderr.txt').open('xb') as stderr:
        run=subprocess.run(SSH,input=REMOTE.encode(),stdout=stdout,stderr=stderr,timeout=40)
    save(out/'result.json',dict(returncode=run.returncode,ssh_processes=1,read_only=True,runtime_invocations=0))
    print((out/'stdout.txt').read_text())
    if run.returncode:print((out/'stderr.txt').read_text())
    return run.returncode


if __name__=='__main__':raise SystemExit(main())
