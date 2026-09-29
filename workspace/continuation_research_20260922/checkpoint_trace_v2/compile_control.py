"""Guard-only trace v2: pinned v1 bounded compiler controls, fresh namespaces."""
import hashlib
from pathlib import Path

_source = Path(__file__).resolve().parent.parent / 'checkpoint_trace_v1/compile_control.py'
_raw = _source.read_bytes()
if hashlib.sha256(_raw).hexdigest() != '306bb8f14c476ae23efe0ecf6aa45834c5e384f3180072a780a9ab954888ac9b':
    raise ValueError('Pinned trace v1 control identity')
_text = _raw.decode('utf-8').replace("'tests-v2/result.json'", "'tests-v1/result.json'")
_text = _text.replace('qeq-checkpoint-trace-', 'qeq-checkpoint-trace2-')
exec(compile(_text, str(_source), 'exec'), globals())
