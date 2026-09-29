"""Full-grid source/input preparation checks; no compiler, H product or runtime."""
import io
import json
from pathlib import Path
import tempfile
import unittest

import numpy as np

import generation as g
import prepare_fullgrid as full

TARGET = g.HERE/'fullgrid-source-v1'


class FullGridPreparationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest = json.loads((TARGET/'manifest.json').read_text())
        cls.sources = g.source_tree(TARGET/'source')
        cls.original = g.source_tree(full.FULL_PARENT/'source')
        cls.preflight = json.loads((TARGET/'source-preflight.json').read_text())

    def test_complete_revalidation_without_generation(self):
        self.assertEqual(full.validate(TARGET), self.manifest)

    def test_genuine_1009_source_inventory_and_no_stub(self):
        self.assertEqual(len(self.sources), 1009)
        self.assertEqual(set(self.sources), set(self.original))
        self.assertNotIn('stub.csl', self.sources)
        self.assertNotIn(b'"stub.csl"', self.sources['layout.csl'])
        self.assertEqual(self.manifest['full_kernel_count'], 1000)
        self.assertEqual(self.manifest['stub_assignments'], 0)
        self.assertEqual(self.preflight['full_kernel_owners'], list(range(1000)))

    def test_genuine_full_layout_is_original_and_not_selected(self):
        layout = self.sources['layout.csl']
        self.assertEqual(layout, self.original['layout.csl'])
        self.assertEqual(g.identity(layout)['sha256'], full.FULL_LAYOUT_SHA)
        self.assertNotEqual(layout, (g.HERE/'candidate-v1/source/layout.csl').read_bytes())

    def test_only_two_csl_files_and_manifest_differ_from_original_full_source(self):
        self.assertEqual(sorted(n for n in self.sources if self.sources[n] != self.original[n]),
                         [g.NATIVE, 'kernel.csl', 'source-manifest.json'])

    def test_exact_selected_specialization_kernel_native_and_fragment(self):
        for name in ('kernel.csl', g.NATIVE):
            self.assertEqual(self.sources[name], (g.HERE/'candidate-v1/source'/name).read_bytes())
        g.reverse_kernel(self.sources['kernel.csl'])
        g.reverse_native(self.sources[g.NATIVE])
        fragment = (TARGET/'provenance/pilot-math.csl').read_bytes()
        self.assertEqual(g.identity(fragment)['sha256'], g.FRAGMENT_SHA)
        self.assertEqual(self.sources['kernel.csl'].count(fragment.rstrip()), 1)

    def test_all_1000_matrix_modules_are_byte_preserved(self):
        for owner in range(1000):
            name = f'matrix/pe_{owner:04d}.csl'
            self.assertEqual(self.sources[name], self.original[name], name)

    def test_five_unchanged_support_modules(self):
        names = [n for n in self.sources if not n.startswith('matrix/') and
                 n not in ('kernel.csl', g.NATIVE, 'layout.csl', 'source-manifest.json')]
        self.assertEqual(len(names), 5)
        for name in names:
            self.assertEqual(self.sources[name], self.original[name], name)

    def test_authored_source_manifest_inventories_actual_new_pins(self):
        authored = json.loads(self.sources['source-manifest.json'])
        self.assertEqual(authored['schema'], 'resident-two-update-source-v1')
        self.assertEqual(authored['status'], 'GENERATED_UNCOMPILED')
        self.assertEqual(authored['outputs'], {n: g.identity(v) for n, v in self.sources.items()
                                               if n != 'source-manifest.json'})
        self.assertEqual(authored['supporting_source_files_preserved'], 5)
        self.assertEqual(authored['modified_csl_files'], full.MODIFIED_CSL)
        self.assertEqual(authored['ordinary_specialization']['native_lineage_exception'], g.NATIVE)

    def test_packed_chi_b_archive_is_byte_frozen_and_contains_no_outputs(self):
        raw = (TARGET/'input/arrays.npz').read_bytes()
        self.assertEqual(raw, (full.FULL_PARENT/'input/arrays.npz').read_bytes())
        self.assertEqual(g.identity(raw), dict(bytes=1426, sha256=full.INPUT_SHA))
        with np.load(io.BytesIO(raw), allow_pickle=False) as archive:
            self.assertEqual(archive.files, ['pilot_input_bits'])
            self.assertEqual(archive['pilot_input_bits'].shape, (25, 40, 6))
            self.assertEqual(archive['pilot_input_bits'].dtype, np.dtype('<u4'))
        self.assertFalse(self.manifest['input_payload']['reference_outputs'])
        self.assertEqual(self.manifest['input_payload']['raw_bytes'], 24000)

    def test_preflight_matches_adapter_contract(self):
        p = self.preflight
        self.assertEqual(p['status'], 'PASS_FROZEN_ORDINARY_SPECIALIZATION_SOURCE_RELATIONSHIPS')
        self.assertEqual(p['source_files_checked'], 1009)
        self.assertEqual(p['matrix_initializers_unchanged'], 1000)
        self.assertEqual(p['supporting_csl_files_unchanged'], 5)
        self.assertEqual(p['modified_csl_files'], full.MODIFIED_CSL)
        for key, name in (('kernel_sha256', 'kernel.csl'), ('layout_sha256', 'layout.csl'),
                          ('native_sha256', g.NATIVE)):
            self.assertEqual(p[key], g.identity(self.sources[name])['sha256'])
        self.assertEqual(p['native_parent_sha256'], g.NATIVE_PARENT_SHA)
        self.assertEqual(p['actual_source_abi']['raw_named_backing_bytes_per_pe'], 1740)

    def test_capability_and_preparation_only_claims_are_explicit(self):
        m = self.manifest
        self.assertEqual(m['schema'], 'resident-two-update-source-input-v1')
        self.assertEqual(m['supported_modes'], [0])
        self.assertFalse(m['mode1_supported'])
        self.assertFalse(m['runtime_authorized'])
        self.assertFalse(m['all_invalid_state_behaviors_equivalent'])
        for name in ('compiler_invocations', 'H_products', 'solver_runs', 'network_connections'):
            self.assertEqual(m[name], 0)
        for name in ('compiled_fit_proven', 'full_grid_static_layout_proven', 'numerical_correctness_proven'):
            self.assertFalse(m[name])

    def test_fresh_output_required(self):
        before = (TARGET/'manifest.json').read_bytes()
        with self.assertRaisesRegex(ValueError, 'Fresh full-grid'):
            full.prepare(TARGET)
        self.assertEqual((TARGET/'manifest.json').read_bytes(), before)

    def test_fresh_regeneration_and_reject_unlisted_file(self):
        with tempfile.TemporaryDirectory(prefix='ordinary-fullgrid-test-') as td:
            target = Path(td)/'full'
            self.assertEqual(full.prepare(target), self.manifest)
            with (target/'unlisted.txt').open('x') as f:
                f.write('synthetic invalid fixture')
            with self.assertRaisesRegex(ValueError, 'Closed exact full-grid'):
                full.validate(target)


if __name__ == '__main__':
    unittest.main(verbosity=2)
