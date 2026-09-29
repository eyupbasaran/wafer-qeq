"""Fresh capture namespace for root-only read-only prelaunch/closure checks."""
import hashlib,types
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[1]
if __name__=='__main__':
    p=R/'fsai_native_compile_20260929_v1/observe_once.py';raw=p.read_bytes()
    assert hashlib.sha256(raw).hexdigest()=='7fdbd0a7fc65560e429fc4452c36684fdd14972e97d8ccc586b3bd9dc83d9980'
    source=raw.decode().rsplit("\nif __name__=='__main__':",1)[0]
    source=source.replace('ROOT=HERE.parent','ROOT=HERE.parents[1]')
    m=types.ModuleType('ordinary_runtime_vm_observation');m.__file__=str(Path(__file__).resolve())
    exec(compile(source,str(p)+'::ordinary-runtime-observation','exec'),m.__dict__);m.main()
