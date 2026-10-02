import datetime as dt
import importlib.util
from pathlib import Path
import sys
R=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('guard_v2',R.parent/'local_log_integrity_20261002_v1/guard_v2.py')
G=importlib.util.module_from_spec(s);s.loader.exec_module(G)
G.ROOT=R;G.END=dt.datetime.fromisoformat('2026-10-02T08:15:00+00:00')
assert (R/'COHORT_COMPLETE.json').exists()
G.run('factorial-analysis',[sys.executable,'-B',R/'analyze.py'],300,cwd=R)
