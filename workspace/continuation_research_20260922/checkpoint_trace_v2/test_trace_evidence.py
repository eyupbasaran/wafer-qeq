"""Frozen v1 regressions with wording-only v2 expectations, plus label tests."""
import hashlib
from pathlib import Path
import unittest

import trace_evidence as trace

HERE = Path(__file__).resolve().parent
V1 = HERE.parent / 'checkpoint_trace_v1'
PARENT_TEST_SHA = 'ddd715f73add7df2cc479dc903f39d6edec2e6f98723fba2674831ded8098ec0'
PARENT_PARSER_SHA = '21d4d780f2fd9b4e4665d42e8f69f1f79797a993a2e34f585d327bfe1aa6f2e1'
EDITS = {
    '"terminal_unblock"': '"terminal_pre_unblock_point"',
    'TERMINAL_PROBE_UNBLOCK_OBSERVED': 'TERMINAL_PROBE_PRE_UNBLOCK_OBSERVED',
    'TERMINAL_NOT_EXERCISED_OBSERVED': 'TERMINAL_NOT_EXERCISED_PRE_UNBLOCK_OBSERVED',
    'TERMINAL_FAILURE_OBSERVED': 'TERMINAL_FAILURE_PRE_UNBLOCK_OBSERVED',
    'Root SUM and H-done callback markers occur before invariant/numerical validation.':
    'Root SUM and H-done callback markers occur before invariant/numerical validation; H_stages exited/exited_cycle describe callback entry, not validated H completion. Terminal R6 is printed before sys_mod.unblock_cmd_stream(): it establishes reaching the pre-unblock point, not successful command-stream release or completed D2H.',
}

raw = (V1 / 'test_trace_evidence.py').read_bytes()
if hashlib.sha256(raw).hexdigest() != PARENT_TEST_SHA:
    raise ValueError('Preserved v1 tests changed')
source = raw.decode()
for old, new in EDITS.items():
    source = source.replace(old, new)
scope = {'__name__': 'frozen_v1_trace_regressions', '__file__': str(V1 / 'test_trace_evidence.py')}
exec(compile(source, scope['__file__'], 'exec'), scope)
FrozenTraceTests = scope['TraceTests']


class LabelTests(unittest.TestCase):
    def test_exact_wording_only_parser_derivation(self):
        parent = (V1 / 'trace_evidence.py').read_bytes()
        self.assertEqual(hashlib.sha256(parent).hexdigest(), PARENT_PARSER_SHA)
        expected = parent.decode()
        for old, new in EDITS.items():
            self.assertEqual(expected.count(old), 1, old)
            expected = expected.replace(old, new, 1)
        self.assertEqual((HERE / 'trace_evidence.py').read_bytes(), expected.encode())

    def test_terminal_label_means_pre_unblock(self):
        result = trace.parse_bytes(scope['complete_log']().data())
        self.assertEqual(result['classification'], 'TERMINAL_PROBE_PRE_UNBLOCK_OBSERVED')
        self.assertEqual(result['root_last_event']['name'], 'terminal_pre_unblock_point')
        self.assertIn('not successful command-stream release or completed D2H', result['interpretation'])
        self.assertFalse(result['numerical_correctness_proven'])

    def test_H_callback_does_not_claim_validation(self):
        result = trace.parse_bytes(scope['before_hq']().data())
        done = [event for event in result['root_events'] if event['event'] == 4]
        self.assertEqual(done[0]['name'], 'H_done_callback_before_validation')
        self.assertIn('exited/exited_cycle describe callback entry', result['interpretation'])


if __name__ == '__main__':
    unittest.main(verbosity=2)
