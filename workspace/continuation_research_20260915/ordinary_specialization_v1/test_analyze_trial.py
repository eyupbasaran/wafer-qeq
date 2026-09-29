import unittest
import analyze_trial as a

def sym(name='pilot_h_trace', offset=0, size=840, index=3):
    return dict(canonical_name=name,section='.bss',section_index=index,section_offset=offset,
                bytes=size,section_type=8,section_flags=3)

class AccountingTests(unittest.TestCase):
    def test_exact_alias_deduplicated(self):
        self.assertEqual(sum(a.allocations(dict(object_symbols=[sym(),sym()])).values()),1)
    def test_distinct_same_named_objects_retained(self):
        self.assertEqual(sum(a.allocations(dict(object_symbols=[sym(),sym(offset=840)])).values()),2)
    def test_offset_only_relayout_is_same_shape(self):
        self.assertEqual(a.allocations(dict(object_symbols=[sym()])),a.allocations(dict(object_symbols=[sym(offset=1200)])))
    def test_section_index_relayout_is_same_shape(self):
        self.assertEqual(a.allocations(dict(object_symbols=[sym()])),a.allocations(dict(object_symbols=[sym(index=11)])))
    def test_resize_recorded_both_directions(self):
        old=a.allocations(dict(object_symbols=[sym()]));new=a.allocations(dict(object_symbols=[sym(size=420)]))
        self.assertEqual(a.counter_rows(old-new)[0]['bytes'],840)
        self.assertEqual(a.counter_rows(new-old)[0]['bytes'],420)
    def test_diagnostics_and_ordinary_buffers_protected(self):
        for name in ('pilot_h_trace','pilot_live','q_column_bits','native_status','q_ready_result',
                     'reduce_mod.alpha','spmv_mod.y_vals_east_buf','spmv_mod.x_north_buf0'):
            self.assertTrue(a.protected(name),name)
    def test_private_mode_state_enumerated_not_protected(self):
        for name in ('spmv_mod.h_mode','spmv_mod.arith_left','__dsr_lowmeminit__2'):
            self.assertFalse(a.protected(name),name)
    def test_unavailable_source_fails(self):
        with self.assertRaises(FileNotFoundError):a.load(a.HERE/'does-not-exist.py','missing')
    def test_actual_preserved_objects_have_trace(self):
        mem=a.load(a.RESIDENT/'memory_probe_v1/object_memory.py','test_raw',
                   'ca97bc101df4b9c7626c23bacc2258d0fc21eb94741b17b53e9183ffcbdcbfb9')
        rows=mem.inspect_set(sorted((a.RESIDENT/'outline_inspect_v1/compile-v1/retrieved/objects/pilot').glob('*.o')),
                             mem.manifest_index(mem.read_regular(mem.MANIFEST)))
        self.assertEqual([r['owner'] for r in rows],[0,41,519,999])
        for row in rows:
            self.assertEqual([v['bytes'] for v in a.counter_rows(a.allocations(row)) if v['name']=='pilot_h_trace'],[840])

if __name__=='__main__':unittest.main()
