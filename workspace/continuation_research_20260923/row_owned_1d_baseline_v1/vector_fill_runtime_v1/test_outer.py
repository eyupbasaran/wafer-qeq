"""Pinned synthetic outer tests with only exact new identity literals."""
from pathlib import Path
import hashlib
P=Path(__file__).resolve().parent.parent/'naive_hp_subphase_runtime_v2/test_outer.py'
raw=P.read_bytes()
assert hashlib.sha256(raw).hexdigest()=='837627ef5dc278fb8f1dda19bb6dc024c2d79234a9ad4d5c710aa415824c10d7'
s=raw.decode().replace('naive_hp_subphase_compile_v2','vector_fill_compile_v1')
s=s.replace('PASS_NATIVE_NAIVE_HP_PROFILE_DIAGNOSTIC','PASS_NATIVE_VECTOR_FILL_PROFILE_DIAGNOSTIC')
s=s.replace('FAIL_NATIVE_NAIVE_HP_ARITHMETIC_EQUIVALENCE','FAIL_NATIVE_VECTOR_FILL_ARITHMETIC_EQUIVALENCE')
exec(compile(s,str(P),'exec'),globals())
