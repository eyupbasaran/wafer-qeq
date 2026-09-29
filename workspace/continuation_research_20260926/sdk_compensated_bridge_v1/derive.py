"""Local-only compensation transplant; no SDK, compiler, subprocess or network."""
import argparse
import difflib
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
ORDINARY = HERE.parent / 'sdk_bridge_source_v1/candidate-v2'
COMPENSATED = ROOT / 'continuation_research_20260923/compensated_spmv_candidate_v1/candidate-v1'
ORDINARY_SHA = '4bb015f55c1dbc7337538d6498594f7b77fea10764870241130b9fc4e065b1a8'
COMPENSATED_SHA = 'e6007810ac7954271b0271b48158315fbec6bda843fadb954386849a8e76f5f7'
OLD_NATIVE_SHA = 'cbf2b533632adb12297bc4a4d8605739a7d58a0d01ab3df458971df4d93e717b'
COMP_NATIVE_SHA = '68b0c2ea7c25d511bb1ef20b8a1264a3bf75f134735be6c1306211961deb0955'
POLICY = 'prevalidated-immutable-static-plan-sdk-parallel-neumaier-two-h-v1'
VARIANT = 'sdk-parallel-neumaier-two-h-v1'
NATIVE = 'hypersparse_spmv/pe.csl'


def need(condition, label):
    if not condition:
        raise ValueError(label)


def identity(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}


def unique_replace(text, old, new):
    need(text.count(old) == 1, 'Unique frozen edit anchor')
    return text.replace(old, new, 1)


def bounded_function(text, name, next_name):
    start = text.index('fn ' + name + '(')
    end = text.index('fn ' + next_name + '(', start)
    return text[start:end]


def transplant(ordinary, prior_compensated):
    """Reverse ONLY the prior specialization, leaving its compensation exact."""
    need(identity(ordinary)['sha256'] == OLD_NATIVE_SHA, 'Exact ordinary native module')
    need(identity(prior_compensated)['sha256'] == COMP_NATIVE_SHA, 'Exact tested compensated module')
    base = ordinary.decode('utf8')
    result = prior_compensated.decode('utf8')
    result = unique_replace(result,
        'const h_mode: u32 = 0; // First-call compensated ordinary specialization; serial Hq unreachable.',
        'var h_mode: u32 = 0; // 0 ordinary SDK association, 1 canonical Kahan')
    result = unique_replace(result,
        bounded_function(result, 'begin_carry', 'compute_block'),
        bounded_function(base, 'begin_carry', 'compute_block'))
    # start_h is the final function in both authenticated native modules.
    result = unique_replace(result, result[result.index('fn start_h('):],
                            base[base.index('fn start_h('):])
    return result.encode('utf8')


def authenticated(folder, manifest_sha):
    raw = (folder / 'manifest.json').read_bytes()
    need(identity(raw)['sha256'] == manifest_sha, 'Frozen manifest identity')
    manifest = json.loads(raw)
    paths = {p.relative_to(folder / 'source').as_posix() for p in (folder / 'source').rglob('*') if p.is_file()}
    need(paths == set(manifest['sources']) and len(paths) == 1009, 'Closed 1009-source inventory')
    sources = {}
    for name, pin in manifest['sources'].items():
        path = folder / 'source' / name
        need(not path.is_symlink(), 'No source symlink')
        sources[name] = path.read_bytes()
        need(identity(sources[name]) == pin, 'Source identity: ' + name)
    return manifest, sources


def derive(output):
    output = Path(output).resolve()
    need(output.is_relative_to(HERE) and output != HERE and not output.exists(), 'Fresh owned output')
    ordinary, sources = authenticated(ORDINARY, ORDINARY_SHA)
    _, prior = authenticated(COMPENSATED, COMPENSATED_SHA)
    candidate = dict(sources)
    candidate[NATIVE] = transplant(sources[NATIVE], prior[NATIVE])
    need([name for name in sources if sources[name] != candidate[name]] == [NATIVE], 'Native-only delta')
    output.mkdir()
    for name, raw in candidate.items():
        path = output / 'source' / name
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open('xb') as f:
            f.write(raw)
    diff = ''.join(difflib.unified_diff(sources[NATIVE].decode().splitlines(True),
        candidate[NATIVE].decode().splitlines(True), fromfile='ordinary/source/' + NATIVE,
        tofile='compensated/source/' + NATIVE))
    with (output / 'changes.diff').open('x', encoding='utf8', newline='\n') as f:
        f.write(diff)
    manifest = dict(ordinary)
    manifest.update(schema='sdk-parallel-neumaier-continuous-two-h-source-v1',
        execution_policy=POLICY, arithmetic_variant=VARIANT,
        source_changes=['kernel.csl', 'layout.csl', NATIVE],
        changes_relative_to_ordinary_bridge=[NATIVE],
        ordinary_bridge_manifest_sha256=ORDINARY_SHA,
        prior_compensated_manifest_sha256=COMPENSATED_SHA,
        prior_compensated_native_sha256=COMP_NATIVE_SHA,
        prior_tested_operation_tree_new_integration=True,
        ordinary_mode_control_carry_and_epoch_source_preserved=True,
        all1000_matrix_initializers_byte_identical=True,
        wrapper_layout_clock_lifecycle_byte_identical=True,
        extra_declared_correction_bytes=972,
        compiled_memory_or_instruction_equivalence_proven=False,
        numerical_rule='Unchanged exact gamma117 inequality as common empirical acceptance; no inherited ordinary-depth theorem for compensated tree',
        numerical_epoch_identity_proven=False,
        native_module=identity(candidate[NATIVE]),
        sources={name: identity(raw) for name, raw in candidate.items()},
        diff=identity(diff.encode('utf8')), generator=identity(Path(__file__).read_bytes()))
    need(authenticated(ORDINARY, ORDINARY_SHA)[1] == sources, 'Ordinary sources unchanged')
    need(authenticated(COMPENSATED, COMPENSATED_SHA)[1] == prior, 'Prior sources unchanged')
    with (output / 'manifest.json').open('x', encoding='utf8', newline='\n') as f:
        json.dump(manifest, f, sort_keys=True, indent=2, allow_nan=False)
        f.write('\n')
    print(json.dumps({'status': 'PASS_LOCAL_COMPENSATED_BRIDGE_SOURCE_ONLY',
        'manifest': identity((output / 'manifest.json').read_bytes()),
        'native_module': manifest['native_module'], 'source_count': len(candidate),
        'changed_relative_to_ordinary': [NATIVE], 'native_qualified': False}, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, required=True)
    derive(parser.parse_args().output)
