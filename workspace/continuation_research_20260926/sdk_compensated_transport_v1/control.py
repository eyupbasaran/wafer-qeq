"""Authenticated compile controller with the separately authorized 21:00 UTC deadline.

The sole executable-source transformation is the deadline literal/comment.
Its own file identity is recorded by the inherited preparation/custody functions.
The SDK compile adapter supplies remote resources from the pinned original folder.
"""
from pathlib import Path
import hashlib

_SOURCE = Path(__file__).resolve().parent.parent / 'experiment_control_v2/control.py'
_PIN = '0e6f1dc2579953200d6d3786215b8f554e5670d703af260aa22c0fb347fcb6c0'
_raw = _SOURCE.read_bytes()
if _SOURCE.is_symlink() or hashlib.sha256(_raw).hexdigest() != _PIN:
    raise ValueError('Authenticated compile controller changed')
_before = 'DEADLINE=1790449200 # 2026-09-26 19:00 UTC'
_after = 'DEADLINE=1790456400 # 2026-09-26 21:00 UTC'
_text = _raw.decode()
if _text.count(_before) != 1:
    raise ValueError('Nonunique authorized deadline transformation')
_text = _text.replace(_before, _after)
_text = _text.split("\nif __name__=='__main__':", 1)[0]
exec(compile(_text, str(_SOURCE), 'exec'), globals())
