"""Synthetic3-atom pilot only; no actual input/state reads or source runs."""
import time
START=time.perf_counter()
import argparse,json
from pathlib import Path
import unittest
import pilot_state as ps


def fixture():
    data='toy\n3 atoms\n2 atom types\n0 30 xlo xhi\n0 30 ylo yhi\n0 30 zlo zhi\n\nAtoms # charge\n\n3 2 0 3 4 5 -1 0 0\n1 1 0 1 2 3 0 0 0\n2 2 0 2 3 4 1 0 0\n'
    frames=[]
    for step in (0,100):
        rows=['ITEM: TIMESTEP',str(step),'ITEM: NUMBER OF ATOMS','3','ITEM: BOX BOUNDS pp pp pp','0 30','0 30','0 30','ITEM: ATOMS '+' '.join(ps.FIELDS)]
        for tag,typ in ((1,1),(2,2),(3,2)):
            x=tag+30 if step==0 else tag+31 # Later positions can be outside box.
            rows.append(f'{tag} {typ} {x} {tag+1} {tag+2} {0.1*tag} 0.01 -0.02 0.03')
        frames.extend(rows)
    dump='\n'.join(frames)+'\n'
    rows=['WARNING: Changed valency_val to valency_boc for X (src/REAXFF/reaxff_ffield.cpp:315)',' '.join(ps.THERMO)]
    for step in range(0,101,10):rows.append(f'{step} 3 {300+step} {-100+step} 2 {step-98} 780 1 27000')
    rows.append('Loop time of 0.125 on 1 procs for 100 steps with 3 atoms')
    log='\n'.join(rows)+'\n'
    return data,dump,log,log,''


class Tests(unittest.TestCase):
    def checked(self,values):return ps.evaluate_texts(*values,n=3,composition={1:1,2:2})

    def test_complete_and_trends_not_energy_conservation(self):
        r=self.checked(fixture())
        self.assertEqual((r['frames'],r['thermo_records'],r['completed_steps']),(2,11,100))
        self.assertEqual(r['initial_periodic_position_max_abs'],0.)
        self.assertEqual(r['trends']['TotEng']['delta'],100.)
        self.assertFalse(r['energy_conservation_gate']);self.assertFalse(r['equilibrium_claim'])

    def test_bad_or_missing_capture(self):
        original=fixture()
        mutations=[
            (1,original[1].replace('ITEM: TIMESTEP\n100','ITEM: TIMESTEP\n99')),
            (1,original[1]+original[1]),(1,original[1].replace('ITEM: ATOMS id type','ITEM: ATOMS type id',1)),
            (1,original[1].replace('0.01 -0.02 0.03','nan -0.02 0.03',1)),
            (1,original[1].replace('1 1 31 2 3','1 1 31.1 2 3',1)),
            (1,original[1].replace('2 2 32 3 4','2 1 32 3 4',1)),
            (1,original[1].replace('0 30\n0 30\n0 30','0 31\n0 30\n0 30',1)),
            (2,original[2].replace('50 3 350','50 2 350')),
            (2,original[2].replace('0 3 300 -100 2','0 3 0 -100 2')),
            (2,original[2].replace('0 3 300 -100 2','0 3 300 -100 0')),
            (2,original[2].replace('for 100 steps','for 99 steps')),
            (2,original[2].replace('Loop time','110 3 410 10 2 12 780 1 27000\nLoop time')),
            (2,original[2].replace('40 3 340 -60 2 -58 780 1 27000\n','')),
            (4,'unexpected stderr'),
        ]
        for i,value in mutations:
            a=list(original);a[i]=value
            with self.assertRaises((ValueError,IndexError)):self.checked(a)

    def test_no_pressure_or_total_energy_positive_gate(self):
        a=list(fixture());a[2]=a[2].replace(' 780 ',' -1000 ');a[3]=a[2]
        self.assertEqual(self.checked(a)['trends']['Press']['last'],-1000.)

    def test_warnings_errors_and_log_disagreement(self):
        for extra in ('WARNING: Fix qeq/reaxff CG convergence failed after400 iterations',
                      'WARNING: Lost atoms', 'ERROR on proc 0: H matrix size exceeded',
                      'WARNING: Changed valency_val to valency_boc for C'):
            a=list(fixture());a[2]=extra+'\n'+a[2];a[3]=a[2]
            with self.assertRaises(ValueError):self.checked(a)
        a=list(fixture());a[3]=a[3].replace(' 780 ',' 781 ')
        with self.assertRaises(ValueError):self.checked(a)

    def test_input_order_images_and_duplicate_tag(self):
        a=list(fixture());self.checked(a)
        a[0]=a[0].replace('2 2 0 2 3 4','1 2 0 2 3 4')
        with self.assertRaises(ValueError):self.checked(a)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args();a.output.mkdir()
    r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests))
    result=dict(status='PASS' if r.wasSuccessful() else 'FAIL',tests=r.testsRun,failures=len(r.failures),errors=len(r.errors),
        synthetic_atoms=3,synthetic_state_frames=2,synthetic_thermo_records=11,actual_source_reads=0,source_runs=0,
        active_wall_seconds=time.perf_counter()-START,whole_process_cpu_seconds=time.process_time())
    with (a.output/'result.json').open('x') as f:json.dump(result,f,indent=2)
    print(json.dumps(result));raise SystemExit(0 if r.wasSuccessful() else 2)
