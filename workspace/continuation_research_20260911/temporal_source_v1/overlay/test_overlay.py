"""Bounded source and synthetic-history checks; no compiler or LAMMPS execution."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import re
import struct
import time
import unittest

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
OLD = REPO / 'waferqeq-lammps-export/src/REAXFF'
UPSTREAM = REPO / 'research_question_20260909/workload_pilot/water3000_reconstruction_v1/fix_qeq_reaxff.cpp'
PINS = {
    'fix_qeq_reaxff_export.cpp': 'c651e5e6fee3725a83ea79109aa5603f097bfa47beb10c0cb5bd29c33a404568',
    'fix_qeq_reaxff_export.h': '7a50eaee195f578d83c4bbb0c57b5ade4b7f6c5ef507ca1f2498a82fe73e43a8',
}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def clean(source):
    return re.sub(r'\s+', '', source)


def removed_blocks(source):
    return re.sub(r'^[ \t]*// TEMPORAL_BEGIN[^\n]*\n.*?^[ \t]*// TEMPORAL_END[^\n]*(?:\n|$)',
                  '', source, flags=re.M | re.S)


def recover_original(source, header=False):
    result = removed_blocks(source)
    result = result.replace('#include <array>\n', '')
    if header:
        result = result.replace('  void write_history_frame();\n', '')
    return result


def in_window(step):
    return 997 <= step <= 1016


def capture_before(tags, s_history, t_history):
    if len(set(tags)) != len(tags):
        raise ValueError('Duplicate tags')
    if len(s_history) != len(tags) or len(t_history) != len(tags):
        raise ValueError('History count')
    if any(len(row) != 4 for row in s_history + t_history):
        raise ValueError('History depth')
    return (list(tags), [list(row) for row in s_history], [list(row) for row in t_history])


def sidecar_records(captured, current_tags, s_after, t_after):
    tags, s_before, t_before = captured
    if tags != current_tags:
        raise ValueError('Changed local atom order during QEq')
    return sorted((tags[i], *s_before[i], *t_before[i], *s_after[i], *t_after[i])
                  for i in range(len(tags)))


class OverlayChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cpp = (HERE / 'fix_qeq_reaxff_export.cpp').read_text()
        cls.header = (HERE / 'fix_qeq_reaxff_export.h').read_text()
        cls.upstream = UPSTREAM.read_text()

    def test_original_identity_and_complete_reversal(self):
        for name, expected in PINS.items():
            self.assertEqual(sha(OLD / name), expected)
            actual = (HERE / name).read_text()
            restored = recover_original(actual, name.endswith('.h'))
            self.assertEqual(clean(restored), clean((OLD / name).read_text()))
        corrupted = self.cpp.replace('FixQEqReaxFF::calculate_Q();', 's[0] = 0; FixQEqReaxFF::calculate_Q();')
        self.assertNotEqual(clean(recover_original(corrupted)), clean((OLD / 'fix_qeq_reaxff_export.cpp').read_text()))
        self.assertEqual(sha(UPSTREAM), '4b73d235c90459b562a5844f6a03313c4a63619a0e496a6e3dda7d1b822edf03')

    def test_upstream_layout_and_equations(self):
        u = clean(self.upstream)
        for item in ('nprev=4;', 't[i]=t_hist[i][2]+3*(t_hist[i][0]-t_hist[i][1]);',
                     's[i]=4*(s_hist[i][0]+s_hist[i][2])-(6*s_hist[i][1]+s_hist[i][3]);',
                     's_hist[i][k]=s_hist[i][k-1];', 't_hist[i][k]=t_hist[i][k-1];',
                     's_hist[i][0]=s[i];', 't_hist[i][0]=t[i];'):
            self.assertIn(item, u)
        self.assertIn('if (nprev != 4)', self.cpp)

    def test_capture_order_and_no_upstream_mutation(self):
        self.assertLess(self.cpp.index('s_history_before_[slot] = s_hist[i][k]'),
                        self.cpp.index('FixQEqReaxFF::init_matvec();'))
        self.assertLess(self.cpp.index('FixQEqReaxFF::calculate_Q();'),
                        self.cpp.index('write_waferqeq_frame();'))
        self.assertLess(self.cpp.index('write_waferqeq_frame();'),
                        self.cpp.index('record.s_after[k] = s_hist[i][k]'))
        self.assertEqual(self.cpp.count('FixQEqReaxFF::init_matvec();'), 1)
        self.assertEqual(self.cpp.count('FixQEqReaxFF::calculate_Q();'), 1)
        additions = '\n'.join(re.findall(r'// TEMPORAL_BEGIN[^\n]*\n(.*?)// TEMPORAL_END', self.cpp, re.S))
        self.assertIsNone(re.search(r'^\s*(?:s_hist|t_hist|s|t|atom->q)\[[^\n]*?\]\s*=', additions, re.M))
        self.assertNotIn('post_constructor()', additions)
        self.assertNotIn('grow_arrays(', additions)
        self.assertIn('history_tags_[i] != atom->tag[i]', self.cpp)

    def test_fixed_window_precedes_enumeration_and_preserves_base_calls(self):
        for function in ('write_waferqeq_frame', 'write_history_frame'):
            body = self.cpp.split('void FixQEqReaxFFExport::' + function + '()\n{', 1)[1]
            body = re.sub(r'//[^\n]*', '', body).lstrip()
            self.assertTrue(body.startswith('if (!capture_window(update->ntimestep)) return;'))
        self.assertIn('return timestep >= 997 && timestep <= 1016;', self.cpp)
        self.assertEqual([s for s in range(0, 1018) if in_window(s)], list(range(997, 1017)))
        # Model the source control flow: observers skip, inherited physics does not.
        base_calls = 0
        captures = []
        for step in (0, 996, 997, 1016, 1017):
            if in_window(step):
                captures.append(step)
            base_calls += 1
        self.assertEqual(base_calls, 5)
        self.assertEqual(captures, [997, 1016])

    def test_synthetic_history_shift_and_per_step_tag_alignment(self):
        tags = [9, 2]
        pre_s = [[1., 2., 3., 4.], [-1., -2., -3., -4.]]
        pre_t = [[10., 20., 30., 40.], [-10., -20., -30., -40.]]
        captured = capture_before(tags, pre_s, pre_t)
        post_s = [[99., *row[:3]] for row in pre_s]
        post_t = [[-99., *row[:3]] for row in pre_t]
        rows = sidecar_records(captured, tags, post_s, post_t)
        self.assertEqual([row[0] for row in rows], [2, 9])
        self.assertEqual(rows[1][1:5], tuple(pre_s[0]))
        self.assertEqual(rows[1][9:13], tuple(post_s[0]))
        # A changed ordering BETWEEN steps is valid when the upstream histories move with tags.
        next_capture = capture_before([2, 9], post_s[::-1], post_t[::-1])
        self.assertEqual(next_capture[1][0], list(rows[0][9:13]))
        with self.assertRaises(ValueError):
            sidecar_records(captured, [2, 9], post_s, post_t)
        with self.assertRaises(ValueError):
            capture_before([9, 9], pre_s, pre_t)
        with self.assertRaises(ValueError):
            capture_before(tags, [[1.], [2.]], pre_t)

    def test_sidecar_abi_precision_and_scoped_no_clobber(self):
        for text in ('WAFERQEQ_QEQ_HISTORY 1\\n', 'capture_window 997 1016\\n',
                     's_pre0 s_pre1 s_pre2 s_pre3 t_pre0 t_pre1 t_pre2 t_pre3 ',
                     's_post0 s_post1 s_post2 s_post3 t_post0 t_post1 t_post2 t_post3\\n'):
            self.assertIn(text, self.cpp)
        self.assertIn('system_filename.size() - 5) + ".history"', self.cpp)
        self.assertEqual(self.cpp.count('if (existing.good())'), 2)
        self.assertEqual(self.cpp.count('std::numeric_limits<double>::max_digits10'), 2)
        self.assertEqual(self.cpp.count('output.imbue(std::locale::classic())'), 2)
        values = [0., -0., 1.2345678901234567, -1.2345678901234567, 2.**-1022, 2.**100]
        for value in values:
            self.assertEqual(struct.pack('>d', value), struct.pack('>d', float(format(value, '.17g'))))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir()
    begin, cpu = time.perf_counter(), time.process_time()
    stream = io.StringIO()
    result = unittest.TextTestRunner(stream=stream, verbosity=2).run(
        unittest.defaultTestLoader.loadTestsFromTestCase(OverlayChecks))
    with (args.output / 'tests.txt').open('x', newline='\n') as handle:
        handle.write(stream.getvalue())
    record = dict(status='PASS' if result.wasSuccessful() else 'FAIL', tests=result.testsRun,
                  failures=len(result.failures), errors=len(result.errors),
                  wall_seconds=time.perf_counter()-begin, cpu_seconds=time.process_time()-cpu,
                  source_hashes={name: sha(HERE / name) for name in PINS},
                  no_compiler_or_lammps=True,
                  limits='Source-level proof plus synthetic Python model; no C++ execution, stream-library or actual trajectory proof.')
    with (args.output / 'result.json').open('x', newline='\n') as handle:
        json.dump(record, handle, indent=2)
    print(json.dumps(record))
    return 0 if result.wasSuccessful() else 2


if __name__ == '__main__':
    raise SystemExit(main())
