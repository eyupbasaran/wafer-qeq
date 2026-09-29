"""Synthetic inner-session tests and tiny arithmetic only; no real products."""
import ast
import importlib.util
from pathlib import Path
import sys
import unittest
import numpy as np
from scipy import sparse
import derive as d

HERE=Path(__file__).resolve().parent
import contract as c
import driver
import check_session
import audit

parent_test=(d.BASE/'test_driver.py').read_text()
parent_test=parent_test.replace('len(c.PLAN),26','len(c.PLAN),27').replace('),636000', '),736000')
parent_test=parent_test.replace("    return out\n", "    out['final_profile_words'][:,:,24]=255\n    for slot in range(8):out['final_profile_words'][:,:,3*slot]=slot*10\n    return out\n",1)
parent_test=parent_test.replace("self.assertEqual(proof['raw_wire_records'],26)","self.assertEqual(proof['raw_wire_records'],27)")
parent_test=parent_test.replace("'PASS_1D_READBACK_ONLY'","'PASS_NAIVE_HP_PROFILE_READBACK_ONLY'")
parent_test=parent_test[:parent_test.index("if __name__")]
scope={'__file__':str(HERE/'test_runtime.py'),'__name__':'inherited_profile_session_tests'}
exec(compile(parent_test,'inherited_profile_session_tests','exec'),scope)
InheritedTests=scope['Tests']

class ExtraTests(unittest.TestCase):
    def test_only_tiny_forward_association(self):
        h=sparse.csr_matrix(np.array([[2**25,1,-2**25],[1.1,1.2,1.3]],dtype='f4'))
        q=np.ones(3,dtype='f4')
        got=audit.forward_naive(h,q)
        self.assertEqual(float(got[0]),0.)
        want=np.float32(np.float32(np.float32(1.1)+np.float32(1.2))+np.float32(1.3))
        self.assertEqual(got[1].view('u4'),want.view('u4'))

    def test_unique_extra_rectangle(self):
        self.assertEqual(len(c.PLAN),27)
        rows=[r for r in c.PLAN if r['symbol']=='profile_words']
        self.assertEqual(len(rows),1);self.assertEqual(rows[0]['extent'],25)
        self.assertEqual(sum(r['extent']*r['width']*r['height']*4 for r in c.PLAN),736000)

    def test_generated_source_preserved(self):
        for n,raw in d.outputs().items():self.assertEqual((HERE/n).read_bytes(),raw)

if __name__=='__main__':unittest.main(verbosity=2)
