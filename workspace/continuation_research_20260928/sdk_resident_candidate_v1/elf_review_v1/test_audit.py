"""Read-only regressions. Old image use tests the parser, never new-build fit."""
import json
from pathlib import Path
from types import SimpleNamespace
import unittest

import audit


class StaticAuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.a = audit.load()
        cls.init = cls.a.module('resident_test_initializer', cls.a.INIT, cls.a.INIT_SHA)
        cls.parent = json.loads(cls.a.pinned(cls.a.PARENT / 'initializer-manifest.json', cls.a.PARENT_SHA))
        cls.owners = {t['payload_sha256']: t['owner'] for t in cls.parent['tiles']}
        cls.reference = audit.ROOT / 'continuation_research_20260926/sdk_compensated_compile_v1/retrieval-v1/retrieved/build/bin/out_0_0.elf'

    def test_authenticates_actual_candidate_sources(self):
        cm = audit.candidate_join(self.a, audit.CANDIDATE / 'source')
        self.assertEqual(cm['abi'], 28)
        self.assertEqual(len(cm['sources']), 1009)

    def test_current_source_mutation_rejected_in_memory(self):
        original = self.a.inventory
        def changed(path):
            result = original(path)
            if path == audit.CANDIDATE / 'source':
                result = dict(result)
                result['kernel.csl'] = dict(result['kernel.csl'], sha256='0' * 64)
            return result
        self.a.inventory = changed
        try:
            with self.assertRaisesRegex(ValueError, 'source inventories identical'):
                audit.candidate_join(self.a, audit.CANDIDATE / 'source')
        finally:
            self.a.inventory = original

    def test_missing_compute_image_rejected(self):
        init = SimpleNamespace(inspect_build=lambda *_: {'images': []})
        memory = SimpleNamespace(inspect_build=lambda *args, **kwargs:
            {'stored_compute_images': 999, 'max_low_memory_end': 46000})
        with self.assertRaisesRegex(ValueError, 'Every stored compute image'):
            self.a.inspect(audit.CANDIDATE / 'source', audit.CANDIDATE / 'source', self.parent, init, memory)

    def test_reserve_violation_rejected(self):
        init = SimpleNamespace(inspect_build=lambda *_: {'images': []})
        memory = SimpleNamespace(inspect_build=lambda *args, **kwargs:
            {'stored_compute_images': 1000, 'max_low_memory_end': 48129})
        with self.assertRaisesRegex(ValueError, 'Every stored compute image'):
            self.a.inspect(audit.CANDIDATE / 'source', audit.CANDIDATE / 'source', self.parent, init, memory)

    def test_partial_parser_attributes_old_fixture_without_fit_claim(self):
        raw = self.a.raw(self.reference)
        parsed = audit.partial_elf(self.a, self.init, raw, 'reference-only.elf', self.owners)
        self.assertEqual(parsed['logical_owner'], 0)
        self.assertIsNone(parsed['attribution_error'])
        self.assertGreater(len(parsed['largest_functions']), 0)
        self.assertGreater(parsed['max_low_section_end'], 0)
        self.assertNotIn('compiled_fit', parsed)

    def test_mutated_initializer_loses_owner_attribution(self):
        raw = self.a.raw(self.reference)
        parsed = self.init.initialized_objects(raw)
        altered = bytearray(raw)
        altered[parsed['objects']['mat_vals_buf']['file_offset']] ^= 1
        report = audit.partial_elf(self.a, self.init, bytes(altered), 'mutated-in-memory.elf', self.owners)
        self.assertIsNone(report['logical_owner'])
        self.assertIn('Exact authored payload owner', report['attribution_error'])

    def test_truncated_elf_rejected(self):
        with self.assertRaises(ValueError):
            audit.partial_elf(self.a, self.init, b'bad elf', 'bad.elf', self.owners)


if __name__ == '__main__':
    unittest.main()
