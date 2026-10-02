import datetime as dt
import importlib.util
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parent
path=ROOT.parent/'conp_setup_force_repair_20261002_v1/guard.py'
spec=importlib.util.spec_from_file_location('bounded_guard',path);G=importlib.util.module_from_spec(spec);spec.loader.exec_module(G)
G.ROOT=ROOT;G.END=dt.datetime.fromisoformat('2026-10-02T05:30:00+00:00')
G.run('independent-direct-ewald',[sys.executable,'-B',ROOT/'direct_ewald_oracle.py'],900,cwd=ROOT)
