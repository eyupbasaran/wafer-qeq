"""Derive a fixed block3 ABI from the word-level operator harness.

Driver logic/read extents/checks remain unchanged. Pin substitutions bind the
new initialization; census changes from 1,165,210 to 1,349,690 total link words.
This does not provide compile admission, native custody, or a performance result.
"""
import argparse
import json
from pathlib import Path
import prepare as p

HERE = Path(__file__).resolve().parent
PARENT = HERE.parent/'operator_harness_v2'
PINS = {'contract.py': '844f586364db51b1c290843f63154990b9fb307d25b3e9bbe5852f45c58676a8',
    'driver.py': '8f9a81616c2516bbf1014f58f4f96a9e776247cf50c2d744a1a33443b59f7172'}
PINS.update({'audit_saved.py': 'd8e25bccd2a7543702da0b55139ddf5a806aa549013316cfa280bfbfb9568c21',
    'pipeline.py': 'e96d1e2ff3d5b5211cb6478be34859257b39f053a5df6635ee5d345a431360fd',
    'test_runtime.py': 'c91fe024ae2dacf1fb0433f96782217530204acbd372f61f07149ca22eb96884'})


def once(text, before, after):
    p.need(text.count(before) == 1, 'Exact transformation anchor ' + before)
    return text.replace(before, after)


def main(output):
    output = Path(output).resolve()
    p.need(output.parent == HERE and not output.exists(), 'Fresh direct harness')
    result = json.loads((HERE/'candidate-v1/result.json').read_bytes())
    p.need(result['source_manifest']['sha256'] == '16e21f94b11f3a8a59f6db6b7035681b4e955594b347182567ec36a18318c1ae', 'Exact block3 candidate')
    files = {}
    for name, pin in PINS.items():
        raw = (PARENT/name).read_bytes(); p.need(p.ident(raw)['sha256'] == pin, 'Pinned parent ' + name)
        text = raw.decode()
        if name == 'contract.py':
            text = once(text, p.MANIFEST, result['fixture_manifest']['sha256'])
            text = once(text, p.INIT, result['initializer']['sha256'])
        elif name == 'audit_saved.py':
            text = once(text, '1165210', '1349690')
        elif name == 'pipeline.py':
            text = once(text, "COST=HERE.parent/'independent_review_v1/cost_summary.py'", "COST=HERE.parents[1]/'independent_review_v1/cost_summary.py'")
        elif name == 'test_runtime.py':
            text = once(text, "FIXTURE=HERE.parent/'operator_harness_v1/fixture-v1'", "FIXTURE=HERE.parent/'candidate-v1/fixture'")
            text = once(text, '1165210', '1349690')
            text = once(text,
                "temp=tempfile.TemporaryDirectory(prefix='synthetic-runtime-',dir=HERE);self.addCleanup(temp.cleanup)\n        folder=Path(temp.name)",
                "folder=Path(tempfile.mkdtemp(prefix='synthetic-runtime-',dir=HERE))")
        files[name] = text.encode()
    p.need(files['driver.py'] == (PARENT/'driver.py').read_bytes(), 'Native driver byte identity')
    output.mkdir()
    for name, raw in files.items():
        p.save(output/name, raw)
    p.jsonsave(output/'FREEZE.json', dict(schema='block3-fixed-two-H-harness-v1',
        files={n:p.ident(v) for n,v in files.items()}, parent_files=PINS,
        driver_byte_unchanged=True, fixed_readback_plan_unchanged=True,
        scientific_checks_removed=False, native_admission_exists=False,
        fixture_manifest_sha256=result['fixture_manifest']['sha256'],
        initializer_archive_sha256=result['initializer']['sha256']))
    print(json.dumps(dict(status='PASS_LOCAL_BLOCK3_HARNESS_PREPARATION_ONLY', files=len(files))))


if __name__ == '__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('--output',type=Path,required=True)
    main(parser.parse_args().output)
