"""Fresh namespace for the pinned read-only VM observation, root-owned."""
from datetime import datetime, timezone
import hashlib
from pathlib import Path
import types

H=Path(__file__).resolve().parent
R=H.parent


def main():
    assert datetime.now(timezone.utc)<datetime.fromisoformat('2026-09-30T05:00:00+00:00')
    p=R/'fsai_native_compile_20260929_v1/observe_once.py'
    raw=p.read_bytes()
    assert hashlib.sha256(raw).hexdigest()=='7fdbd0a7fc65560e429fc4452c36684fdd14972e97d8ccc586b3bd9dc83d9980'
    s=raw.decode().rsplit("\nif __name__=='__main__':",1)[0]
    m=types.ModuleType('physical0_pinned_observation')
    m.__file__=str(Path(__file__).resolve())
    exec(compile(s,m.__file__+'::derived','exec'),m.__dict__)
    m.main()


if __name__=='__main__':main()
