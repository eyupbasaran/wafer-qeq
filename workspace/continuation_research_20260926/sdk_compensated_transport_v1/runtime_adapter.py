"""Authenticated SDK runtime adapter for the separately frozen compensated arm.

Imports never prepare or dispatch. Root alone may call operational entrypoints.
Exact transformations preserve the original custody and 3600-second limit.
"""
from pathlib import Path
import hashlib

_HERE=Path(__file__).resolve().parent
_SDK_SOURCE=_HERE.parent/'sdk_bridge_runtime_tools_v1/adapter.py'
_SDK_PIN='08de761d78a78327122408c813701cc0cac86f4e510e7adaa7e94fb90498cf5a'

def _fresh_runtime_source():
    raw=_SDK_SOURCE.read_bytes()
    if _SDK_SOURCE.is_symlink() or hashlib.sha256(raw).hexdigest()!=_SDK_PIN:
        raise ValueError('Frozen SDK runtime adapter changed')
    text=raw.decode()
    changes=[
      ("'sdk_bridge_compile_tools_v2/adapter.py':'b241e5207e80e50e709ed4984d058c7a4916c2cb862bcef03d0dfa2d9d7c04d1'", "'sdk_compensated_transport_v1/compile_adapter.py':'7061dc08ccdbf0f5ff9344bb06b34e31431cd7b1991b05f285b203b7feb83486',\n    'sdk_compensated_transport_v1/control.py':'cac79462618d22d08a1339724ebc07a606734d99a0e5a55b97a41dc4e41acea3'"),
      ("path=WINDOW/'sdk_bridge_compile_tools_v2/adapter.py'", "path=WINDOW/'sdk_compensated_transport_v1/compile_adapter.py'"),
      ("name='sdk_bridge_compile_tools_v2'", "name='sdk_compensated_transport_v1'"),
      ("    return source\n", "    source=once(source,'DEADLINE=1790449200','DEADLINE=1790456400')\n    return source\n"),
    ]
    for before,after in changes:
        if text.count(before)!=1:raise ValueError('Nonunique compensated runtime adaptation')
        text=text.replace(before,after,1)
    expected={'qeq-sdkbridge3000':3,'sdk-bridge3000-runtime-v1':2,'PASS_SDK_BRIDGE3000_TWO_H_READBACK_ONLY':1}
    for old,count in expected.items():
        if text.count(old)!=count:raise ValueError('Runtime scope anchor count: '+old)
    text=text.replace('qeq-sdkbridge3000','qeq-sdkcomp3000')
    text=text.replace('sdk-bridge3000-runtime-v1','sdk-compensated3000-runtime-v1')
    text=text.replace('PASS_SDK_BRIDGE3000_TWO_H_READBACK_ONLY','PASS_SDK_COMPENSATED3000_TWO_H_READBACK_ONLY')
    return text.split("\nif __name__=='__main__':",1)[0]

exec(compile(_fresh_runtime_source(),str(_SDK_SOURCE)+'::compensated','exec'),globals())

if __name__=='__main__':
    try:main()
    except Exception as exc:print('FAIL_CLOSED: '+repr(exc),file=sys.stderr);sys.exit(2)
