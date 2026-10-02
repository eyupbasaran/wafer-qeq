"""Hard wall-clock and memory envelope for the complete diagnostic driver."""
import datetime as dt
import importlib.util
from pathlib import Path

R = Path(__file__).resolve().parent
W = R.parent
spec = importlib.util.spec_from_file_location('outer_guard', W / 'local_log_integrity_20261002_v1/guard_v2.py')
G = importlib.util.module_from_spec(spec)
spec.loader.exec_module(G)
G.ROOT = R
G.END = dt.datetime.fromisoformat('2026-10-02T09:00:00+00:00')
G.run('diagnostic-driver', ['C:/Users/eyupa/AppData/Local/Programs/Python/Python311/python.exe', '-B', R / 'run.py'], 4800, cwd=R)
