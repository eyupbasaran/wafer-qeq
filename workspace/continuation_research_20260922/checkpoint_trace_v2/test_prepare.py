import json
import unittest
import prepare as p


class TraceV2Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files=p.derive();cls.selected=p.derive(True)
        cls.parent=p.tree(p.V1/'candidate-full-v1')

    def test_guard_reversible(self):
        m=json.loads(self.files['manifest.json']);edit=m['trace_v1_lineage']['guard_edit']
        raw=self.files['source/hypersparse_spmv/pe.csl']
        self.assertEqual(raw.count(edit['new'].encode()),1)
        self.assertEqual(raw.replace(edit['new'].encode(),edit['old'].encode(),1),self.parent['source/hypersparse_spmv/pe.csl'])

    def test_only_logger_guard_changes(self):
        excluded={'manifest.json','source/source-manifest.json'}
        self.assertEqual({k for k,v in self.files.items() if k not in excluded and v!=self.parent[k]},
                         {'source/hypersparse_spmv/pe.csl'})

    def test_logging_callsites_in_compute_block(self):
        raw=self.files['source/hypersparse_spmv/pe.csl'].decode()
        block=raw[raw.index('fn compute_block()'):raw.index('fn begin_west_receive()')]
        self.assertEqual(raw.count('qtr_carry(1);'),1)
        self.assertEqual(raw.count('qtr_carry(2);'),1)
        self.assertIn('qtr_carry(1);',block);self.assertIn('qtr_carry(2);',block)
        self.assertEqual(raw.count('compute_block();'),2)
        west=raw[raw.index('task rx_west_task()'):raw.index('// tx tasks')]
        self.assertTrue(west.index('if (h_mode == 1)')<west.index('compute_block();')<west.index('if (rx_west_count < 1)'))
        carry=raw[raw.index('fn begin_carry()'):raw.index('fn compute_block()')]
        self.assertIn('hq_phase != HQ_Q_READY',carry)
        self.assertIn('compute_block();',carry)

    def test_selected_preserves_trace_bytes(self):
        for name in ('source/kernel.csl','source/hypersparse_spmv/pe.csl','solver_math.csl'):
            self.assertEqual(self.files[name],self.selected[name])
        m=json.loads(self.selected['manifest.json'])
        self.assertEqual(m['selected_owners'],[0,49,51,621,775,1249,1450,1499])
        self.assertTrue(m['stub_grid_must_never_run'])

    def test_abi_budget_and_no_claim(self):
        m=json.loads(self.files['manifest.json']);prior=json.loads(self.parent['manifest.json'])
        self.assertEqual(m['abi'],prior['abi']);self.assertEqual(m['reserve_bytes'],1024)
        self.assertEqual(m['static_limit_bytes'],48128);self.assertEqual(m['trace'],prior['trace'])
        self.assertEqual(m['schema'],p.SCHEMA);self.assertFalse(m['performance_claimed'])
        self.assertFalse(m['numerical_qualification']);self.assertEqual(m['producer'],p.ident(p.Path(p.__file__).read_bytes()))

    def test_closed_inventory(self):
        for files in (self.files,self.selected):
            m=json.loads(files['manifest.json'])
            self.assertEqual(m['files'],{k:p.ident(v) for k,v in files.items() if k!='manifest.json'})


if __name__=='__main__':unittest.main(verbosity=2)
