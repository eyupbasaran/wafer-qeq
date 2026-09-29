"""Exact source relation for a pilot-owned clock; no timing/math qualification."""
import copy
import hashlib
import json
from pathlib import Path, PurePosixPath

PARENT_MANIFEST_SHA = '5eccb2cdba845511c10c6f45e2a5b757ab4fb622a7dc4bf6777d94a659e83b0e'
PARENT_KERNEL_SHA = 'd84b5c6adedb8d72224b0d17ed47aa0271d0497ed44cc2e42c0e65f42dcc9657'
SDK_TIME_SHA = '4a0cf8108833e22d7bb6b3e91b8ab6dba775f03cafb522dc0a835719988d2c8a'
BEFORE = (b'    if (bad != 0) { record_wrapper_error(); }\n'
          b'    timestamp.enable_tsc();\n'
          b'    collective[0] = @as(f32, run_config[0]);')
AFTER = (b'    if (bad != 0) { record_wrapper_error(); }\n'
         b'    collective[0] = @as(f32, run_config[0]);')
CHANGED = {'source/kernel.csl', 'source/source-manifest.json'}


def need(ok, message):
    if not ok:
        raise ValueError(message)


def item(raw):
    return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def json_bytes(value):
    return (json.dumps(value, indent=2, allow_nan=False) + '\n').encode()


def read(path):
    path = Path(path)
    need(path.is_file() and not path.is_symlink(), 'Regular source file: ' + str(path))
    return path.read_bytes()


def safe_name(name):
    p = PurePosixPath(name)
    need(name and not p.is_absolute() and '..' not in p.parts and str(p) == name
         and '\\' not in name and ':' not in name, 'Portable relative source name')


def tree(root):
    root = Path(root)
    need(root.is_dir() and not root.is_symlink(), 'Regular source tree')
    result = {}
    for path in root.rglob('*'):
        need(not path.is_symlink(), 'No source-tree symlinks')
        if path.is_file():
            name = path.relative_to(root).as_posix()
            safe_name(name)
            result[name] = read(path)
    return result


def fix_kernel(parent):
    need(item(parent)['sha256'] == PARENT_KERNEL_SHA, 'Exact frozen parent kernel')
    need(parent.count(BEFORE) == 1 and parent.count(b'timestamp.enable_tsc();') == 2,
         'Exactly the two reviewed clock starts')
    operator = parent.split(b'fn start_operator() void {', 1)[1].split(
        b'// RESIDENT-PCG-MATH-FRAGMENT-BEGIN', 1)[0]
    need(operator.count(BEFORE) == 1, 'Only the operator-local reset is removed')
    fixed = parent.replace(BEFORE, AFTER, 1)
    need(fixed.count(b'timestamp.enable_tsc();') == 1 and fixed.count(AFTER) == 1,
         'Exactly one remaining pilot-owned clock initialization')
    need(fixed.replace(AFTER, BEFORE, 1) == parent, 'Exact reversible one-line deletion')
    need(fixed.split(b'// RESIDENT-PCG-MATH-FRAGMENT-BEGIN', 1)[1] ==
         parent.split(b'// RESIDENT-PCG-MATH-FRAGMENT-BEGIN', 1)[1], 'Entire pilot math remains byte-identical')
    return fixed


def lineage(producers):
    return dict(parent_manifest_sha256=PARENT_MANIFEST_SHA, parent_kernel_sha256=PARENT_KERNEL_SHA,
        installed_time_source_sha256=SDK_TIME_SHA,
        change='Delete only timestamp.enable_tsc() in start_operator; retain pilot_start initialization.',
        preparation_sources={name: item(raw) for name, raw in producers.items()},
        mathematical_source_unchanged=True, timing_qualified=False, compiled=False, runtime_executed=False)


def transform(parent_files, parent_raw, producers):
    need(item(parent_raw)['sha256'] == PARENT_MANIFEST_SHA, 'Frozen full parent manifest')
    p = json.loads(parent_raw)
    need({n: item(raw) for n, raw in parent_files.items()} == p['files'], 'Closed exact full parent tree')
    need(set(producers) == {'prepare.py', 'contract.py'}, 'Exact preparation helper inventory')
    files = dict(parent_files)
    files['source/kernel.csl'] = fix_kernel(parent_files['source/kernel.csl'])
    inner = json.loads(parent_files['source/source-manifest.json'])
    inner['outputs']['kernel.csl'] = item(files['source/kernel.csl'])
    files['source/source-manifest.json'] = json_bytes(inner)
    m = copy.deepcopy(p)
    m['files'] = {n: item(raw) for n, raw in files.items()}
    m['sources'] = {n[7:]: pin for n, pin in m['files'].items() if n.startswith('source/')}
    m['clock_fix'] = lineage(producers)
    return files, json_bytes(m)


def validate(files, raw, parent_raw, parent_kernel, parent_inner, producers, expected_sha=None):
    if expected_sha is not None:
        need(len(expected_sha) == 64 and item(raw)['sha256'] == expected_sha, 'Reviewed clock-fixed manifest')
    need(item(parent_raw)['sha256'] == PARENT_MANIFEST_SHA, 'Pinned full parent manifest')
    p, m = json.loads(parent_raw), json.loads(raw)
    need(set(producers) == {'prepare.py', 'contract.py'}, 'Exact preparation helper set')
    need(m['clock_fix'] == lineage(producers), 'Exact explicit clock-fix provenance')
    need({n: v for n, v in m.items() if n not in {'files', 'sources', 'clock_fix'}} ==
         {n: v for n, v in p.items() if n not in {'files', 'sources'}}, 'All parent source metadata preserved')
    need(set(files) == set(p['files']), 'No added or removed candidate file')
    for name in files:
        safe_name(name)
    need({n: item(data) for n, data in files.items()} == m['files'], 'Closed clock-fixed file inventory')
    need(m['sources'] == {n[7:]: pin for n, pin in m['files'].items() if n.startswith('source/')},
         'Outer source binding')
    need(all(item(data) == p['files'][n] for n, data in files.items() if n not in CHANGED),
         'Every mathematical, protocol, matrix, input and layout file unchanged')
    need(item(parent_kernel) == p['files']['source/kernel.csl'] and
         item(parent_inner) == p['files']['source/source-manifest.json'], 'Authenticated parent source bytes')
    need(files['source/kernel.csl'] == fix_kernel(parent_kernel), 'Exact single reset deletion and no other kernel change')
    expected_inner = json.loads(parent_inner)
    expected_inner['outputs']['kernel.csl'] = item(files['source/kernel.csl'])
    need(files['source/source-manifest.json'] == json_bytes(expected_inner), 'Only kernel binding updated in inner manifest')
    need(m['selected_owners'] is None and m['real_owner_count'] == 1500 and m['stub_count'] == 0
         and m['static_limit_bytes'] == 48128, 'Unchanged all-real geometry and memory limit')
    return dict(status='PASS_EXACT_CLOCK_ONLY_SOURCE_RELATION', candidate_manifest=item(raw),
        parent_manifest_sha256=PARENT_MANIFEST_SHA, changed_candidate_files=sorted(CHANGED),
        kernel_bytes_removed=len(parent_kernel)-len(files['source/kernel.csl']),
        remaining_clock_initializations=1, mathematical_source_unchanged=True,
        matrix_input_and_layout_unchanged=True, compiled=False, runtime_executed=False, timing_qualified=False)
