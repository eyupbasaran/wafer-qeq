"""Offline source tamper regressions and a descriptive clock-reset model."""
import copy
import json
import unittest
from pathlib import Path
import contract as c
import prepare


class SourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parent_files = c.tree(prepare.PARENT)
        cls.parent_raw = cls.parent_files.pop('manifest.json')
        cls.producers = {n: c.read(prepare.HERE / n) for n in ('prepare.py', 'contract.py')}
        cls.files, cls.raw = c.transform(cls.parent_files, cls.parent_raw, cls.producers)

    def verify(self, files=None, raw=None):
        return c.validate(self.files if files is None else files, self.raw if raw is None else raw,
            self.parent_raw, self.parent_files['source/kernel.csl'],
            self.parent_files['source/source-manifest.json'], self.producers)

    def rebound(self, files, mutate=None):
        m = json.loads(self.raw)
        m['files'] = {n: c.item(data) for n, data in files.items()}
        m['sources'] = {n[7:]: pin for n, pin in m['files'].items() if n.startswith('source/')}
        if mutate:
            mutate(m)
        return c.json_bytes(m)

    def test_exact_candidate(self):
        proof = self.verify()
        self.assertEqual(proof['kernel_bytes_removed'], len(b'    timestamp.enable_tsc();\n'))
        self.assertEqual(proof['remaining_clock_initializations'], 1)
        self.assertFalse(proof['timing_qualified'])

    def test_math_fragment_and_input_identity(self):
        for name in ('pilot_math.csl', 'input/arrays.npz', 'input/matrix.npz', 'source/layout.csl'):
            self.assertEqual(self.files[name], self.parent_files[name])

    def test_parent_hash_is_mandatory(self):
        with self.assertRaises(ValueError):
            c.fix_kernel(self.parent_files['source/kernel.csl'] + b'\n')

    def test_no_change_rejected(self):
        f = dict(self.files)
        f['source/kernel.csl'] = self.parent_files['source/kernel.csl']
        with self.assertRaises(ValueError): self.verify(f, self.rebound(f))

    def test_second_reset_removed_rejected(self):
        f = dict(self.files)
        f['source/kernel.csl'] = f['source/kernel.csl'].replace(b'    timestamp.enable_tsc();\n', b'')
        with self.assertRaises(ValueError): self.verify(f, self.rebound(f))

    def test_extra_kernel_change_rejected(self):
        f = dict(self.files); f['source/kernel.csl'] += b'\n'
        with self.assertRaises(ValueError): self.verify(f, self.rebound(f))

    def test_matrix_or_layout_change_rejected_even_rebound(self):
        for name in ('source/matrix/pe_0000.csl', 'source/layout.csl', 'input/arrays.npz'):
            f = dict(self.files); f[name] += b'\n'
            with self.assertRaises(ValueError): self.verify(f, self.rebound(f))

    def test_loosened_memory_policy_rejected(self):
        with self.assertRaises(ValueError):
            self.verify(raw=self.rebound(self.files, lambda m: m.update(static_limit_bytes=49152)))

    def test_extra_file_rejected(self):
        f = dict(self.files); f['extra.txt'] = b'x'
        with self.assertRaises(ValueError): self.verify(f, self.rebound(f))

    def test_inner_manifest_other_change_rejected(self):
        f = dict(self.files); m = json.loads(f['source/source-manifest.json']); m['status'] = 'COMPILED'
        f['source/source-manifest.json'] = c.json_bytes(m)
        with self.assertRaises(ValueError): self.verify(f, self.rebound(f))

    def test_producer_pin_change_rejected(self):
        m = json.loads(self.raw)
        m['clock_fix']['preparation_sources']['prepare.py']['sha256'] = '0' * 64
        with self.assertRaises(ValueError): self.verify(raw=c.json_bytes(m))

    def test_clock_reset_model(self):
        # A model of the installed enable_tsc reset, not a hardware/timing proof.
        def clocks(operator_resets):
            t, samples = 0, []
            for event, work in [('mark', 10), ('H', 3), ('mark', 20), ('mark', 7),
                                ('H', 3), ('mark', 20), ('mark', 5)]:
                if event == 'H' and operator_resets: t = 0
                t += work
                if event == 'mark': samples.append(t)
            return samples
        old, fixed = clocks(True), clocks(False)
        self.assertFalse(all(a < b for a, b in zip(old, old[1:])))
        self.assertTrue(all(a < b for a, b in zip(fixed, fixed[1:])))


if __name__ == '__main__': unittest.main()
