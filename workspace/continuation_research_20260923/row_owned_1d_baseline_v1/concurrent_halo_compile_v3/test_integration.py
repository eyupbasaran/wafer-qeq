"""Actual generated local prepare/lifecycle into a subprocess stand-in only."""
import hashlib
from pathlib import Path
p=Path(__file__).resolve().parent.parent/'concurrent_halo_compile_v1/test_integration.py'
raw=p.read_bytes()
if hashlib.sha256(raw).hexdigest()!='6d09f4eda731547f5abf39df7ad2f79a2c5fe293b68c03dd59efe792ac78b927':raise ValueError('Pinned generated-code integration test')
exec(compile(raw,str(p),'exec'),globals())
