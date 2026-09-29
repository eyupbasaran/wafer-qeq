"""Derive the one-input ordinary operator helper; local files only, no SDK.

All replacements are exact, counted and reversible. The parent driver retains
its one-session/one-start shutdown and full readback behavior. No CSL changes.
"""
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
WORKSPACE = HERE.parents[2]
PARENT = WORKSPACE / 'continuation_research_20260912/full3000_operator_v1/permutation_known_answer_v1'
PINS = {
    'driver.py': '926d3a58531b87a79df3c046995bb9235c1a8c8a48ca67ccddb28512d747c618',
    'protocol_validation.py': '024b1b46d4c2fdb0e891bfd774aafdc6492a12e46275b9fd926bded767498c8a',
}
PROTOCOL_EDITS = (
    (b'Protocol specialization for the fixed seed0 single-ordinary candidate.',
     b'Protocol specialization for one arbitrary checkpoint-q ordinary call.'),
    (b"SEQUENCE = ((0, 'chi'),)", b"SEQUENCE = ((0, 'checkpoint_q'),)"),
    (b"vectors.shape == (N, 2)", b"vectors.shape == (N,)"),
    (b"v = vectors[:, ('chi', 'probe').index(label)]", b"v = vectors"),
)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def replace_exact(raw, edits):
    for before, after in edits:
        if raw.count(before) != 1:
            raise ValueError('Exactly one replacement anchor required: ' + repr(before))
        raw = raw.replace(before, after)
    return raw


def driver_edits(protocol_sha):
    return (
        (b'Single ordinary(chi) known-answer test with compiler-initialized storage.',
         b'Single ordinary checkpoint-q protocol test with compiler-initialized storage.'),
        (b"PROTOCOL_SHA = '" + PINS['protocol_validation.py'].encode() + b"'",
         b"PROTOCOL_SHA = '" + protocol_sha.encode() + b"'"),
        (b"STATUS = 'PASS_PERMUTED_ORDINARY_CHI_PROTOCOL_ONLY'",
         b"STATUS = 'PASS_CHECKPOINT_Q_ORDINARY_PROTOCOL_ONLY'"),
        (b"SEQUENCE = ((0, 'chi'),)", b"SEQUENCE = ((0, 'checkpoint_q'),)"),
        (b"row = arrays['global_rhs_bits'][:, ('chi', 'probe').index(label)].reshape(H, W, 3).copy()",
         b"row = arrays['global_rhs_bits'].reshape(H, W, 3).copy()"),
    )


def derive(parent=PARENT):
    original = {name: (parent / name).read_bytes() for name in PINS}
    for name, raw in original.items():
        if digest(raw) != PINS[name]:
            raise ValueError('Pinned original helper: ' + name)
    protocol = replace_exact(original['protocol_validation.py'], PROTOCOL_EDITS)
    changes = driver_edits(digest(protocol))
    operator = replace_exact(original['driver.py'], changes)
    for name, raw in [('protocol_validation.py', protocol), ('operator_driver.py', operator)]:
        compile(raw, name, 'exec')
    manifest = {
        'schema': 'qeq-checkpoint-screen-driver-derivation-v1',
        'parent_sha256': PINS,
        'derived_sha256': {'protocol_validation.py': digest(protocol), 'operator_driver.py': digest(operator)},
        'edits': {
            'protocol_validation.py': [[a.decode(), b.decode()] for a, b in PROTOCOL_EDITS],
            'operator_driver.py': [[a.decode(), b.decode()] for a, b in changes],
        },
        'csl_changes': False, 'sdk_invoked': False,
        'ordinary_calls_per_session': 1, 'kahan_calls': 0,
        'scope': 'Input selection and protocol-only naming; all transfer, completion, and stop behavior preserved.',
    }
    return {'protocol_validation.py': protocol, 'operator_driver.py': operator}, manifest


def main():
    files, manifest = derive()
    names = tuple(files) + ('derivation.json',)
    if any((HERE / name).exists() for name in names):
        raise ValueError('No-clobber derivation: one or more outputs already exist')
    for name, raw in files.items():
        with (HERE / name).open('xb') as stream:
            stream.write(raw)
    with (HERE / 'derivation.json').open('x', encoding='utf8') as stream:
        json.dump(manifest, stream, indent=2, allow_nan=False)
    print(json.dumps({'status': 'PASS_LOCAL_DERIVATION_ONLY', **manifest['derived_sha256']}))


if __name__ == '__main__':
    main()
