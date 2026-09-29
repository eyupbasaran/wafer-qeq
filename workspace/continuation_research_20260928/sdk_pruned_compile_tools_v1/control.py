"""Reuse the bounded compile controller for the explicit 28 September window."""
import hashlib
from pathlib import Path

_SOURCE = Path(__file__).resolve().parents[2] / 'continuation_research_20260926/experiment_control_v2/control.py'
_PIN = '0e6f1dc2579953200d6d3786215b8f554e5670d703af260aa22c0fb347fcb6c0'
_raw = _SOURCE.read_bytes()
if _SOURCE.is_symlink() or hashlib.sha256(_raw).hexdigest() != _PIN:
    raise ValueError('Preserved compile controller changed')
_old = 'DEADLINE=1790449200 # 2026-09-26 19:00 UTC'
_new = 'DEADLINE=1790629200 # 2026-09-28 21:00 UTC, user-renewed window'
_code = _raw.decode()
if _code.count(_old) != 1:
    raise ValueError('Exact deadline anchor required')
_code = _code.replace(_old, _new).split("\nif __name__=='__main__':", 1)[0]
exec(compile(_code, str(_SOURCE) + '::renewed-0928', 'exec'), globals())
