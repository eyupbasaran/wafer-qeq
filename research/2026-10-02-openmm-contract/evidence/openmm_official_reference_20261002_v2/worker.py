"""Reference-only wrapper. Never calls the blocked CPU plugin loader."""
import importlib.util
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parent
assert sys.argv[2]=='Reference'
source=ROOT.parent/'openmm_official_platforms_20261002_v1/worker.py'
spec=importlib.util.spec_from_file_location('unchanged_fixture_worker',source)
W=importlib.util.module_from_spec(spec);spec.loader.exec_module(W)
W.ROOT=ROOT
if __name__=='__main__':W.main()
