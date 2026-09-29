"""Reuse authenticated current-window compiler custody with this module's pin."""
import hashlib
from pathlib import Path

_PARENT=Path(__file__).resolve().parents[2]/'continuation_research_20260928/sdk_resident_compile_tools_v1/control.py'
_PIN='d2955a89f81a2784cfac47ae05da4b37ece5be5d64564b311fda44f4fb0e22fb'
_raw=_PARENT.read_bytes()
if _PARENT.is_symlink() or hashlib.sha256(_raw).hexdigest()!=_PIN:
    raise ValueError('Preserved current-window custody changed')
exec(compile(_raw.decode(),str(_PARENT)+'::cho105-policy','exec'),globals())
