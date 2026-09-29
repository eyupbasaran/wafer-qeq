import copy,json,unittest
from types import SimpleNamespace
import analyze_trial as a
import linked_audit as l
ROOT=a.HERE/'compile-v1/retrieved'
class Tests(unittest.TestCase):
    def test_actual_trace_source_lineage(self):
        proof=l.source_proof(ROOT,json.loads((ROOT/'package-manifest.json').read_text()))
        self.assertTrue(proof['exact_shared_engine_reverse'])
        self.assertEqual(proof['kernel']['sha256'],'356ffb93502da8d81b0f75c79613d6686e4314b383a61a63e208184aed75a87e')
        self.assertEqual(proof['reconstructed_parent_lineage']['kernel']['sha256'],'b048ee0a6b15eaf7e29b1f08919945f9de84ecf60618ea6cd2194ce7bdb7f1b7')
        self.assertFalse(proof['compiled_numerical_equivalence_proven'])
    def test_rehashed_package_source_change_rejected(self):
        for name in ('kernel.csl','hypersparse_spmv/pe.csl','matrix/pe_0519.csl'):
            with self.subTest(name=name):
                package=json.loads((ROOT/'package-manifest.json').read_text())
                package['files']['pilot/source/'+name]['sha256']='0'*64
                with self.assertRaises(ValueError):l.source_proof(ROOT,package)
    def test_no_stub_promotion(self):
        package=json.loads((ROOT/'package-manifest.json').read_text())
        package['files'].pop('pilot/source/stub.csl')
        with self.assertRaises(ValueError):l.source_proof(ROOT,package)
    def test_unchanged_static_limits_and_exports(self):
        s=l.module(a.a.RESIDENT/'outline_reduce_v1/linked_diagnostic.py','4bb373b264cf8a674712c4f4b82d56096f375b2fb8dc51f09dc0de113181f013','trace_test_static')
        self.assertEqual((s.LIMIT,s.RESERVED_ENDPOINT),(49152,48128))
        self.assertEqual(len(s.EXPORT_BACKINGS),7)
        with self.assertRaises(ValueError):s.summarize([],19,19)
    def test_raw_saving_sign_and_variant_binding(self):
        rows=lambda total:[dict(owner=owner,raw_allocated_section_bytes=total,
            category_bytes={'code':total},object_symbols=[]) for owner in (0,41,519,999)]
        sets={k:rows(v) for k,v in dict(original=60,inspect=55,ordinary=50,current=48).items()}
        result,comparisons=a.compare_sets(sets,SimpleNamespace(compare=lambda before,after:[]))
        for row in result:self.assertEqual(row['savings'],dict(original=12,inspect=7,ordinary=2))
        self.assertEqual(set(comparisons),{'original','inspect','ordinary'})
        sets['current'].pop()
        with self.assertRaises(ValueError):a.compare_sets(sets,SimpleNamespace(compare=lambda before,after:[]))
    def test_allocation_aliases_vs_distinct_ranges(self):
        row=dict(object_symbols=[dict(canonical_name='pilot_h_trace',section='.bss',section_index=1,
            section_offset=0,bytes=840,section_type=8,section_flags=3)]*2)
        self.assertEqual(sum(a.a.allocations(row).values()),1)
        row['object_symbols']=row['object_symbols']+[dict(row['object_symbols'][0],section_offset=840)]
        self.assertEqual(sum(a.a.allocations(row).values()),2)
    def test_protected_trace_and_ordinary_state(self):
        for name in ('pilot_h_trace','pilot_scalars','spmv_mod.x_north_buf','reduce_mod.scratch','native_status'):
            self.assertTrue(a.a.protected(name))
if __name__=='__main__':unittest.main(verbosity=2)
