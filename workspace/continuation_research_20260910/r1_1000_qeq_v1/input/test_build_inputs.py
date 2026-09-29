"""Synthetic builder gates; no scientific process or operator construction."""
import argparse
import io
import json
import math
from pathlib import Path
import tempfile
import time
import types
import unittest
import build_inputs as b


ORIGINAL=b'''LAMMPS data file\n\n2 atoms\n2 atom types\n\n0 10 xlo xhi\n0 10 ylo yhi\n0 10 zlo zhi\n\nMasses\n\n1 15.9994\n2 1.008\n\nAtoms # charge\n\n2 2 0.4 1 2 3 1 0 0\n1 1 -0.4 2 3 4 0 0 0\n'''


def fixture():
    return types.SimpleNamespace(timestep=1000,bounds=((0.,10.),)*3,
        atoms={1:(1,-0.1,10.,20.2,-0.8,0.,0.,0.),2:(2,1.,2.,3.,0.8,0.,0.,0.)})


class Tests(unittest.TestCase):
    def test_wrap_edges_and_equivalence(self):
        for value,wanted in [(-0.1,9.9),(0,0),(10,0),(20.2,0.2),(-10,0)]:
            actual,image,error=b.wrap_coordinate(value,0,10)
            self.assertAlmostEqual(actual,wanted,places=13)
            self.assertLessEqual(error,2e-12)
            self.assertGreaterEqual(actual,0);self.assertLess(actual,10)
        for args in [(math.nan,0,10),(1,0,0),(math.inf,0,10)]:
            with self.assertRaises(ValueError):b.wrap_coordinate(*args)

    def test_sorted_ids_charge_images_and_original_header(self):
        state=fixture();atoms={1:(1,2,3,4),2:(2,1,2,3)}
        data,facts=b.data_from_state(ORIGINAL,state,state.bounds,atoms,n=2)
        body=data.decode().split('Atoms # charge\n\n')[1].splitlines()
        self.assertEqual([int(line.split()[0]) for line in body],[1,2])
        self.assertEqual([float(line.split()[2]) for line in body],[-.8,.8])
        self.assertTrue(all(line.split()[-3:]==['0','0','0'] for line in body))
        self.assertEqual(data.decode().split('Atoms # charge')[0],ORIGINAL.decode().split('Atoms # charge')[0])
        self.assertEqual(facts['shifted_atoms'],1);self.assertEqual(facts['shifted_coordinates'],3)
        self.assertEqual(facts['serialization_roundtrip_max_absolute_error'],0)

    def test_malformed_state_identity_and_cell(self):
        for change in ('step','atom','type','cell','nan'):
            state=fixture();atoms={1:(1,2,3,4),2:(2,1,2,3)}
            if change=='step':state.timestep=0
            elif change=='atom':state.atoms.pop(2)
            elif change=='type':state.atoms[1]=(2,*state.atoms[1][1:])
            elif change=='cell':state.bounds=((0.,11.),)*3
            else:state.atoms[1]=(1,math.nan,*state.atoms[1][2:])
            with self.assertRaises(ValueError,msg=change):b.data_from_state(ORIGINAL,state,((0.,10.),)*3,atoms,n=2)

    def test_matched_inputs_and_no_integrated_steps(self):
        original=(b.SOURCE/'in.water.qeq').read_bytes()
        self.assertEqual(b.sha(original),b.ORIGINAL['in.water.qeq'])
        stock,exporter=b.derive_inputs(original)
        self.assertEqual(exporter.replace(b'qeq/reaxff/export ',b'qeq/reaxff '),stock)
        self.assertEqual([line.split() for line in stock.decode().splitlines() if line.split()[:1]==['run']],[['run','0']])
        self.assertIn(b'velocity all create 300.0 4928459 rot yes dist gaussian',stock)
        self.assertIn(b'fix             2 all nvt temp 300 300 50.0',stock)
        self.assertIn(b'id type x y z q',stock)
        self.assertEqual(stock.count(b'%.17g'),4)

    def test_pinned_helper_rejects_truncated_and_duplicate_dump(self):
        helper=b.parser()
        good='ITEM: TIMESTEP\n1000\nITEM: NUMBER OF ATOMS\n2\nITEM: BOX BOUNDS pp pp pp\n0 10\n0 10\n0 10\nITEM: ATOMS id type x y z q vx vy vz\n1 1 0 0 0 -.8 0 0 0\n2 2 1 1 1 .8 0 0 0\n'
        self.assertEqual(len(helper.parse_states(good,n=2,steps=(1000,))[0].atoms),2)
        for bad in (good.rsplit('\n',2)[0],good.replace('2 2 1','1 2 1'),good.replace('2\nITEM: BOX','3\nITEM: BOX')):
            with self.assertRaises(ValueError):helper.parse_states(bad,n=2,steps=(1000,))

    def test_authentication_and_json_lf(self):
        with tempfile.TemporaryDirectory(dir=b.HERE) as d:
            p=Path(d)/'tiny';p.write_bytes(b'x')
            self.assertEqual(b.authenticated(p,b.sha(b'x')),b'x')
            with self.assertRaises(ValueError):b.authenticated(p,'0'*64)
        self.assertNotIn(b'\r\n',b.json_bytes({'x':1}))
        self.assertTrue(b.json_bytes({'x':1}).endswith(b'\n'))


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True);args=ap.parse_args()
    started=time.perf_counter();cpu=time.process_time();output=Path(args.output);output.mkdir()
    stream=io.StringIO();result=unittest.TextTestRunner(stream=stream,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests))
    receipt=dict(status='PASS' if result.wasSuccessful() else 'FAIL',groups=result.testsRun,
        active_wall_seconds=time.perf_counter()-started,cpu_seconds=time.process_time()-cpu,
        transcript=stream.getvalue(),builder_sha256=b.sha((b.HERE/'build_inputs.py').read_bytes()),
        scientific_processes=0,operator_evaluations=0)
    with (output/'result.json').open('xb') as f:f.write(b.json_bytes(receipt))
    print(json.dumps(receipt,indent=2));raise SystemExit(0 if result.wasSuccessful() else 2)
