"""Exact reuse of the reviewed 28 September controller for CHO105 compilation."""
import hashlib
from pathlib import Path

_PARENT = Path(__file__).resolve().parents[2] / 'continuation_research_20260928/sdk_resident_compile_tools_v1/control.py'
_PARENT_SHA = 'd2955a89f81a2784cfac47ae05da4b37ece5be5d64564b311fda44f4fb0e22fb'
_parent_raw = _PARENT.read_bytes()
if _PARENT.is_symlink() or hashlib.sha256(_parent_raw).hexdigest() != _PARENT_SHA:
    raise ValueError('Reviewed current-window controller changed')
# The inherited controller intentionally sees this module's __file__, so its
# controller custody pin is this complete wrapper and its workspace stays exact.
exec(compile(_parent_raw.decode(), str(_PARENT) + '::cho105', 'exec'), globals())
