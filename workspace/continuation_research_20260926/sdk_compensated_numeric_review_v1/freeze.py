"""Freeze existing reviewed local derivatives and successful local-only tests."""
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
H = HERE / 'harness'


def identity(path):
    raw = path.read_bytes()
    return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def main():
    expected = {
        H/'driver.py': '0d9b5d416a28b92a98ecae08ff7505f1d85adb9e07b8df4271bca3c0293ecc38',
        H/'contract.py': 'd17494b9377700e97b0abe19e887e5d13518fd7cc3d031a7614deb13f3005fd7',
        H/'audit.py': 'ff632dedeece3639a2342fb002cf8da5be563f77dd8be61875413bab50ebc698',
        H/'test_harness.py': '27fbc2e27a7e2f35554d06cce7ee844a546ff277d06f4434bb3274a2e139ada7',
        H/'tests-capture-v1/result.json': '35159640a92458a87edfcec82432b65e616e698a4333dc3ea893f4d28e6859cd',
        HERE/'elf/audit.py': 'e38cac74fe40a17059cd66ad31f5a375015962823245d1ccb131e051fc1dc0de',
        HERE/'elf/admission.py': '7ec2efd4cf9bdc484576bc79aa3b97b39206926e07f065b195bbbdcec3a1681d',
        HERE/'test_adapters.py': 'c3ab8bb9e8a521a67d7f382920e4469704ca1098b46c301eabc18186f2a19a86',
        HERE/'adapter-tests-v1/result.json': 'efc7bd7635cfb719be2d4caf831b8e69828e0db840fb867c1373ecfd9cc011a0',
    }
    for path, sha in expected.items():
        if identity(path)['sha256'] != sha:
            raise ValueError('Exact reviewed file: ' + str(path))
    for path in (H/'tests-capture-v1/result.json', HERE/'adapter-tests-v1/result.json'):
        result = json.loads(path.read_bytes())
        if not (result['passed'] and result['known_terminated'] and result['returncode'] == 0 and result['failure'] is None):
            raise ValueError('Successful bounded local tests')
    result = dict(schema='sdk-two-h-harness-freeze-v1',
        arithmetic_variant='sdk-parallel-neumaier-two-h-v1',
        portable={name:identity(H/name) for name in ('driver.py','contract.py')},
        local_only={name:identity(H/name) for name in ('audit.py','test_harness.py','tests-capture-v1/result.json')},
        source_manifest_sha256='b39b53aa8bfc5d5554ae3b8f6e8a60e800a7165513c34e8dbfb1cde993cb9c86',
        readback_count=63,widened_wire_words=665000,logical_readback_bytes=2256000,
        numerical_rule='unchanged-exact-gamma117-common-empirical-acceptance',
        ordinary_depth_theorem_inherited=False,numerical_epoch_identity_proven=False,
        local_tests_only=True,native_execution_proven=False)
    with (H/'FREEZE.json').open('x',encoding='utf8',newline='\n') as f:
        json.dump(result,f,indent=2,allow_nan=False);f.write('\n')
    print(json.dumps(dict(harness_freeze=identity(H/'FREEZE.json'),files={str(p.relative_to(HERE)):identity(p) for p in expected}),indent=2))


if __name__ == '__main__':
    main()
