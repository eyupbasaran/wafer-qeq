"""Same bounded trace runtime, bound to the fresh mount-recognition compile."""
import hashlib
from pathlib import Path

_parent = Path(__file__).resolve().with_name('runtime_builder.py')
_raw = _parent.read_bytes()
if hashlib.sha256(_raw).hexdigest() != '1ffdeb6c50b31b062fb5e904a79a8441f7605d3b8686e8231b22f92f0b571920':
    raise ValueError('Pinned trace runtime builder')
exec(compile(_raw, str(_parent), 'exec'), globals())

PRIOR_NAMESPACE='/home/ubuntu/qeq-checkpoint-trace2-full-20260922-attempt2-compile-v1'
PRIOR_JOB='qeq-checkpoint-trace2-full-attempt2-compile-v1-20260922'
_old_launch_source=launch_source


def launch_source():
    return _old_launch_source().replace(b'full-compile-v1', b'full-compile-v2')
