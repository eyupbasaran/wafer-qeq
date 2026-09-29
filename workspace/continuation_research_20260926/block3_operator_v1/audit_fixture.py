"""Independent static replay joined to the unchanged numerical parent fixture."""
import argparse
import importlib.util
import json
from pathlib import Path
import unittest
import prepare as p

HERE = Path(__file__).resolve().parent
TEST_SHA = '4b56cea2fcb87bfe5ad2318a9d9b03238ed4c8e10fe899488d2fd98a8cfc6035'
PARENT_AUDIT_SHA = '63f7817c981ddad636891482680572199762c8eddfae9f83df75b453e468686b'
FIXTURE_SHA = 'c2cf85aaf22cabd0d7cb4d085bdf3fcc4d2ab412a4f50f9f4f47eb35605e17b8'


def main(output):
    raw = (p.FIXTURE.parent/'fixture-audit-v1.json').read_bytes()
    p.need(p.ident(raw)['sha256'] == PARENT_AUDIT_SHA, 'Exact original numerical fixture audit')
    parent = json.loads(raw)
    p.need(parent['status'] == 'PASS_INDEPENDENT_ALL3000_FIXTURE_AUDIT' and
        parent['manifest_sha256'] == p.MANIFEST and parent['numerical_output_words'] == 6000 and
        parent['coefficient_terms_per_product'] == 1259670 and parent['all_scalar_intermediates_regular'] is True,
        'Original numerical oracle fully qualified')
    raw = (HERE/'candidate-v1/fixture/manifest.json').read_bytes()
    p.need(p.ident(raw)['sha256'] == FIXTURE_SHA, 'Exact block3 fixture manifest')
    path = HERE/'test_prepared.py'; raw = path.read_bytes()
    p.need(p.ident(raw)['sha256'] == TEST_SHA, 'Independent routing and identity test source')
    spec = importlib.util.spec_from_file_location('block3_independent_replay', path)
    module = importlib.util.module_from_spec(spec)
    exec(compile(raw, str(path), 'exec'), module.__dict__)
    suite = unittest.defaultTestLoader.loadTestsFromModule(module)
    run = unittest.TextTestRunner(verbosity=1).run(suite)
    p.need(run.wasSuccessful() and run.testsRun == 5, 'Every independent replay test passed')
    result = dict(status='PASS_INDEPENDENT_BLOCK3_FIXTURE_AUDIT', manifest_sha256=FIXTURE_SHA,
        numerical_output_words=6000, coefficient_terms_per_product=1259670, descriptor_groups=53000,
        reciprocal_directed_edges_replayed=24000, unchanged_original_matrix_inputs_and_numerical_oracle=True,
        parent_numerical_fixture_audit_sha256=PARENT_AUDIT_SHA, independent_test_source_sha256=TEST_SHA,
        total_link_words_per_H=1349690, descriptor_allocation=203, native_execution=False,
        compiled_fit=False, source_identity=p.ident(Path(__file__).read_bytes()))
    p.jsonsave(Path(output), result)
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('--output', type=Path, required=True)
    main(parser.parse_args().output)
