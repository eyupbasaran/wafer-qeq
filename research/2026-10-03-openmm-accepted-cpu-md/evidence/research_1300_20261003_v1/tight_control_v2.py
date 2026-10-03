"""Additive half/quarter-tolerance arms; same measured implementation asv1."""
from pathlib import Path

source = Path('tight_control.py').read_text()
old = "Path('tight_control_protocol_v1.json')"
assert source.count(old)==1
source = source.replace(old,"Path('tight_control_protocol_v2.json')")
exec(compile(source,'registered-additive-control-screen-v2','exec'))
