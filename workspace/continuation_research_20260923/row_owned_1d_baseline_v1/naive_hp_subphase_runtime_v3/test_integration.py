"""Execute exact final generated main through a forbidden-process mock host."""
from pathlib import Path
import hashlib
P=Path(__file__).resolve().parent.parent/'naive_hp_subphase_runtime_v2/test_integration.py'
raw=P.read_bytes()
assert hashlib.sha256(raw).hexdigest()=='735c42334061dc8249a80f0c39e1b4ef9e5e1a49dbceb06fc4f44b205d725086'
exec(compile(raw,str(P),'exec'),globals())
