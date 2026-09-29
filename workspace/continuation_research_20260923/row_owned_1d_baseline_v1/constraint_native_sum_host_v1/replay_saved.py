"""Independent saved replay with integer-exact source-associated SUM; no solve."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import types
import numpy as np

HERE = Path(__file__).resolve().parent
PARENT = HERE.parent/'constraint_residual_update_host_v1/replay_saved.py'
PARENT_SHA = 'ba83108d7b92fec0e5ed1959a463d9ea04e6f65726b8f598b2415c23b8fb0406'
ORACLE = HERE.parent/'scalar_sum_40x25_v1/candidate-v1/native_reduce_model.py'
ORACLE_SHA = '79fbc41a05d262822b69cc5fb6309cd86fd8954b265474c2b2504f6993b38bde'
BENCH_MANIFEST_SHA = 'e5287285eb0735769d05f2a17017f7c24896f8adcc32a56ab5e93366958610ca'
PLAN_SHA = 'b938295e5f1bb1aa4112d3de6520c6aa10dd0ea914e12fa01d03b00c390cafbb'
RESULT_SHA = '7fac942905bbe62eeb62e3b829374624b6c57a8a86c4da20f825f9c1813391ef'
CASE = 'frame997-constraint-residual-update-native-sum'


def need(ok, label):
    if not bool(ok): raise ValueError(label)


def pin(path):
    path = Path(path)
    need(path.is_file() and not path.is_symlink(), 'Regular source evidence')
    data = path.read_bytes()
    return dict(bytes=len(data), sha256=hashlib.sha256(data).hexdigest())


def oracle():
    need(pin(ORACLE)['sha256'] == ORACLE_SHA, 'Pinned integer addition oracle')
    spec = importlib.util.spec_from_file_location('saved_replay_integer_oracle', ORACLE)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    # The preserved arithmetic oracle's layout pin belongs to its pilot ancestor.
    # Authenticate this benchmark's actual layout through its unchanged manifest.
    manifest_path = ORACLE.parent/'manifest.json'
    need(pin(manifest_path)['sha256'] == BENCH_MANIFEST_SHA, 'Actual benchmark source manifest')
    manifest = json.loads(manifest_path.read_bytes())
    need(manifest['parameters'] == dict(pcols=40, prows=25), 'Same source geometry')
    for name, expected in manifest['sources'].items():
        need(pin(ORACLE.parent/'source'/name) == expected, 'Actual source '+name)
    for name, expected in manifest['library_pins'].items():
        need(module.SOURCE_PINS[name] == expected, 'Oracle uses the same SDK reduction source')
    return module


def integer_sum(values, model):
    """All 2000 PE-local and 999 global additions via exact binary32 integers."""
    values = np.asarray(values)
    need(values.dtype == np.dtype('f4') and values.shape == (3000,), 'FP32 full vector')
    words = values.view('u4').reshape(1000, 3).tolist()
    local = [model.add_words(model.add_words(a, b), c) for a, b, c in words]
    word = model.native_reduce_words(local)
    return np.asarray([word], dtype='u4').view('f4')[0]


def derive(raw):
    need(hashlib.sha256(raw).hexdigest() == PARENT_SHA, 'Pinned independent parent replay')
    text = raw.decode('utf-8')
    changes = {
        "PLAN_SHA = '61bd4d54fa59798a0cf6510de56635e05d86192716053eaf9ce6e85fd9250c3b'":
            'PLAN_SHA = '+repr(PLAN_SHA),
        "RESULT_SHA = '7056917c17f7bdd37eabd0aa3230e4e978db932fcfc3986680b2c145e14c6fe6'":
            'RESULT_SHA = '+repr(RESULT_SHA),
        "CASE = HERE / 'cases/frame997-constraint-residual-update'":
            "CASE = HERE / 'cases/"+CASE+"'",
        'value = np.sum(np.ascontiguousarray(v), dtype=np.float32)':
            'value = source_sum(np.ascontiguousarray(v))',
        'rho = np.sum(mul(r, z), dtype=np.float32)':
            'rho = source_sum(mul(r, z))',
        'rr = np.sum(mul(centered, centered), dtype=np.float32)':
            'rr = source_sum(mul(centered, centered))',
        'Independent NumPy FP32 implementation of saved trace and every CSR product; same CPU reduction semantics, no native division/sqrt prediction.':
            'Independent FP32 saved recurrence and every CSR product; all local/global SUM additions replayed with integer binary32 source association. No native division/sqrt/task/timing prediction.',
    }
    for old, new in changes.items():
        need(text.count(old) == 1, 'Exactly one narrow replay change: '+old[:50])
        text = text.replace(old, new)
    need('np.sum(' not in text and text.count('source_sum(') == 3, 'All three SUM sites replaced')
    return text


def replay():
    model = oracle()
    files = [PARENT, ORACLE, Path(__file__)]
    files += [ORACLE.parent/'manifest.json']
    files += [ORACLE.parent/'source'/name for name in json.loads((ORACLE.parent/'manifest.json').read_bytes())['sources']]
    before = {str(path): pin(path) for path in files}
    text = derive(PARENT.read_bytes())
    module = types.ModuleType('source_associated_saved_replay')
    module.__file__ = str(Path(__file__).resolve())
    module.source_sum = lambda v: integer_sum(v, model)
    exec(compile(text, str(PARENT), 'exec'), module.__dict__)
    answer = module.replay()
    need({str(path): pin(path) for path in files} == before, 'All replay sources unchanged')
    answer.update(
        reduction_arithmetic='integer-exact binary32 RNE; left-fold3, rightmost-first row, bottom-first column',
        exact_local_additions_replayed=answer['logical_SUM_lanes']*2000,
        exact_global_additions_replayed=answer['logical_SUM_lanes']*999,
        independent_replay_sources=before,
        derived_replay_sha256=hashlib.sha256(text.encode()).hexdigest(),
    )
    return answer


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--output', type=Path, required=True)
    args = p.parse_args()
    need(not args.output.exists(), 'Exclusive saved replay result')
    result = replay()
    with args.output.open('x') as stream:
        json.dump(result, stream, indent=2, allow_nan=False)
    print(json.dumps({k:v for k,v in result.items() if k not in ('input_files','independent_replay_sources')}, indent=2))
