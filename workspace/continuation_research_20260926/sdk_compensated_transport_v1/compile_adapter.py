"""Fresh compensated SDK compile adapter; no implicit retry or scope expansion.

All retained controller and compiler checks execute unchanged except the exact
documented source/policy/namespace and authenticated new-window dependency joins.
"""
from pathlib import Path
import hashlib

_HERE = Path(__file__).resolve().parent
_SOURCE = _HERE.parent / 'sdk_bridge_compile_tools_v2/adapter.py'
_PIN = 'b241e5207e80e50e709ed4984d058c7a4916c2cb862bcef03d0dfa2d9d7c04d1'

def adapted_source():
    raw = _SOURCE.read_bytes()
    if _SOURCE.is_symlink() or hashlib.sha256(raw).hexdigest() != _PIN:
        raise ValueError('Authenticated SDK compile adapter changed')
    text = raw.decode()
    changes = [
        ("POLICY='prevalidated-immutable-static-plan-sdk-ordinary-two-h-v1'", "POLICY='prevalidated-immutable-static-plan-sdk-parallel-neumaier-two-h-v1'"),
        ("c=load('sdk_bridge_base_control',BASE/'control.py')", "c=load('sdk_compensated_base_control',HERE/'control.py')"),
        ("controller=c.ident(c.regular(BASE/'control.py'))", "controller=c.ident(c.regular(HERE/'control.py'))"),
    ]
    for before, after in changes:
        if text.count(before) != 1:
            raise ValueError('Nonunique compensated compile adaptation')
        text = text.replace(before, after)
    if text.count('qeq-sdkbridge3000') != 3:
        raise ValueError('Exact three namespace/job anchors')
    text = text.replace('qeq-sdkbridge3000', 'qeq-sdkcomp3000')
    return text.split("\nif __name__=='__main__':", 1)[0]

exec(compile(adapted_source(), str(_SOURCE), 'exec'), globals())
_base_dependencies = dependencies
_base_validate_candidate = validate_candidate

def dependencies():
    path = HERE / 'control.py'
    if path.is_symlink() or hashlib.sha256(path.read_bytes()).hexdigest() != 'cac79462618d22d08a1339724ebc07a606734d99a0e5a55b97a41dc4e41acea3':
        raise ValueError('Authenticated extended-window controller changed')
    return _base_dependencies()

def validate_candidate(c, candidate):
    cm, raw, files = _base_validate_candidate(c, candidate)
    c.need(c.ident(raw)['sha256'] == 'b39b53aa8bfc5d5554ae3b8f6e8a60e800a7165513c34e8dbfb1cde993cb9c86', 'Frozen compensated source manifest')
    c.need(cm.get('schema') == 'sdk-parallel-neumaier-continuous-two-h-source-v1' and
           cm.get('arithmetic_variant') == 'sdk-parallel-neumaier-two-h-v1',
           'Explicit compensated candidate schema and arithmetic variant')
    return cm, raw, files

if __name__ == '__main__':
    try:
        main()
    except Exception as exc:
        print('FAIL_CLOSED: '+repr(exc), file=sys.stderr)
        sys.exit(2)
