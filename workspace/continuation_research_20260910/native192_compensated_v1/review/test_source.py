"""Read-only source/ABI regression gate; not a CSL compiler or interpreter."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import re
import time
import unittest

ROOT = Path(__file__).resolve().parents[1]
WORKSPACE = ROOT.parents[1]
OLD = WORKSPACE / 'overnight_research_20260910/native192_rowowned_timing_v1/source'
NEW = ROOT / 'source'
INNER = Path('benchmarks/spmv-hypersparse/src/hypersparse_spmv/pe.csl')
KERNEL = Path('benchmarks/spmv-hypersparse/src/kernel.csl')
LAYOUT = Path('benchmarks/spmv-hypersparse/src/layout.csl')
OLD_SHA = 'c9cef25b25d00da9a74dc1a095ae46d77167fa362779276185fabf34ab0057f3'
NEW_SHA = '4d3ba3164948b6163d99fdbeb828ca000d3a8d7ecb4178d06e8541f8d0f4640f'
DRAFT_SHA = '9b62e7c4b738d7d6372d79623df116fa3c576c92091e87a1d7e412f499eab872'
BLOCK = re.compile(r'^[ \t]*// COMPENSATED_BEGIN (?P<name>[^\n]+)\n.*?^[ \t]*// COMPENSATED_END (?P=name)\n', re.M | re.S)
REPLACEMENTS = {
    'north product': '            (y_vals_buf.*)[y_idx] += x_val * (mat_vals_buf.*)[local_col_loc + j];\n',
    'south product': '            (y_vals_buf.*)[y_idx] += x_val * (mat_vals_buf.*)[local_col_loc + j];\n',
    'directional merge': '        curr_val = y_vals_north_buf[north_idx] + y_vals_south_buf[south_idx];\n',
    'owner local partial': '            (y_local_buf.*)[curr_row - y_local_low] += curr_val;\n',
    'owner from east': '            (y_local_buf.*)[(y_rows_buf.*)[i] - y_local_low] += (y_vals_buf.*)[i];\n',
    'owner from west': '        (y_local_buf.*)[(y_rows_buf.*)[i] - y_local_low] += (y_vals_buf.*)[i];\n',
}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def compact(text):
    return re.sub(r'\s+', '', text)


def body(text, name):
    at = text.index('fn ' + name + '(')
    start = text.index('{', at)
    depth = 0
    for end in range(start, len(text)):
        depth += (text[end] == '{') - (text[end] == '}')
        if depth == 0:
            return text[start + 1:end]
    raise ValueError('Unclosed function ' + name)


def recover(text):
    assert len(BLOCK.findall(text)) == 12
    value = BLOCK.sub(lambda m: REPLACEMENTS.get(m['name'], ''), text)
    return value.replace('fn spmv(x : *[local_vec_sz]f32, y: *[local_out_vec_sz]f32, mode: u32) void {',
                         'fn spmv(x : *[local_vec_sz]f32, y: *[local_out_vec_sz]f32) void {')


def check_primitive_safety(text):
    assert 'fn neumaier_step(pair: *[2]f32, term: f32) void {' in text
    assert 'rounded_add(rounded_add(' not in text
    for name in ('rounded_add', 'rounded_multiply'):
        value = body(text, name)
        assert value.index('var left_snapshot: f32 = left;') < value.index('arith_right[0] =')
        assert value.index('var right_snapshot: f32 = right;') < value.index('arith_right[0] =')
        assert 'var value: f32 = arith_result[0];' in value
        assert '.async' not in value and '@activate' not in value
    assert '@fadds(arith_result_dsd, arith_left_dsd, arith_right_dsd);' in text
    assert '@fmuls(arith_result_dsd, left_snapshot, arith_right_dsd);' in text


class SourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.old = (OLD / INNER).read_text(encoding='utf-8')
        cls.new = (NEW / INNER).read_text(encoding='utf-8')
        cls.kernel = (NEW / KERNEL).read_text(encoding='utf-8')
        cls.layout = (NEW / LAYOUT).read_text(encoding='utf-8')

    def test_closed_source_and_old_preserved(self):
        old = {p.relative_to(OLD) for p in OLD.rglob('*') if p.is_file()}
        new = {p.relative_to(NEW) for p in NEW.rglob('*') if p.is_file()}
        self.assertEqual(old, new)
        self.assertEqual(len(old), 13)
        self.assertEqual(sha(OLD / INNER), OLD_SHA)
        self.assertEqual(sha(NEW / INNER), NEW_SHA)
        self.assertEqual(sha(ROOT / 'review/inner_pe_draft_array_return.csl'), DRAFT_SHA)
        for path in old - {INNER, KERNEL, LAYOUT}:
            self.assertEqual((OLD/path).read_bytes(), (NEW/path).read_bytes(), str(path))

    def test_complete_inner_reversal(self):
        self.assertEqual(compact(recover(self.new)), compact(self.old))
        bad = self.new.replace('const RX_NORTH_Q: u16 = input_queues[0];',
                               'const RX_NORTH_Q: u16 = input_queues[1];')
        self.assertNotEqual(compact(recover(bad)), compact(self.old))

    def test_scalar_pointer_contract(self):
        check_primitive_safety(self.new)
        with self.assertRaises(AssertionError):
            check_primitive_safety((ROOT/'review/inner_pe_draft_array_return.csl').read_text())
        with self.assertRaises((AssertionError, ValueError)):
            check_primitive_safety(self.new.replace('var left_snapshot: f32 = left;', 'var left_snapshot: f32 = 0.0;', 1))

    def test_no_new_fabric_resources(self):
        for block in BLOCK.finditer(self.new):
            code = re.sub(r'//[^\n]*', '', block[0])
            self.assertIsNone(re.search(r'@(?:activate|bind_\w+|get_(?:dsr|ut_id|input_queue|output_queue|color)|initialize_queue|set_color_config)\(', code))
            self.assertNotIn('.async', code)
        self.assertEqual(re.findall(r'@get_ut_id\(\d+\)', self.new), re.findall(r'@get_ut_id\(\d+\)', self.old))

    def test_neumaier_order_and_finalization(self):
        step = body(self.new, 'neumaier_step')
        self.assertIn('rounded_add(difference, value)', step)
        self.assertIn('rounded_add(difference, sum)', step)
        self.assertIn('rounded_add(correction, error)', step)
        merge = body(self.new, 'merged_partial')
        self.assertEqual(re.findall(r'neumaier_step\(&pair, (\w+)\);', merge),
                         ['sum_n', 'correction_n', 'sum_s', 'correction_s'])
        final = body(self.new, 'finalize_owners')
        self.assertIn('(arithmetic_status.*)[7] = 1;', final)
        self.assertIn('if (arithmetic_mode == 1)', final)
        post = body(self.new, 'post_processing')
        self.assertLess(post.index('finalize_owners();'), post.index('timestamp.get_timestamp'))
        self.assertLess(post.index('finalize_owners();'), post.index('f_callback();'))

    def test_matched_observers_bounds_and_reset(self):
        owner = body(self.new, 'accumulate_owner')
        self.assertLess(owner.index('if (count < capacity)'), owner.index('(owner_arrivals.*)[at]'))
        self.assertLess(owner.index('(owner_arrivals.*)[at + 1]'), owner.index('if (arithmetic_mode == 0)'))
        self.assertIn('row >= local_out_vec_sz or kind > 2', owner)
        reset = body(self.new, 'reset_diagnostics')
        for name in ('directional_history', 'owner_arrivals', 'owner_final_state'):
            self.assertRegex(reset, r'\(' + name + r'\.\*\)\[i\] = ARITH_POISON;')
        for name in ('correction_north', 'correction_south', 'correction_owner'):
            self.assertIn(name+'[i] = 0.0;', reset)
        self.assertIn('(arithmetic_status.*)[8] = 1;', self.new)
        self.assertIn('(arithmetic_status.*)[8] = 2;', self.new)

    def test_root_interface_reset_and_error_handoff(self):
        for name in ('arithmetic_status', 'directional_history', 'owner_arrivals', 'owner_final_state'):
            self.assertIn('.'+name+' = &'+name, self.kernel)
            self.assertIn('@export_symbol('+name+'_ptr, "'+name+'")', self.kernel)
            self.assertIn('@export_name("'+name+'", [*]u32, true)', self.layout)
        self.assertEqual(body(self.kernel, 'prepare_body').count('spmv_mod.reset_diagnostics();'), 1)
        self.assertIn('arithmetic_status[9] != 0 or arithmetic_status[10] != 1', body(self.kernel, 'native_complete'))
        self.assertIn('spmv_mod.spmv(&x_tx_buf, &y_local_buf, run_config[2]);', self.kernel)
        self.assertIn('spmv_mod.spmv(&x_tx_buf, &y_local_buf, 0);', body(self.kernel, 'f_spmv'))

    def test_mode_consensus_and_unchanged_resource_arguments(self):
        self.assertIn('run_config = @zeros([3]u32)', self.kernel)
        self.assertEqual(self.kernel.count('@as(f32, run_config[1] + 2 * run_config[2])'), 2)
        self.assertIn('(run_config[1] == 0 and run_config[2] != 0)', self.kernel)
        for line in ('.input_queues=[4]u16{4, 5, 6, 7}', '.output_queues=[4]u16{2,3,4,5}',
                     '.input_queues = [1]u16{3}, .output_queues = [1]u16{6}',
                     '.input_queue_id = 2, .output_queue_id = 7'):
            self.assertIn(line, self.kernel)


def main():
    started, cpu_started = time.perf_counter(), time.process_time()
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    stream = io.StringIO()
    result = unittest.TextTestRunner(stream=stream, verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(SourceTests))
    wall, cpu = time.perf_counter()-started, time.process_time()-cpu_started
    receipt = dict(status='PASS' if result.wasSuccessful() else 'FAIL', tests=result.testsRun,
        wall_seconds=wall, cpu_seconds=cpu, kind='read-only source/ABI checks; no compiler or arithmetic execution',
        source_files={str(p.relative_to(NEW)).replace('\\','/'):sha(p) for p in NEW.rglob('*') if p.is_file()},
        components_bytes=dict(corrections=204, arithmetic_DSD_arrays=12, mode_scalar=4,
            caller_diagnostics=4*(12+5*24+2*8*3+2*3), config_extra_word=4),
        exclusions=['pointers','descriptors','other scalar locals','code','alignment','stack/spills','compiled DSR coallocation'])
    if wall > 10 or cpu > 10:
        receipt['status'] = 'FAIL_ALLOWANCE'
    with (args.output/'tests.txt').open('x', encoding='utf-8', newline='\n') as f:
        f.write(stream.getvalue())
    with (args.output/'result.json').open('x', encoding='utf-8', newline='\n') as f:
        json.dump(receipt, f, indent=2); f.write('\n')
    print(json.dumps(receipt))
    return 0 if receipt['status'] == 'PASS' else 2


if __name__ == '__main__':
    raise SystemExit(main())
