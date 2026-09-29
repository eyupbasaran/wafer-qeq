"""Closed19-read synthetic sessions; no actual products or SDK."""
import unittest
from pathlib import Path
import numpy as np
import derive as d
import contract as c
import audit
HERE=Path(__file__).resolve().parent
parent=HERE.parent/'exact_gather_runtime_tools_v1/test_driver.py'
s=parent.read_text()
s=s.replace('len(c.PLAN),26','len(c.PLAN),19').replace('),636000','),640000').replace('len(set(c.SAMPLES)),8','len(set(c.SAMPLES)),0')
s=s.replace("('final_global_q_19_12',(0,0,2999)),",'')
s=s.replace("    return out\n", "    out['final_profile_words'][:,:,24]=255\n    for slot in range(8):out['final_profile_words'][:,:,3*slot]=slot*10\n    return out\n",1)
s=s.replace("self.assertEqual(proof['raw_wire_records'],26)","self.assertEqual(proof['raw_wire_records'],19)")
s=s.replace("'PASS_1D_READBACK_ONLY'","'PASS_NAIVE_HP_PROFILE_READBACK_ONLY'")
s=s[:s.index("if __name__")];scope={'__file__':str(HERE/'test_runtime.py'),'__name__':'profile19_synthetic'}
exec(compile(s,'profile19_synthetic','exec'),scope);InheritedTests=scope['Tests']

class Extra(unittest.TestCase):
    def test_explicit_omission_and_unchanged_science_audit(self):
        self.assertEqual(len(c.PLAN),19)
        self.assertFalse(any(r['symbol']=='global_q' for r in c.PLAN))
        self.assertEqual(sum(r['width']*r['height']*r['extent']*4 for r in c.PLAN),640000)
        self.assertEqual((HERE/'audit.py').read_bytes(),d.original('audit.py'))
        self.assertEqual((HERE/'timestamps.py').read_bytes(),d.original('timestamps.py'))

    def test_derivative_identity(self):
        for n,raw in d.outputs().items():self.assertEqual((HERE/n).read_bytes(),raw)

if __name__=='__main__':unittest.main(verbosity=2)
