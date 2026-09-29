"""Source adaptation and frozen-clock-failure regressions; no new runtime."""
import hashlib
from pathlib import Path
import unittest
import pilot_audit as a


class AuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.old, run_gate, source_gate = a.configured()
        cls.run_gate = staticmethod(run_gate)
        cls.source_gate = staticmethod(source_gate)
        cls.auditors, cls.records = cls.old.load_auditors()

    def test_same_run_code_and_numerical_functions(self):
        self.assertIs(self.run_gate.__code__, self.old.run_audit.__code__)
        self.assertIs(self.run_gate.__globals__['audit_complete_math'], self.old.audit_complete_math)
        self.assertIs(self.run_gate.__globals__['load_auditors'], self.old.load_auditors)

    def test_fixed_source_admitted_with_exact_relation(self):
        r = self.source_gate(a.HERE / 'candidate-full-v1/source', a.KERNEL_SHA, self.auditors)
        self.assertEqual(r['kernel']['sha256'], a.KERNEL_SHA)
        self.assertEqual(r['fragment']['sha256'], self.old.FRAGMENT_SHA)
        self.assertEqual(r['native']['sha256'], self.old.NATIVE_SHA)
        self.assertEqual(r['clock_only_source_relation']['kernel_bytes_removed'], 28)

    def test_old_source_is_not_admitted_as_fixed(self):
        with self.assertRaises(ValueError):
            self.source_gate(self.old.SOURCE_TREE, a.KERNEL_SHA, self.auditors)

    def test_old_kernel_argument_rejected(self):
        with self.assertRaises(ValueError):
            self.source_gate(a.HERE / 'candidate-full-v1/source', self.old.KERNEL_SHA, self.auditors)

    def test_actual_preserved_reset_failure_still_fails(self):
        path = a.HERE.parent / 'grid_runtime_v2/runtime-v2/retrieved/output/capture.npz'
        raw = path.read_bytes()
        sha = 'c7ed1387f26b6e867ef472979be3d83a4c6171e495484912a2ffd2084630ded0'
        self.assertEqual(hashlib.sha256(raw).hexdigest(), sha)
        capture = self.old.decode_capture_bytes(raw, sha)
        expected = self.old.load_inputs()['expected_input_bits']
        r = self.auditors['protocol'].audit_capture(capture, expected_input_bits=expected)
        self.assertEqual(r['status'], 'FAIL_CAPTURE_PROTOCOL_OR_TIMING')
        self.assertEqual(r['error'], 'time: nine strictly ordered nonzero coarse markers')
        self.assertFalse(r['complete_capture'])
        self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), sha)

    def test_exported_start_initializes_clock_before_first_math(self):
        text = (a.HERE / 'candidate-full-v1/source/kernel.csl').read_text()
        self.assertIn('fn start() void {\n    pilot_start();\n}', text)
        self.assertEqual(text.count('timestamp.enable_tsc();'), 1)
        pilot = text.split('fn pilot_start() void {', 1)[1].split('comptime {', 1)[0]
        self.assertLess(pilot.index('timestamp.enable_tsc();'), pilot.index('pilot_reduce(100, 0.0);'))


if __name__ == '__main__': unittest.main()
