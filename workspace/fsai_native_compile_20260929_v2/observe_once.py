"""Exact read-only observer, fresh output namespace for E3c only."""
import hashlib,types
from pathlib import Path
HERE=Path(__file__).resolve().parent
SOURCE=HERE.parent/'fsai_native_compile_20260929_v1/observe_once.py'
if __name__=='__main__':
    raw=SOURCE.read_bytes()
    assert hashlib.sha256(raw).hexdigest()=='7fdbd0a7fc65560e429fc4452c36684fdd14972e97d8ccc586b3bd9dc83d9980'
    m=types.ModuleType('e3c_readonly_observer');m.__file__=str(Path(__file__).resolve())
    exec(compile(raw,str(SOURCE),'exec'),m.__dict__)
    m.main()
