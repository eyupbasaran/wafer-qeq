"""Small synthetic custody/prefix negative controls; no source reads/solves."""
import time
START=time.perf_counter()
import copy,json
from pathlib import Path
import unittest
import numpy as np
import audit_actual as audit


class Tests(unittest.TestCase):
    def test_clean_child_and_uncertain_termination(self):
        good=dict(accepted=True,termination_ambiguous=False,returncode=0,allowance_seconds=30.,process_cpu_seconds=1.)
        audit.completed_child(good)
        for key,value in [('accepted',False),('termination_ambiguous',True),('returncode',2),
                          ('allowance_seconds',31.),('process_cpu_seconds',31.),('error','bad'),('kill_error','bad')]:
            bad=dict(good);bad[key]=value
            with self.assertRaises(AssertionError):audit.completed_child(bad)

    def test_prefix_uses_all_saved_precheckpoint_fields(self):
        a={k:np.zeros((17,3),dtype=np.float32) for k in ('step_q_before','step_Hp','step_q_after')}
        a.update(initial_r=np.zeros((1,3),dtype=np.float32),denominator=np.asarray(1,dtype=np.float32),d=np.asarray(1,dtype=np.float32))
        for k in ('checkpoint_q_before','checkpoint_r_before','checkpoint_q_after'):a[k]=np.zeros((1,3),dtype=np.float32)
        b=copy.deepcopy(a);self.assertEqual(audit.prefix_check(a,b)['completed_update_prefix'],16)
        for k in ('step_Hp','checkpoint_q_after','initial_r'):
            bad=copy.deepcopy(a);bad[k].flat[0]=1
            with self.assertRaises(AssertionError):audit.prefix_check(bad,b)
        bad=copy.deepcopy(a);bad['step_q_before']=bad['step_q_before'][:15]
        with self.assertRaises(AssertionError):audit.prefix_check(bad,b)


if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args();a.output.mkdir()
    r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests))
    result=dict(status='PASS' if r.wasSuccessful() else 'FAIL',tests=r.testsRun,source_reads=0,source_solves=0,
                whole_process_cpu_seconds=time.process_time(),wall_seconds=time.perf_counter()-START)
    with (a.output/'result.json').open('x') as f:json.dump(result,f,indent=2)
    print(json.dumps(result));raise SystemExit(0 if r.wasSuccessful() else 2)

