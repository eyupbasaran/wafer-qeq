"""Frozen accepted-time worker with only protocol/block labels changed."""
import hashlib
from pathlib import Path

source=Path('tight_control.py').read_text()
assert hashlib.sha256(source.encode()).hexdigest()=='8b2ad6387819c4181c14a3176ec09f3c2fa5abfb568ab1b84766f72a1011d857'
changes={"Path('tight_control_protocol_v1.json')":"Path('practical_comparison_protocol_v1.json')",
         "summary = {'configuration':cfg":"summary = {'block':int(sys.argv[2]),'configuration':cfg"}
for old,new in changes.items():
    assert source.count(old)==1,(old,source.count(old))
    source=source.replace(old,new)
exec(compile(source,'registered-practical-comparison','exec'))
