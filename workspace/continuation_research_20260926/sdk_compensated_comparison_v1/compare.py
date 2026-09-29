"""Local-only accurate-SDK comparison; unchanged quality/custody/clock gates.

This consumes released native evidence. It neither dispatches remote work nor
turns an operator screen into an accepted full-solver result. A failed secondary
quality screen prevents this quality-qualified comparison from being written.
"""
import argparse
import hashlib
from pathlib import Path
import re
import types

HERE = Path(__file__).resolve().parent
WINDOW = HERE.parent
OLD = WINDOW / 'sdk_comparison_readout_v1/compare.py'
OLD_SHA = 'ab7446b375c0425787b1b10883fdf925f688b5d80e3bbf1a7a765ccff34f55de'
PRODUCER = 'sdk_compensated_native_audit_v1/audit_native.py'


def adapted_source(producer_sha):
    if not re.fullmatch('[0-9a-f]{64}', producer_sha or ''):
        raise ValueError('Explicit reviewed release producer SHA required')
    raw = OLD.read_bytes()
    if OLD.is_symlink() or hashlib.sha256(raw).hexdigest() != OLD_SHA:
        raise ValueError('Exact preserved comparison source')
    source = raw.decode()
    replacements = [
        ("'sdk_bridge_native_audit_v1/audit_native.py':'59f0cebdadb34c83098e1f07a32a043683ec2089304403f92788f621a0f6d838'",
         repr(PRODUCER) + ':' + repr(producer_sha)),
        ("fixed['sdk_bridge_native_audit_v1/audit_native.py']", 'fixed[' + repr(PRODUCER) + ']'),
        ('4bb015f55c1dbc7337538d6498594f7b77fea10764870241130b9fc4e065b1a8',
         'b39b53aa8bfc5d5554ae3b8f6e8a60e800a7165513c34e8dbfb1cde993cb9c86'),
        ('PASS_SDK_ORDINARY_TWO_H_NATIVE_SIMULATOR_RELEASE',
         'PASS_SDK_COMPENSATED_TWO_H_NATIVE_SIMULATOR_RELEASE'),
        ('prevalidated-immutable-static-plan-sdk-ordinary-two-h-v1',
         'prevalidated-immutable-static-plan-sdk-parallel-neumaier-two-h-v1'),
        ('PASS_RELEASED_THREE_IMPLEMENTATION_OPERATOR_READOUT',
         'PASS_RELEASED_ACCURATE_SDK_THREE_IMPLEMENTATION_OPERATOR_READOUT'),
        ("'Fixed two-use instrumented whole implementations; same matrix/input words, different partition and arithmetic.'",
         "'Fixed two-use instrumented whole implementations with passed secondary product screens; same matrix/input words, different partition and compensated association. No full solve.'"),
    ]
    for before, after in replacements:
        if source.count(before) != 1:
            raise ValueError('Exact comparison adaptation anchor: ' + before)
        source = source.replace(before, after, 1)
    return source


def load(producer_sha):
    module = types.ModuleType('authenticated_compensated_comparison')
    module.__file__ = str(Path(__file__).resolve())
    exec(compile(adapted_source(producer_sha), str(OLD) + '::compensated', 'exec'), module.__dict__)
    return module


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('sdk-release', 'sdk-release-sha256', 'sdk-runtime-root',
                 'sdk-quality', 'sdk-quality-sha256', 'output', 'release-producer-sha256'):
        parser.add_argument('--' + name, required=True)
    args = parser.parse_args()
    load(args.release_producer_sha256).run(args)
