"""Retain original preparation gates; authenticate the corrected full compile."""
import hashlib
from pathlib import Path

_parent=Path(__file__).resolve().with_name('prepare_runtime.py')
_raw=_parent.read_bytes()
if hashlib.sha256(_raw).hexdigest()!='e3d2d52a4447656e145b7229618bc782cdf7ea9e3031984aeb6702685a3c5de3':
    raise ValueError('Pinned runtime preparation source')
_text=_raw.decode().replace('import runtime_builder as b','import runtime_builder_v2 as b')
_text=_text.replace("'full-compile-v1'", "'full-compile-v2'")
_text=_text.replace("'runtime-control-tests-v1/result.json'", "'runtime-control-tests-v3/result.json'")
exec(compile(_text,str(_parent),'exec'),globals())
