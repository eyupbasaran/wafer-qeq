"""Separate bounded read-only process-group observation, no runtime invocation."""
from pathlib import Path
import subprocess
from runtime_once import SSH, save

HERE=Path(__file__).resolve().parent
REMOTE=r'''
import json,os,pathlib
P=pathlib.Path
assert P('/sys/devices/virtual/dmi/id/board_asset_tag').read_text().strip()=='i-05427334d0e0bf830'
root=P('/home/ubuntu/qeq-full3000-operator-20260912-runtime-v1')
assert root.is_dir() and not root.is_symlink() and root.stat().st_uid==1000
owner=json.loads((root/'logs/runtime.owner.json').read_text())
rows=[]
for p in P('/proc').iterdir():
    if not p.name.isdecimal():continue
    try:
        text=(p/'stat').read_text();f=text[text.rfind(')')+2:].split()
        if int(f[2])!=owner['pgid']:continue
        rows.append(dict(pid=int(p.name),comm=(p/'comm').read_text().strip(),state=f[0],ppid=int(f[1]),pgid=int(f[2]),user_ticks=int(f[11]),system_ticks=int(f[12]),start_ticks=int(f[19]),rss_bytes=int(f[21])*os.sysconf('SC_PAGE_SIZE')))
    except FileNotFoundError:continue
tail={}
for name in ['logs/runtime.stdout','logs/runtime.stderr','sim.log']:
    p=root/name
    assert not p.is_symlink()
    if p.is_file():
        with p.open('rb') as f:f.seek(max(0,p.stat().st_size-8192));tail[name]=f.read(8192).decode(errors='replace')
print(json.dumps(dict(scope='Read-only runtime process and diagnostic-log snapshot',uptime=P('/proc/uptime').read_text().strip(),clock_ticks_per_second=os.sysconf('SC_CLK_TCK'),process_group=rows,diagnostic_tails=tail)),flush=True)
'''


def main():
    out=HERE/'runtime-v1/resource-observation-v1';out.mkdir(exist_ok=False)
    with (out/'remote.py').open('x',encoding='utf8') as f:f.write(REMOTE)
    with (out/'stdout.txt').open('xb') as stdout,(out/'stderr.txt').open('xb') as stderr:
        run=subprocess.run(SSH,input=REMOTE.encode(),stdout=stdout,stderr=stderr,timeout=40)
    save(out/'result.json',dict(returncode=run.returncode,ssh_processes=1,read_only=True,runtime_invocations=0))
    print((out/'stdout.txt').read_text())
    return run.returncode


if __name__=='__main__':raise SystemExit(main())
