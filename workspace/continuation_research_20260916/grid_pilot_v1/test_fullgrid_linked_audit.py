"""Synthetic full-coverage/source-lineage tests; no actual ELF inspection."""
import copy
import importlib.util
from pathlib import Path
import unittest

SPEC=importlib.util.spec_from_file_location('grid_full_audit',Path(__file__).with_name('fullgrid_linked_audit.py'))
M=importlib.util.module_from_spec(SPEC);SPEC.loader.exec_module(M)


class FullTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.helper=M.load_selected()

    def layout_fixture(self):
        old=(b'@set_tile_code("kernel.csl");\n'*7+b'@set_tile_code("stub.csl");\n'*1493)
        new=old.replace(b'"stub.csl"',b'"kernel.csl"')
        sources={'kernel.csl':{'sha256':'same'},'matrix/pe_0000.csl':{'sha256':'matrix'},
                 'layout.csl':{'sha256':'old'},'source-manifest.json':{'sha256':'old-manifest'},'stub.csl':{'sha256':'stub'}}
        full={k:v for k,v in sources.items() if k!='stub.csl'}
        full['layout.csl']={'sha256':'new'};full['source-manifest.json']={'sha256':'new-manifest'}
        return sources,full,old,new

    def test_only_kernel_literal_changes_allowed(self):
        args=self.layout_fixture();proof=M.check_source_relation(*args)
        self.assertEqual(proof['full_kernel_assignments'],1500)
        bad=list(args);bad[3]+=b'// extra edit\n'
        with self.assertRaisesRegex(ValueError,'only at 1493'):
            M.check_source_relation(*bad)

    def test_changed_computational_source_rejected(self):
        old,new,a,b=self.layout_fixture();new['kernel.csl']={'sha256':'changed'}
        with self.assertRaisesRegex(ValueError,'computational'):
            M.check_source_relation(old,new,a,b)

    def test_retained_stub_source_rejected(self):
        old,new,a,b=self.layout_fixture();new['stub.csl']=old['stub.csl']
        with self.assertRaisesRegex(ValueError,'Stub module removed'):
            M.check_source_relation(old,new,a,b)

    def rows(self):
        return [dict(owner=i,static_end=46864+(i%5),static_headroom=49152-46864-(i%5),reserve_pass=True)
                for i in range(1500)]

    def predecessor(self):
        return dict(images=[dict(owner=i,static_end=46000) for i in M.SELECTED_OWNERS])

    def test_exact_full_coverage_and_context_deltas(self):
        result=M.summarize(self.helper,self.rows(),self.predecessor())
        self.assertEqual(result['status'],'PASS_FULLGRID1500_LINKED_STATIC_ONLY')
        self.assertTrue(result['full_grid_static_layout_proven'])
        self.assertFalse(result['full_grid_fit_proven'])
        self.assertEqual(len(result['selected_counterpart_deltas']),7)
        self.assertFalse(result['selected_counterpart_deltas'][0]['binary_identity_required'])

    def test_missing_duplicate_or_out_of_range_owner_rejected(self):
        a=self.rows()[:-1];b=self.rows();b[-1]=copy.deepcopy(b[0]);c=self.rows();c[-1]['owner']=1500
        for rows in (a,b,c):
            with self.assertRaisesRegex(ValueError,'distinct selected'):
                M.summarize(self.helper,rows,self.predecessor())

    def test_one_reserve_failure_fails_full_grid(self):
        rows=self.rows();rows[800].update(static_end=48129,static_headroom=1023,reserve_pass=False)
        result=M.summarize(self.helper,rows,self.predecessor())
        self.assertEqual(result['status'],'FAIL_FULLGRID1500_STATIC_RESERVE')
        self.assertFalse(result['full_grid_static_layout_proven'])


if __name__=='__main__':unittest.main(verbosity=2)
