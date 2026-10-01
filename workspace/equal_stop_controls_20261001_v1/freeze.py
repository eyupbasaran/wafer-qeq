"""Freeze code and inherited exact dependencies after synthetic qualification."""
from common import *
from datetime import datetime,timezone
need(read(HERE/'qualification.json')['status']=='PASS_SYNTHETIC_ONLY','Qualified')
old=read(ROOT/'standard_minres_control_20260930_v1/FREEZE.json')
files={}
for path,pin in old['files'].items():
    p=Path(path);need(sha(p)==pin,'Inherited dependency identity');files[p.relative_to(ROOT).as_posix()]=pin
for p in HERE.glob('*.py'):files[p.relative_to(ROOT).as_posix()]=sha(p)
for n in ('PROTOCOL.json','qualification.json'):files[(HERE/n).relative_to(ROOT).as_posix()]=sha(HERE/n)
for n in ('control.py','FREEZE.json'):
    p=ROOT/'standard_minres_control_20260930_v1'/n;files[p.relative_to(ROOT).as_posix()]=sha(p)
save(HERE/'FREEZE.json',dict(schema='equal-stop-source-freeze-v1',utc=datetime.now(timezone.utc).isoformat(),files=files,real_frame_solves=0))
print('FROZEN',sha(HERE/'FREEZE.json'),len(files))
