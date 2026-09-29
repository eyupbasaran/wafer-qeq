"""Inherited complete gate tests, now against the acknowledged failure predecessor."""
import hashlib
from pathlib import Path
p=Path(__file__).resolve().parent.parent/'concurrent_halo_compile_v1/test_control.py'
raw=p.read_bytes()
exec(compile(raw,str(p),'exec'),globals())
