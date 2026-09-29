"""Offline final-custody/metric tests using synthetic closed captures only."""
import json
from pathlib import Path
import tempfile
import unittest

import summarize_evidence as summary
import test_trace_evidence as trace_tests
import trace_evidence


def encoded(value):
    return (json.dumps(value, indent=2, allow_nan=False)+'\n').encode()


def save(path, raw):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(raw)


def fixture(control):
    log = trace_tests.scope['before_hq']()
    for row in range(30):
        log.add('C', 1, 50*row)
        log.cycle += row
        log.add('C', 2, 50*row)
    raw = log.data()+b'@100000 Stopping due to signal 15 (Terminated)\n'
    evidence = trace_evidence.parse_bytes(raw)
    operation = dict(status='FAIL_RUNTIME', known_terminated=True, compile_invocations=0,
                     runtime_sessions_requested=1, H_applications_max=3, automatic_retry=False,
                     runtime_returncode=-9, numerical_correctness_proven=False, full_solver_qualified=False)
    runtime = dict(status='FAIL_COMMAND', known_terminated=True, returncode=-9, timeout=True)
    used = {'sim.log': raw, 'operation.json': encoded(operation), 'logs/runtime.status.json': encoded(runtime)}
    root = control/'runtime-v1/retrieved'
    for name, data in used.items():
        save(root/name, data)
    receipt = dict(job=summary.JOB, returncode=2, guard_phase='awaiting_results', shutdown_armed=False,
                   files={name: summary.identity(data) for name, data in used.items()})
    receipt_raw = encoded(receipt)
    receipt_sha = summary.identity(receipt_raw)['sha256']
    save(root/'retrieval-manifest.json', receipt_raw)
    retrieval = dict(status='PASS_COMPLETE_RETRIEVAL', returncode=0, job=summary.JOB,
                     receipt_sha256=receipt_sha, operation=operation, operation_returncode=2)
    save(control/'runtime-v1/result.json', encoded(retrieval))
    ack = dict(status='PASS_EXACT_RECEIPT_ACKNOWLEDGED', returncode=0, ssh_known_terminated=True,
               remote_completion_confirmed=True, job=summary.JOB, receipt_sha256=receipt_sha,
               acknowledged_operation_returncode=2, acknowledged_operation_status='FAIL_RUNTIME',
               acknowledged_runtime_sessions=1)
    save(control/'acknowledgement-v1/result.json', encoded(ack))
    pipeline = dict(status='PASS_TRACE_DIAGNOSTIC_EVIDENCE_ONLY', results_acknowledged=True,
                    receipt_sha256=receipt_sha, operation=operation, trace_evidence_status=evidence['status'],
                    trace_classification=evidence['classification'], trace_marker_count=evidence['marker_count'])
    save(control/'pipeline-result.json', encoded(pipeline))
    save(control/'trace-evidence.json', encoded(evidence))
    parser_raw = (summary.HERE/'trace_evidence.py').read_bytes()
    save(control/'preparation.json', encoded(dict(provenance=dict(trace_parser=summary.identity(parser_raw)))))
    return evidence


class FinalSummaryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.control = Path(self.temp.name)/'control'
        self.evidence = fixture(self.control)

    def change(self, name, mutate):
        path = self.control/name
        value = json.loads(path.read_bytes())
        mutate(value)
        path.write_bytes(encoded(value))

    def fails(self):
        with self.assertRaises((OSError, ValueError, KeyError, TypeError)):
            summary.summarize(self.control)

    def test_closed_timeout_is_diagnostic_not_scientific_success(self):
        result = summary.summarize(self.control)
        self.assertEqual(result['status'], 'PASS_CLOSED_TRACE_DIAGNOSTIC_SUMMARY')
        self.assertEqual(result['runtime_operation_status'], 'FAIL_RUNTIME')
        self.assertTrue(result['runtime_timeout'])
        self.assertFalse(result['numerical_correctness_proven'])
        self.assertFalse(result['native_performance_claimed'])
        self.assertFalse(result['deadlock_proven'])
        metrics = result['diagnostic_metrics']
        self.assertEqual(metrics['initial_Hp_launch_to_callback_cycles'], 10)
        self.assertEqual(metrics['Hq_launch_to_root_Q_READY_cycles'], 10)
        self.assertEqual(metrics['C0_compute_entry_to_exit_cycles'],
                         dict(observed_rows=30, min=10, median=24.5, max=39))
        self.assertEqual(metrics['sample_progress_counts'], {'unobserved': 0, 'compute_exit@0': 30})
        self.assertFalse(metrics['all_30_rows_sampled_carry_complete'])
        expected = 100000-self.evidence['H_stages'][1]['entered_cycle']
        self.assertEqual(metrics['pending_Hq_launch_to_terminal_log_cycle_span'], expected)

    def test_unfinished_pipeline_is_refused(self):
        (self.control/'pipeline-result.json').unlink()
        self.fails()

    def test_unacknowledged_pipeline_is_refused(self):
        self.change('pipeline-result.json', lambda obj: obj.update(results_acknowledged=False))
        self.fails()

    def test_incomplete_retrieval_refused(self):
        self.change('runtime-v1/result.json', lambda obj: obj.update(status='FAIL_TRANSPORT'))
        self.fails()

    def test_wrong_job_refused(self):
        self.change('runtime-v1/result.json', lambda obj: obj.update(job='other-runtime'))
        self.fails()

    def test_changed_receipt_refused(self):
        path = self.control/'runtime-v1/retrieved/retrieval-manifest.json'
        path.write_bytes(path.read_bytes()+b'\n')
        self.fails()

    def test_changed_log_refused(self):
        path = self.control/'runtime-v1/retrieved/sim.log'
        path.write_bytes(path.read_bytes()+b'@200000 extra\n')
        self.fails()

    def test_changed_operation_refused(self):
        self.change('runtime-v1/retrieved/operation.json', lambda obj: obj.update(runtime_returncode=0))
        self.fails()

    def test_saved_evidence_tampering_refused(self):
        def change(obj):
            obj['H_stages'][0]['exited_cycle'] += 1
        self.change('trace-evidence.json', change)
        self.fails()

    def test_trace_classification_binding(self):
        self.change('pipeline-result.json', lambda obj: obj.update(trace_classification='WRONG'))
        self.fails()

    def test_parser_pin_binding(self):
        def change(obj):
            obj['provenance']['trace_parser']['sha256'] = '0'*64
        self.change('preparation.json', change)
        self.fails()

    def test_acknowledgement_receipt_must_match(self):
        self.change('acknowledgement-v1/result.json', lambda obj: obj.update(receipt_sha256='0'*64))
        self.fails()

    def test_large_file_rejected_before_read(self):
        path = self.control/'trace-evidence.json'
        path.write_bytes(b'x'*(summary.MAX_FILE+1))
        self.fails()

    def test_duplicate_keys_rejected(self):
        with self.assertRaisesRegex(ValueError, 'Duplicate JSON key'):
            summary.decode(b'{"status":1,"status":2}')

    def test_absent_terminal_cycle_has_no_residency_span(self):
        result = summary.metrics(self.evidence, b'@1000 ordinary log\n')
        self.assertIsNone(result['pending_Hq_launch_to_terminal_log_cycle_span'])
        self.assertEqual(result['global_cycle_observations']['max_logged_global_cycle'], 1000)

    def test_cycle_parser_rejects_truncation_and_long_lines(self):
        for raw in (b'@123 unfinished', b'@1 '+b'x'*summary.MAX_LINE+b'\n'):
            with self.assertRaises(ValueError):
                summary.log_cycle_observations(raw)

    def test_only_observed_C0_rows_enter_statistics(self):
        log = trace_tests.scope['before_hq']().add('C', 1, 0).add('C', 2, 0).add('C', 1, 50)
        raw = log.data()
        result = summary.metrics(trace_evidence.parse_bytes(raw), raw)
        self.assertEqual(result['C0_compute_entry_to_exit_cycles']['observed_rows'], 1)
        self.assertEqual(result['C0_completed_rows'], [0])
        self.assertEqual(result['sample_progress_counts']['compute_enter@0'], 1)
        self.assertEqual(result['sample_progress_counts']['unobserved'], 28)

    def test_summary_does_not_write_files(self):
        before = {p.relative_to(self.control).as_posix(): p.read_bytes()
                  for p in self.control.rglob('*') if p.is_file()}
        summary.summarize(self.control)
        after = {p.relative_to(self.control).as_posix(): p.read_bytes()
                 for p in self.control.rglob('*') if p.is_file()}
        self.assertEqual(before, after)


if __name__ == '__main__':
    unittest.main(verbosity=2)
