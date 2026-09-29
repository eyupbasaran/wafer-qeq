"""Preserved pure 19-read fake-SDK suite, in the new candidate context."""
from pathlib import Path
import hashlib
P=Path(__file__).resolve().parent.parent/'naive_hp_subphase_runtime_v2/test_runtime.py'
raw=P.read_bytes()
assert hashlib.sha256(raw).hexdigest()=='b206434908defa07ac0ddbeea5ef93458b65073ebf942b6455bc49faba643b76'
exec(compile(raw,str(P),'exec'),globals())
