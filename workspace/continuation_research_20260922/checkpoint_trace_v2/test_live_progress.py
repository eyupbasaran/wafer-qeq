"""Bounded offline live-reader regressions; no network, SDK or running files."""
import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock

import live_progress as live


def progress(elapsed=60, rss=1234, count=2, **extra):
    return json.dumps(dict(status='RUNTIME_PROGRESS', elapsed_seconds=elapsed,
                          process_group_rss_bytes=rss, live_process_count=count, **extra)).encode() + b'\n'


class LiveReaderTests(unittest.TestCase):
    def read(self, data, size=None):
        return live.summarize_prefix(data, len(data) if size is None else size)

    def test_start_marker_and_latest_progress(self):
        data = b'TRACE_MARKER @7373 QTR R 1 0\n' + progress(60) + progress(120)
        result = self.read(data)
        self.assertEqual(result['root_last_event']['name'], 'start')
        self.assertEqual(result['root_last_event']['cycle'], 7373)
        self.assertEqual(result['latest_runtime_progress']['elapsed_seconds'], 120)
        self.assertEqual(result['valid_runtime_progress_records'], 2)
        self.assertTrue(result['provisional'])
        self.assertFalse(result['final_custody_verified'])
        self.assertFalse(result['full_operation_complete'])
        self.assertEqual(result['row_last_sample_counts'], {'unobserved': 30})

    def test_only_complete_marker_lines(self):
        data = b'TRACE_MARKER @1 QTR R 1 0\nTRACE_MARKER @2 QTR R 2 100'
        result = self.read(data)
        self.assertEqual(result['complete_marker_lines_observed'], 1)
        self.assertTrue(result['coverage']['later_markers_may_exist'])
        self.assertFalse(result['coverage']['all_observed_bytes_are_complete_lines'])

    def test_exact_prefix_only(self):
        data = b' TRACE_MARKER @1 QTR R 1 0\nNOTTRACE_MARKER @2 QTR R 1 0\n'
        result = self.read(data)
        self.assertEqual(result['complete_marker_lines_observed'], 0)
        self.assertEqual(result['trace_classification'], 'NO_MARKERS_NO_LOCALIZATION')

    def test_invalid_complete_marker_is_rejected(self):
        result = self.read(b'TRACE_MARKER @1 QTR R 1 invalid\n')
        self.assertEqual(result['status'], 'PROVISIONAL_TRACE_PARSE_REJECTED')

    def test_CRLF_marker(self):
        result = self.read(b'TRACE_MARKER @1 QTR R 1 0\r\n')
        self.assertEqual(result['status'], 'PROVISIONAL_LIVE_TRACE_SNAPSHOT')

    def test_huge_evidence_frame_is_never_forwarded(self):
        prefix = b'TRACE_MARKER @1 QTR R 1 0\nEVIDENCE '
        data = prefix + b'A' * (live.MAX_BYTES-len(prefix))
        result = self.read(data, live.MAX_BYTES*10)
        self.assertEqual(result['complete_marker_lines_observed'], 1)
        self.assertTrue(result['coverage']['cap_reached'])
        self.assertFalse(result['coverage']['covers_observed_bytes'])
        self.assertTrue(result['coverage']['evidence_frame_seen_and_ignored'])
        self.assertTrue(result['coverage']['later_markers_may_exist'])
        self.assertLess(len(json.dumps(result)), 5000)

    def test_complete_small_evidence_frame_ignored(self):
        result = self.read(b'EVIDENCE this-payload-must-not-appear\n')
        self.assertTrue(result['coverage']['evidence_frame_seen_and_ignored'])
        self.assertNotIn('this-payload-must-not-appear', json.dumps(result))

    def test_progress_allowlist_hides_extra_fields(self):
        result = self.read(progress(secret='never-print-this'))
        self.assertNotIn('secret', result['latest_runtime_progress'])
        self.assertNotIn('never-print-this', json.dumps(result))

    def test_invalid_progress_is_counted_without_exposure(self):
        for record in (progress(float('nan')), progress(True), progress(rss=-1),
                       progress(count=True), b'{"status":"RUNTIME_PROGRESS",broken}\n'):
            result = self.read(record)
            self.assertIsNone(result['latest_runtime_progress'])
            self.assertEqual(result['rejected_runtime_progress_records'], 1)

    def test_oversized_progress_line_is_rejected(self):
        result = self.read(progress(extra='z' * 5000))
        self.assertEqual(result['rejected_runtime_progress_records'], 1)

    def test_partial_runtime_progress_ignored(self):
        result = self.read(progress()[:-1])
        self.assertIsNone(result['latest_runtime_progress'])

    def test_size_accounting_fail_closed(self):
        with self.assertRaises(ValueError):
            self.read(b'x'*(live.MAX_BYTES+1))
        with self.assertRaises(ValueError):
            self.read(b'123', 2)

    def test_parser_is_pinned(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'bad_parser.py'
            path.write_bytes(b'raise RuntimeError("should not execute")')
            with self.assertRaisesRegex(ValueError, 'reviewed v2 parser'):
                live.pinned_parser(path)

    def test_real_file_reads_only_prefix(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'stdout.txt'
            data = b'TRACE_MARKER @1 QTR R 1 0\nEVIDENCE ' + b'Z'*(live.MAX_BYTES*2)
            path.write_bytes(data)
            before = path.read_bytes()
            result = live.read_snapshot(path)
            self.assertEqual(result['coverage']['bytes_read'], live.MAX_BYTES)
            self.assertFalse(result['coverage']['covers_observed_bytes'])
            self.assertEqual(path.read_bytes(), before)

    def test_no_last_line_leak(self):
        result = self.read(b'private-unrelated-message\nTRACE_MARKER @1 QTR R 1 0\n')
        self.assertNotIn('private-unrelated-message', json.dumps(result))

    def test_carry_rows_grouped_separately(self):
        root = [(1,0)] + [(2,x) for x in (100,0,1,2,3,4,5,6,7,30)] + [(3,2),(4,2)]
        root += [(2,x) for x in (8,9,10,11,12,13,20,21,31)] + [(3,5),(5,2)]
        lines = [f'TRACE_MARKER @{10*i+1} QTR R {event} {value}\n'.encode()
                 for i,(event,value) in enumerate(root)]
        lines += [b'TRACE_MARKER @1000 QTR C 1 0\n', b'TRACE_MARKER @1010 QTR C 2 0\n',
                  b'TRACE_MARKER @1020 QTR C 1 50\n']
        result = self.read(b''.join(lines))
        self.assertEqual(result['row_last_sample_counts']['compute_exit@0'], 1)
        self.assertEqual(result['row_last_sample_counts']['compute_enter@0'], 1)
        self.assertEqual(result['row_last_sample_counts']['unobserved'], 28)
        self.assertEqual(result['rows_by_last_sample']['compute_exit@0'], [0])
        self.assertEqual(result['rows_by_last_sample']['compute_enter@0'], [1])
        self.assertEqual(result['H_stages'][-1]['mode'], 1)


if __name__ == '__main__':
    unittest.main(verbosity=2)
