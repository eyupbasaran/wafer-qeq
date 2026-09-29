"""Source contract and exhaustive symbolic index tests; no CSL/device execution."""
from pathlib import Path
import argparse
import hashlib
import io
import json
import re
import time
import unittest

START_WALL = time.perf_counter()
START_CPU = time.process_time()
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PE = (ROOT/'device/pe_row_tree.csl').read_text(encoding='utf8')
LAYOUT = (ROOT/'device/layout_halo.csl').read_text(encoding='utf8')
ABI = {'row_config':4,'coefficient_bits':512,'q_bits':512,'products':512,
       'tree_nodes':1023,'prefix':513,'status':12}


class SourceContract(unittest.TestCase):
    def test_export_names_types_and_extents(self):
        actual = set(re.findall(r'@export_name\("([^"]+)", \[\*\]u32, true\)', LAYOUT))
        self.assertEqual(actual, set(ABI))
        symbols = set(re.findall(r'@export_symbol\(\w+_ptr, "([^"]+)"\)', PE))
        self.assertEqual(symbols, set(ABI))
        for name in ABI:
            self.assertIn(f'var {name}_ptr: [*]u32 = &{name};', PE)
        self.assertIn('@export_name("fmain", fn()void);', LAYOUT)
        self.assertIn('@export_symbol(fmain);', PE)
        self.assertIn('const CAP: i16 = 512;', PE)
        self.assertIn('const NODE_CAP: i16 = 1023;', PE)
        self.assertIn('const PREFIX_CAP: i16 = 513;', PE)

    def test_synchronous_explicit_arithmetic_only(self):
        mul = PE.split('fn multiply_bits(',1)[1].split('\n}',1)[0]
        add = PE.split('fn add_bits(',1)[1].split('\n}',1)[0]
        self.assertIn('@fmuls(result_dsd, coefficient, right_dsd);', mul)
        self.assertIn('@fadds(result_dsd, left_dsd, right_dsd);', add)
        self.assertEqual(PE.count('@fmuls('),1)
        self.assertEqual(PE.count('@fadds('),1)
        for text in (mul,add):
            self.assertNotIn('.async',text)
            self.assertIn('return @bitcast(u32, arith_result[0]);',text)
        self.assertNotIn('@fmac',PE)

    def test_only_memcpy_no_new_fabric_or_time_resources(self):
        imports = re.findall(r'@import_module\("([^"]+)"',PE)
        self.assertEqual(imports,['<memcpy/memcpy>'])
        for text in ('@activate(', '@bind_local_task(', '@get_color(', '@get_input_queue(',
                     '@get_output_queue(', '@get_dsr(', 'get_timestamp(', 'allreduce('):
            self.assertNotIn(text,PE)
        self.assertIn('@comptime_assert(@is_arch("wse3"));',PE)
        self.assertIn('@comptime_assert(width == 2 and height == 2);',LAYOUT)

    def test_bounds_are_checked_before_narrow_cast(self):
        guard = PE.index('if (active == 0 or active > 512 or width == 0 or width > 512)')
        cast = PE.index('const leaf_width: i16 = @as(i16, width);')
        failure = PE.index('if (status[10] != 0)')
        self.assertLess(guard,failure)
        self.assertLess(failure,cast)
        self.assertIn('(width & (width - 1)) != 0 or active > width',PE)
        self.assertIn('width > 1 and active <= width / 2',PE)
        self.assertIn('coefficient_bits[i] != 0 or q_bits[i] != 0',PE)

    def test_all_512_minimal_widths_have_complete_level_major_tree(self):
        for active in range(1,513):
            width = 1 << (active-1).bit_length()
            nodes = [None]*1023
            for j in range(width): nodes[j]=(j,)
            level_start=0; level_length=width; next_start=width; additions=0
            while level_length>1:
                half=level_length//2
                for j in range(half):
                    left=level_start+2*j; right=left+1; at=next_start+j
                    self.assertLess(right,next_start)
                    self.assertLess(at,1023)
                    self.assertIsNone(nodes[at])
                    nodes[at]=nodes[left]+nodes[right]
                    additions+=1
                level_start=next_start;next_start+=half;level_length=half
            self.assertEqual(nodes[2*width-2],tuple(range(width)))
            self.assertEqual(additions,width-1)
            self.assertTrue(all(n is not None for n in nodes[:2*width-1]))
            self.assertTrue(all(n is None for n in nodes[2*width-1:]))

    def test_reset_precedes_validation_and_two_epoch_state_is_retained(self):
        start=PE.index('fn fmain() void')
        check=PE.index('const epoch: u32',start)
        reset=PE[start:check]
        for line in ('status[i] = 0;', 'products[i] = 0;', 'tree_nodes[i] = 0;', 'prefix[i] = 0;'):
            self.assertIn(line,reset)
        self.assertIn('calls > 2 or epoch != calls or epoch != last_epoch + 1',PE)
        self.assertIn('last_epoch = epoch;',PE)
        self.assertIn('status[6] += 1;',PE)
        self.assertIn('status[7] += 1;',PE)
        self.assertIn('status[8] += 1;',PE)
        self.assertIn('status[9] = 2 * width - 2;',PE)
        self.assertIn('prefix[entry + 1] = add_bits(prefix[entry], products[entry]);',PE)
        self.assertNotRegex(PE[start:], r'coefficient_bits\[[^\]]+\]\s*=(?!=)')
        self.assertNotRegex(PE[start:], r'q_bits\[[^\]]+\]\s*=(?!=)')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    args.output.mkdir();stream=io.StringIO()
    result=unittest.TextTestRunner(stream=stream,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(SourceContract))
    with (args.output/'tests.txt').open('x',encoding='utf8') as f:f.write(stream.getvalue())
    receipt=dict(status='PASS' if result.wasSuccessful() else 'FAIL',tests=result.testsRun,
        failures=len(result.failures),errors=len(result.errors),source_trajectories=0,compiler_calls=0,sdk_calls=0,
        all_active_counts_symbolically_checked=512,abi_u32_extents=ABI,
        exported_array_bytes=sum(ABI.values())*4,arithmetic_scratch_array_bytes=12,
        wall_seconds=time.perf_counter()-START_WALL,cpu_seconds=time.process_time()-START_CPU,
        scripts={n:hashlib.sha256((ROOT/'device'/n).read_bytes()).hexdigest() for n in ('pe_row_tree.csl','layout_halo.csl')},
        test_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    with (args.output/'result.json').open('x',encoding='utf8') as f:json.dump(receipt,f,indent=2)
    print(stream.getvalue());print(json.dumps(receipt,indent=2));raise SystemExit(0 if result.wasSuccessful() else 2)
