"""ABI6 source-context-only QFP parser; unchanged qualified ABI5 grammar/lifecycle."""
import hashlib
from pathlib import Path
_here=Path(__file__).resolve().parent
_parent=_here.parents[1]/'strict_full_progress_source_v1/progress_log.py'
_pin='e1ad0d70a8e11b2572f38a242f65084121a839f1ccfff6ef6bb7497833477d26'
_candidate='539cd442847af7a81a439e4cc7dd1bb19d7597b45deee3c2a81310fe1a7df351'
_raw=_parent.read_bytes()
if hashlib.sha256(_raw).hexdigest()!=_pin:raise ValueError('Pinned parent QFP parser')
if hashlib.sha256((_here.parent/'candidate-v1/manifest.json').read_bytes()).hexdigest()!=_candidate:
    raise ValueError('Exact complete ABI6 candidate source context')
_text=_raw.decode()
for _old,_new in [
    ("CANDIDATE_SHA256 = '2ede9d492115489fcdb305f2d231a308eccaf02d67f3a30dae22aa93824a7681'", "CANDIDATE_SHA256 = '"+_candidate+"'"),
    ("value == 5, 'Duplicate or invalid cold ABI5 start'", "value == 6, 'Duplicate or invalid cold ABI6 start'"),
    ("schema='strict-full-QFP-log-evidence-v1'", "schema='constraint-residual-update-ABI6-QFP-log-evidence-v1'"),
]:
    if _text.count(_old)!=1:raise ValueError('Exact parser derivative anchor')
    _text=_text.replace(_old,_new)
exec(compile(_text,str(_parent),'exec'),globals())
