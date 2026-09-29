"""Exclusive ABI8 reserved-identifier correction; no science or compiler call."""
import argparse
import difflib
import hashlib
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
PARENT = HERE/'candidate-v1'
PARENT_SHA = '2a6556ac2a4ed1f8f2f66e1fa58e12e3ce992dc780eb9dd53793ff9406edc7b1'
BEFORE = (b'fn source_lane(packed: u16) u16 {\n'
          b'    return if (operator_mask == 2) @as(u16, 1) else packed;\n}')
AFTER = BEFORE.replace(b'packed', b'packed_index')
QUALIFICATIONS = {
    'prepare-tests-v1/result.json': 'e3cbf123c9e19a65ce5ee7716ead6ddab88c7cb4d0e24195b4c24aa92f56f9b6',
    'prepare-capture-v1/result.json': '53fc22db19cb4e23f1236e0cf2b6df482352052bf23c567f2f4d2e9959aff916',
}


def identity(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}


def pinned(path, sha):
    raw = path.read_bytes()
    if identity(raw)['sha256'] != sha:
        raise ValueError('Preserved source identity: ' + str(path))
    return raw


def transform(raw):
    if raw.count(BEFORE) != 1 or len(re.findall(rb'\bpacked\b', raw)) != 2 or re.search(rb'\bpacked_index\b', raw):
        raise ValueError('Exact two-token reserved-identifier correction')
    changed = raw.replace(BEFORE, AFTER)
    if changed.replace(AFTER, BEFORE) != raw or re.search(rb'\bpacked\b', changed):
        raise ValueError('Reversible identifier-only correction')
    return changed


def collect():
    meta = json.loads(pinned(PARENT/'manifest.json', PARENT_SHA))
    sources = {p.relative_to(PARENT/'source').as_posix(): p.read_bytes() for p in (PARENT/'source').rglob('*') if p.is_file()}
    if len(sources) != 39 or {n: identity(b) for n, b in sources.items()} != meta['sources']:
        raise ValueError('Closed preserved ABI8 source inventory')
    if meta['abi_version'] != 8 or meta['entrypoints'] != ['start'] or meta['compiled_memory_fit_proven'] is not False:
        raise ValueError('Source-only full auxiliary solver')
    carried = {n: (PARENT/n).read_bytes() for n in meta['carried_parent_files']}
    if {n: identity(b) for n, b in carried.items()} != meta['carried_parent_files']:
        raise ValueError('Unchanged matrix and identity-order artifacts')
    for name, record in meta['local_qualification_files'].items():
        if identity((HERE/name).read_bytes()) != record:
            raise ValueError('Preserved original qualification: '+name)
    qualifications = {}
    for name, sha in QUALIFICATIONS.items():
        raw = pinned(HERE/name, sha)
        capture = json.loads(raw)
        if capture['passed'] is not True or capture['known_terminated'] is not True or capture['returncode'] != 0:
            raise ValueError('Completed source freeze')
        qualifications[name] = identity(raw)
    changed = dict(sources, **{'kernel.csl': transform(sources['kernel.csl'])})
    if len(meta['abi']) != 22 or changed['kernel.csl'].count(b'timestamp.enable_tsc();') != 1:
        raise ValueError('Unchanged ABI and clock semantics')
    return meta, sources, changed, carried, qualifications


def prepare(output):
    meta, old, new, carried, qualifications = collect()
    test_raw = (HERE/'identifier-tests-v2/result.json').read_bytes()
    test = json.loads(test_raw)
    if test['passed'] is not True or test['known_terminated'] is not True or test['returncode'] != 0:
        raise ValueError('Passing bounded identifier correction tests')
    result = dict(meta)
    result['schema'] = 'cho105-cold-paired-auxiliary-source-v2'
    result['clock_corrected_ancestor_preview_manifest_sha256'] = result.pop('preview_manifest_sha256')
    result['source_identifier_correction'] = {
        'parent_candidate_manifest_sha256': PARENT_SHA, 'renamed': {'packed': 'packed_index'},
        'identifier_occurrences': 2, 'changed_sources': ['kernel.csl'], 'all_other_38_source_files_unchanged': True,
        'reverse_rename_restores_exact_parent_kernel': True,
        'reason': 'Paired component compile rejected reserved identifier packed; no ABI8 compile was attempted.',
        'compiler_invocations': 0, 'runtime_sessions': 0, 'numerical_arithmetic_changed': False}
    result['sources'] = {n: identity(b) for n, b in new.items()}
    result['identifier_correction_inputs'] = {
        'prepare_identifier_v2.py': identity(Path(__file__).read_bytes()),
        'test_identifier_v2.py': identity((HERE/'test_identifier_v2.py').read_bytes()),
        'identifier-tests-v2/result.json': identity(test_raw), **qualifications}
    delta = ''.join(difflib.unified_diff(old['kernel.csl'].decode().splitlines(True), new['kernel.csl'].decode().splitlines(True),
        fromfile='candidate-v1/kernel.csl', tofile='candidate-v2/kernel.csl'))
    output.mkdir()
    (output/'source').mkdir()
    for name, raw in new.items():
        path = output/'source'/name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)
    for name, raw in carried.items(): (output/name).write_bytes(raw)
    # Preserve the original full integration diff separately from the new exact delta.
    (output/'ancestor-integration.diff').write_bytes((PARENT/'changes.diff').read_bytes())
    (output/'changes.diff').write_text(delta, encoding='utf-8', newline='\n')
    (output/'manifest.json').write_text(json.dumps(result, sort_keys=True, indent=2)+'\n', encoding='utf-8')
    print(json.dumps({'status': result['status'], 'manifest': identity((output/'manifest.json').read_bytes())}))


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--output', required=True, type=Path)
    prepare(p.parse_args().output)
