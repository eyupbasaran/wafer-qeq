"""One read-only SSH inspection of compile-v1. No compiler, cleanup or retry."""
import json
from pathlib import Path
import subprocess
from compile_once import SSH, save

HERE=Path(__file__).resolve().parent
CODE=r'''
import base64,hashlib,json,pathlib,stat
P=pathlib.Path
assert P('/sys/devices/virtual/dmi/id/board_asset_tag').read_text().strip()=='i-05427334d0e0bf830'
root=P('/home/ubuntu/qeq-full3000-operator-20260912-compile-v1')
assert root.is_dir() and not root.is_symlink()
inventory=[]
for p in sorted(root.rglob('*')):
    assert not p.is_symlink()
    if p.is_file():inventory.append(dict(path=p.relative_to(root).as_posix(),bytes=p.stat().st_size))
contents={}
for name in ('operation.json','resources.json','sdk.json','logs/compile.status.json',
             'logs/compile.owner.json','logs/compile.stdout','logs/compile.stderr','memory.json','build/out.json'):
    p=root/name
    if not p.exists():contents[name]=dict(present=False);continue
    assert stat.S_ISREG(p.stat().st_mode)
    size=p.stat().st_size
    with p.open('rb') as f:
        head=f.read(min(128*1024,size))
        f.seek(max(0,size-128*1024));tail=f.read(128*1024)
    contents[name]=dict(present=True,bytes=size,complete=size<=128*1024,
                        head_base64=base64.b64encode(head).decode(),tail_base64=base64.b64encode(tail).decode())
owner=json.loads((root/'logs/compile.owner.json').read_text())
members=[]
for p in P('/proc').glob('[0-9]*/stat'):
    try:raw=p.read_text()
    except FileNotFoundError:continue
    fields=raw[raw.rfind(')')+2:].split()
    if int(fields[2])==owner['pgid'] and fields[0]!='Z':members.append(int(p.parent.name))
print(json.dumps(dict(inventory=inventory,total_bytes=sum(v['bytes'] for v in inventory),
                      contents=contents,compiler_group_live=members)),flush=True)
'''


def main():
    out=HERE/'compile-v1/diagnostic-v1';out.mkdir(exist_ok=False)
    save(out/'intent.json',dict(action='read_only_existing_compile_evidence',ssh_processes=1,remote_writes=0))
    p=subprocess.run(SSH,input=CODE.encode(),capture_output=True,timeout=90)
    for name,raw in [('stdout.json',p.stdout),('stderr.txt',p.stderr)]:
        with (out/name).open('xb') as f:f.write(raw)
    save(out/'result.json',dict(returncode=p.returncode))
    if p.returncode:
        print(p.stderr.decode(errors='replace'));return 2
    data=json.loads(p.stdout)
    import base64
    for name,spec in data['contents'].items():
        if spec.get('present'):
            raw=base64.b64decode(spec['head_base64'])
            file=out/name.replace('/','__');file.parent.mkdir(parents=True,exist_ok=True)
            with file.open('xb') as f:f.write(raw)
    print(json.dumps(dict(total_bytes=data['total_bytes'],files=len(data['inventory']),compiler_group_live=data['compiler_group_live'],
                          largest=sorted(data['inventory'],key=lambda e:e['bytes'],reverse=True)[:10]),indent=2))
    print((out/'operation.json').read_text())
    print((out/'logs__compile.status.json').read_text())
    print((out/'logs__compile.stderr').read_text(errors='replace')[-12000:])
    return 0


if __name__=='__main__':raise SystemExit(main())
