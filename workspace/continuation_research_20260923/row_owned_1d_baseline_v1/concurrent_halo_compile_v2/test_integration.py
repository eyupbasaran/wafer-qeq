"""Inherited actual prepare and lifecycle.launch stub at the corrected directory depth."""
from pathlib import Path
p=Path(__file__).resolve().parent.parent/'concurrent_halo_compile_v1/test_integration.py'
exec(compile(p.read_bytes(),str(p),'exec'),globals())
