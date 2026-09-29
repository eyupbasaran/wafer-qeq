"""Correct test-only prohibition: cs_python is also the compiler frontend helper.

No production change. The actual command must use the pinned cslc frontend;
SDK runtime construction remains absent and trace-inventory rejection remains.
"""
import hashlib
from pathlib import Path

BASE = Path(__file__).with_name('test_adapter_v2.py')
raw = BASE.read_bytes()
if hashlib.sha256(raw).hexdigest() != 'a55382d63672287d8102104c1e2b56552d868f504fe0b6b10278940b8d4d7439':
    raise ValueError('Preserved v2 test source changed')
source = raw.decode()
old = "'SdkRuntime' not in native and 'cs_python' not in native and \"'cslc'\" in native"
new = "'SdkRuntime' not in native and '1394a6ea/bin/cslc' in native and \"args=[SDK/'cs_python','-B',FRONTEND,\" in native"
if source.count(old) != 1:
    raise ValueError('Unique helper assertion correction')
source = source.replace(old, new, 1)
exec(compile(source, str(BASE)+'::v3-test-only', 'exec'), globals())
