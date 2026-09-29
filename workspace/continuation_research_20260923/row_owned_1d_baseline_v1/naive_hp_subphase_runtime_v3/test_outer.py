"""Run reviewed pure outer tests with the final compile-v3 pointer."""
from pathlib import Path
import hashlib
P=Path(__file__).resolve().parent.parent/'naive_hp_subphase_runtime_v2/test_outer.py'
raw=P.read_bytes()
assert hashlib.sha256(raw).hexdigest()=='837627ef5dc278fb8f1dda19bb6dc024c2d79234a9ad4d5c710aa415824c10d7'
exec(compile(raw.decode().replace('naive_hp_subphase_compile_v2','naive_hp_subphase_compile_v3'),str(P),'exec'),globals())
