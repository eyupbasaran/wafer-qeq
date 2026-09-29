"""One local frozen ABI27 endpoint audit of the sole preserved native capture."""
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
LONGRUN = HERE.parent
WORKSPACE = LONGRUN.parents[1]
INTEGRATION = WORKSPACE / 'continuation_research_20260926/resident_integration_v1'
PINS = {
    'endpoint_audit': '4c4f9973723de37364b630cfbc4f2277c0ee2ee5d549ecae75bdc93d702c9e13',
    'raw_audit': '254f3eb2bb497b8d3ef2c907241f32e8e7af6471ee575e2f55d2b762d6234e76',
}


def load(name):
    path = INTEGRATION / (name + '.py')
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != PINS[name]:
        raise ValueError('Frozen auditor identity: ' + name)
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    exec(compile(raw, str(path), 'exec'), module.__dict__)
    return module


def main():
    if len(sys.argv) != 1:
        raise ValueError('This audit accepts no alternative capture or parameters')
    load('endpoint_audit')
    auditor = load('raw_audit')
    output = LONGRUN / 'qeq-denseabi27-20260928-longrun-v1/retrieval-v1/retrieved/output'
    result = auditor.audit(output, INTEGRATION / 'portable-v1/fixture', 'dense')
    print(json.dumps(result, indent=2, sort_keys=True, allow_nan=False))
    return 0 if result['numerical'].get('online_and_independent_endpoint_pass') is True else 2


if __name__ == '__main__':
    raise SystemExit(main())
