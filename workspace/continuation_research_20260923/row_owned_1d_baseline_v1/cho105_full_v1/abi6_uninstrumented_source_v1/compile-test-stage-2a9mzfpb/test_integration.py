"""Reuse the pinned actual package/lifecycle test with this ABI6 compiler module."""
import hashlib
from pathlib import Path
import unittest
import derive
PARENT=Path(__file__).resolve().parents[2]/'centered_auxiliary_source_v1/compile_control_v1/test_integration.py'
SHA='9cc173f0135829e06c637a5cead5399f27038e02ccf85ea3bf190118a3065233'
raw=PARENT.read_bytes()
if hashlib.sha256(raw).hexdigest()!=SHA:raise ValueError('Pinned actual-launch stub harness')
if raw.count(b'tests-v1')!=3:raise ValueError('Exact staged qualification-capture rebinding')
raw=raw.replace(b'tests-v1',b'tests-v2')
scope={'__name__':'uninstrumented_actual_launch_harness','__file__':str(PARENT)}
exec(compile(raw,str(PARENT),'exec'),scope)
Integration=scope['Integration']
if __name__=='__main__':unittest.main()
