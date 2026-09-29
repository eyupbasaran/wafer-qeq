"""Tiny corruption controls for the final saved-array audit entrypoint."""
import time
START=time.perf_counter()
import argparse
import ast
import copy
import json
from pathlib import Path
import unittest
import numpy as np
from independent_association import online
from audit_actual import verify_arrays,expected_counts,KEYS,sha


class Tests(unittest.TestCase):
    def fixture(self):
        h=np.array([1,2,-1,-2],dtype=np.float32);chi=-h;q=np.array([-1,1,-2,2],dtype=np.float32);den=np.asarray(1,dtype=np.float32)
        partial=np.column_stack([h,np.zeros_like(h)]);saved,_=online(h,chi,q,den)
        arrays=dict(q_after=q.copy(),block_partials=partial.copy(),**{'full_'+k:v.copy() for k,v in saved.items()},**{'blocked_'+k:v.copy() for k,v in saved.items()})
        return arrays,q,saved,partial,h,chi,den
    def test_complete_exact_arrays(self):self.assertTrue(verify_arrays(*self.fixture()))
    def test_wrong_data_with_selfconsistent_other_arrays_is_rejected(self):
        for name in ('q_after','block_partials','full_Hq32','full_eta32','blocked_Hq32','blocked_r_fresh32','blocked_eta32','blocked_xi32'):
            values=list(self.fixture());values[0][name].view(np.uint32).flat[0]^=1
            with self.assertRaises(AssertionError):verify_arrays(*values)
    def test_missing_extra_or_wider_array_rejected(self):
        for mutation in ('missing','extra','dtype'):
            values=list(self.fixture())
            if mutation=='missing':values[0].pop('blocked_eta32')
            elif mutation=='extra':values[0]['selected_better_q']=values[1]
            else:values[0]['q_after']=values[0]['q_after'].astype(np.float64)
            with self.assertRaises(AssertionError):verify_arrays(*values)
    def test_exact_H_count_grammar_and_no_producer_import(self):
        c=expected_counts(7,1259866,{'tree_additions':1533000},{'local_tree_additions':5,'global_tree_additions':189000})
        self.assertEqual((c['production_full_H_completed'],c['production_blocked_H_completed']),(7,7))
        self.assertEqual(c['local_block_products_completed'],280)
        self.assertEqual(c['full_active_products_completed'],8819062)
        source=Path(__file__).with_name('audit_actual.py').read_text()
        imports=[ast.unparse(n) for n in ast.walk(ast.parse(source)) if isinstance(n,(ast.Import,ast.ImportFrom))]
        self.assertFalse(any('evaluate' in n or 'core' in n or 'import model' in n for n in imports))


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args();a.output.mkdir()
    r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests))
    record=dict(status='PASS' if r.wasSuccessful() else 'FAIL',tests=r.testsRun,
        failures=[(str(t),v) for t,v in r.failures+r.errors],scope='Synthetic four-entry saved arrays only',
        active_wall_seconds=time.perf_counter()-START,whole_process_cpu_seconds=time.process_time(),
        scripts={q.name:sha(q) for q in [Path(__file__),Path(__file__).with_name('audit_actual.py'),Path(__file__).with_name('independent_association.py')]})
    with (a.output/'result.json').open('x',encoding='utf8') as f:json.dump(record,f,indent=2)
    print(json.dumps(record));return 0 if r.wasSuccessful() else 2

if __name__=='__main__':raise SystemExit(main())
