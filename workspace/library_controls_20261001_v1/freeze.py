"""Freeze all prospective sources and inherited data before real-frame work."""
import inspect
from scipy.sparse.linalg import cg,minres
from common import *
need(read(HERE/'qualification.json')['status']=='PASS_SYNTHETIC_ONLY','Qualification')
old=read(ROOT/'equal_stop_controls_20261001_v1/FREEZE.json');files=dict(old['files'])
for path,pin in files.items():need(sha(ROOT/path)==pin,'Inherited identity')
for p in [ROOT/'equal_stop_controls_20261001_v1/FREEZE.json',*HERE.glob('*.py'),HERE/'PROTOCOL.json',HERE/'qualification.json',Path(inspect.getsourcefile(cg)),Path(inspect.getsourcefile(minres))]:
    files[p.relative_to(ROOT).as_posix() if p.is_relative_to(ROOT) else p.as_posix()]=sha(p)
save(HERE/'FREEZE.json',dict(schema='library-strong-controls-source-freeze-v1',utc=datetime.now(timezone.utc).isoformat(),files=files,real_frame_solves=0))
print('FROZEN',sha(HERE/'FREEZE.json'),len(files))
