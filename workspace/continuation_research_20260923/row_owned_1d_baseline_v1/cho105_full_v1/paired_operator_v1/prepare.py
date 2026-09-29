"""Exclusive local complete-source freeze; never compiles or invokes a solver."""
import argparse
import json
from pathlib import Path
import derive

REVIEW_SHA = '56f3990ba8a01930acd1bc97befa6bf499a042ce8cfa703c5f232f35aaa57d71'
TEST_SHA = 'a4399a2448a78858e4a3418234a0dc627aa596c774cff789e6143320d396dc9d'


def prepare(output):
    review = derive.HERE / 'review-v1'
    raw = (review / 'manifest.json').read_bytes()
    if derive.identity(raw)['sha256'] != REVIEW_SHA:
        raise ValueError('Reviewed preview identity')
    meta = json.loads(raw)
    for name, record in meta['generator_inputs'].items():
        if derive.identity((derive.HERE / name).read_bytes()) != record:
            raise ValueError('Reviewed generation input changed: ' + name)
    capture = (derive.HERE / 'tests-v1/result.json').read_bytes()
    if derive.identity(capture)['sha256'] != TEST_SHA or json.loads(capture)['passed'] is not True:
        raise ValueError('Bounded source/model tests')
    parent, sources = derive.derive()
    if {name: derive.identity(raw) for name, raw in sources.items()} != meta['sources']:
        raise ValueError('Exact reviewed derived source inventory')
    for name in meta['changed_sources']:
        if sources[name] != (review / name).read_bytes():
            raise ValueError('Reviewed changed source bytes')
    carried = {name: (derive.PARENT / name).read_bytes() for name in
               ('initializer-manifest.json', 'matrix-arrays.npz', 'h32_csr.npz', 'permutation.npz')}
    # The original initializer manifest is unchanged. Its original source hashes
    # are provenance, not identities of our modified kernel/layout.
    abi = {name: {'dtype': dtype, 'extent': extent} for name, dtype, extent in (
        ('csr_values', 'f4', 196), ('csr_columns', 'u2', 196), ('csr_rowptr', 'u4', 4),
        ('input_bits', 'u4', 6), ('output_bits', 'u4', 6), ('global_q', 'f4', 210),
        ('run_config', 'u4', 3), ('operator_lifecycle', 'u4', 4), ('status', 'u4', 18),
        ('time_words', 'u2', 6), ('precheck_result', 'f4', 4), ('ready_result', 'f4', 4),
        ('done_result', 'f4', 4), ('sum_input_bits', 'u4', 2), ('sum_result_bits', 'u4', 4),
        ('sum_status', 'u4', 8))}
    result = dict(meta, schema='cho105-paired-operator-source-v1',
                  status='PASS_LOCAL_SOURCE_GENERATION_ONLY', abi_version=7, abi=abi,
                  entrypoints=['start', 'start_sum'], params={'pcols': 7, 'prows': 5},
                  preview_manifest_sha256=REVIEW_SHA, source_tests_sha256=TEST_SHA,
                  preview_contains_only_changed_sources=False,
                  carried_parent_files={n: derive.identity(b) for n, b in carried.items()},
                  original_initializer_source_hashes_not_reinterpreted=True)
    output.mkdir()
    (output / 'source').mkdir()
    for name, raw in sources.items():
        path = output / 'source' / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)
    for name, raw in carried.items():
        (output / name).write_bytes(raw)
    (output / 'changes.diff').write_bytes((review / 'changes.diff').read_bytes())
    (output / 'manifest.json').write_text(json.dumps(result, sort_keys=True, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'status': result['status'], 'manifest': derive.identity((output / 'manifest.json').read_bytes())}))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, type=Path)
    prepare(parser.parse_args().output)
