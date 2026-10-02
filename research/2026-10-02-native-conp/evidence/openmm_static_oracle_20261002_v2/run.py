import datetime as dt
import importlib.util
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('bounded_guard',ROOT.parent/'conp_setup_force_repair_20261002_v1/guard.py');G=importlib.util.module_from_spec(spec);spec.loader.exec_module(G)
G.ROOT=ROOT;G.END=dt.datetime.fromisoformat('2026-10-02T05:30:00+00:00')
assert (G.END-G.now()).total_seconds()>1320
G.run('refined-oracle',[sys.executable,'-B',ROOT/'oracle.py'],900,cwd=ROOT)
