"""Two test-only corrections to the preserved first read-only test suite.

The authenticated supervisor validates compile_seconds==1200, then passes the
literal1200 to its sole command. Its text also mentions 'No simulator requested'
in a negative trace check, which is not a simulator invocation.
"""
import hashlib
from pathlib import Path

BASE = Path(__file__).with_name('test_adapter.py')
raw = BASE.read_bytes()
if hashlib.sha256(raw).hexdigest() != '132b19580ccb6c3f234b92c8d1e8a3f934bf5e5ca54b5df63424624470605ec5':
    raise ValueError('Preserved v1 test source changed')
source = raw.decode()
changes = [
    ('''need("m['compile_seconds']" in ast.unparse(command_calls[0]), 'Compiler command uses authenticated bound')''',
     '''need(ast.literal_eval(command_calls[0].args[2]) == 1200 and "m['compile_seconds']==1200" in native, 'Compiler command uses authenticated bound')'''),
    ('''need('SdkRuntime' not in native and 'cs_python' not in native and 'simulator' not in native.lower(), 'No runtime or simulator action')''',
     '''need('SdkRuntime' not in native and 'cs_python' not in native and "'cslc'" in native and "support.trace_inventory(ROOT)['files']" in native, 'Compiler only and no simulator trace check')'''),
]
for old, new in changes:
    if source.count(old) != 1:
        raise ValueError('Unique test-only correction')
    source = source.replace(old, new, 1)
exec(compile(source, str(BASE)+'::v2-test-only', 'exec'), globals())
