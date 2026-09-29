"""Three reversible ABI8 source edits; local review preview only."""
import argparse
import difflib
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
PARENT = HERE.parent/'paired_auxiliary_source_v1/candidate-v2'
PARENT_SHA = '193253696f3a156e8771f50aec55045a829c6284524ebef81cf774f291900946'
PLAN_SHA = '62a8169a9acaa289a39e9642b5510560af8432ff87bc5c56c6bc385a1eb400f8'
EDITS = (
    (b'var aux_g = @zeros([3]f32);\n',
     b'var aux_g = @zeros([3]f32);\nvar aux_centered_chi = @zeros([3]f32); // phase-0 cache, original chi stays immutable\n'),
    (b'return if (lane == 0) aux_neg(@bitcast(f32, aux_input_bits[j])) else @as(f32, -1.0);',
     b'return if (lane == 0) aux_neg(aux_centered_chi[j]) else @as(f32, -1.0);'),
    (b'        if (s == 0) { aux_reduce(1, aux_sum(&aux_g, 0), 0.0); }',
     b'        if (s == 0) {\n'
     b'            for (@range(u16, 3)) |j| { aux_centered_chi[j] = aux_g[j]; }\n'
     b'            aux_reduce(1, aux_sum(&aux_g, 0), 0.0);\n'
     b'        }'),
)


def identity(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}


def pinned(path, sha):
    if path.is_symlink() or not path.is_file():
        raise ValueError('Regular source required: '+str(path))
    raw = path.read_bytes()
    if identity(raw)['sha256'] != sha:
        raise ValueError('Pinned source identity: '+str(path))
    return raw


def transform(raw):
    out = raw
    for before, after in EDITS:
        if out.count(before) != 1 or after in out:
            raise ValueError('Unique prospective centering anchor')
        out = out.replace(before, after)
    if reverse(out) != raw:
        raise ValueError('Exact inverse source transform')
    return out


def reverse(raw):
    for before, after in reversed(EDITS):
        if raw.count(after) != 1:
            raise ValueError('Unique inverse centering anchor')
        raw = raw.replace(after, before)
    return raw


def collect():
    plan = pinned(HERE/'PLAN.md', PLAN_SHA)
    meta = json.loads(pinned(PARENT/'manifest.json', PARENT_SHA))
    sources = {p.relative_to(PARENT/'source').as_posix(): p.read_bytes()
               for p in (PARENT/'source').rglob('*') if p.is_file()}
    if len(sources) != 39 or {n: identity(b) for n,b in sources.items()} != meta['sources']:
        raise ValueError('Closed 39-file parent source inventory')
    for n, pin in meta['carried_parent_files'].items():
        if identity((PARENT/n).read_bytes()) != pin:
            raise ValueError('Unchanged matrix/input artifact '+n)
    if meta['abi_version'] != 8 or len(meta['abi']) != 22 or meta['entrypoints'] != ['start']:
        raise ValueError('Exact parent ABI8')
    if meta['compiled_memory_fit_proven'] is not False:
        raise ValueError('Source-only parent declaration')
    kernel = transform(sources['kernel.csl'])
    return meta, sources, kernel, identity(plan)


def prepare(output):
    meta, sources, kernel, plan = collect()
    test_raw = (HERE/'tests-v1/result.json').read_bytes()
    test = json.loads(test_raw)
    if test.get('passed') is not True or test.get('known_terminated') is not True or test.get('returncode') != 0:
        raise ValueError('Completed bounded source tests')
    report = {
        'schema':'cho105-centered-auxiliary-source-preview-v1',
        'status':'PASS_LOCAL_SOURCE_REVIEW_PREVIEW_ONLY', 'parent_manifest_sha256':PARENT_SHA,
        'prospective_plan':plan, 'source_files':{'kernel.csl':identity(kernel),'layout.csl':identity(sources['layout.csl'])},
        'parent_source_files':meta['sources'], 'carried_parent_files':meta['carried_parent_files'],
        'abi':meta['abi'], 'abi_version':8, 'entrypoints':['start'],
        'added_declared_bytes_per_PE':12, 'extra_local_copies_per_cold_start_per_PE':3,
        'extra_collectives':0, 'extra_FP32_subtractions':0, 'extra_FP32_divisions':0,
        'unchanged_other_source_files':38, 'original_problem_gates_unchanged':True,
        'source_transform_reversible':True, 'cache_assigned_once_in_phase0':True,
        'compiled_memory_fit_proven':False, 'native_trajectory_qualified':False,
        'native_performance_claimed':False, 'complete_candidate':False,
        'qualification_files':{n:identity((HERE/n).read_bytes()) for n in
                               ('PLAN.md','derive.py','startup_model.py','test_source.py','tests-v1/result.json')},
        'interpretation':'Known centering; existing first-projection reuse. Native division and trajectory remain unqualified.',
    }
    delta = ''.join(difflib.unified_diff(sources['kernel.csl'].decode().splitlines(True),kernel.decode().splitlines(True),
        fromfile='uncentered-candidate-v2/kernel.csl',tofile='centered-review-v1/kernel.csl'))
    output.mkdir()
    for name, raw in {'kernel.csl':kernel,'layout.csl':sources['layout.csl'],'changes.diff':delta.encode(),
                      'manifest.json':(json.dumps(report,indent=2,sort_keys=True)+'\n').encode()}.items():
        with (output/name).open('xb') as f: f.write(raw)
    # Parent inputs and the prospective plan must remain unchanged during generation.
    collect()
    print(json.dumps({'status':report['status'],'manifest':identity((output/'manifest.json').read_bytes())}))


if __name__ == '__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True)
    prepare(p.parse_args().output)
