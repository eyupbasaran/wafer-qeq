"""One local mechanical derivative of the frozen portable harness; no execution."""
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
WINDOW = HERE.parent
OLD = WINDOW / 'sdk_bridge_harness_v1'
SOURCE = 'b39b53aa8bfc5d5554ae3b8f6e8a60e800a7165513c34e8dbfb1cde993cb9c86'
PINS = {
    'contract.py': 'c077f96a9588258f532b182eb779b1bbaff107a0069cd72e490d53e1f028d6ec',
    'driver.py': '0d9b5d416a28b92a98ecae08ff7505f1d85adb9e07b8df4271bca3c0293ecc38',
    'audit.py': 'ff632dedeece3639a2342fb002cf8da5be563f77dd8be61875413bab50ebc698',
    'test_harness.py': '933f09ec1ff0680841c6896824257d82f65e625e8e58b6ac3845fee009c4cfb9',
}


def identity(raw):
    return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def replace(text, old, new, count=1):
    if text.count(old) != count:
        raise ValueError('Exact adaptation anchor: ' + old)
    return text.replace(old, new)


def prepare():
    target = HERE / 'harness'
    if target.exists():
        raise ValueError('Exclusive new harness')
    outputs = {}
    for name, sha in PINS.items():
        raw = (OLD / name).read_bytes()
        if identity(raw)['sha256'] != sha:
            raise ValueError('Pinned original ' + name)
        text = raw.decode()
        if name == 'contract.py':
            text = replace(text, '4bb015f55c1dbc7337538d6498594f7b77fea10764870241130b9fc4e065b1a8', SOURCE)
            text = replace(text, 'prevalidated-immutable-static-plan-sdk-ordinary-two-h-v1',
                           'prevalidated-immutable-static-plan-sdk-parallel-neumaier-two-h-v1')
            text = replace(text, 'sdk-ordinary-two-h-compile-admission-v1',
                           'sdk-parallel-neumaier-two-h-compile-admission-v1')
        if name == 'test_harness.py':
            text = replace(text, 'BASE = HERE.parent', 'BASE = HERE.parents[1]')
            text = replace(text, 'sdk-ordinary-two-h-compile-admission-v1',
                           'sdk-parallel-neumaier-two-h-compile-admission-v1')
            text = replace(text, 'sdk_bridge_source_v1/candidate-v2', 'sdk_compensated_bridge_v1/candidate-v1', 2)
        outputs[name] = text.encode()
    target.mkdir()
    for name, raw in outputs.items():
        with (target / name).open('xb') as f:
            f.write(raw)
    print(json.dumps({name: identity(raw) for name, raw in outputs.items()}, indent=2))


if __name__ == '__main__':
    prepare()
