import datetime as dt
import importlib.util
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('bounded_guard',ROOT.parent/'conp_setup_force_repair_20261002_v1/guard.py')
G=importlib.util.module_from_spec(spec);spec.loader.exec_module(G)
G.ROOT=ROOT;G.END=dt.datetime.fromisoformat('2026-10-02T08:00:00+00:00')
assert (ROOT/'COHORT_COMPLETE.json').exists()
G.run('independent-analysis',[sys.executable,'-B',ROOT/'analyze.py'],600,cwd=ROOT)
