"""Independent local numerical, status and source-plan checks; no SDK."""
from fractions import Fraction
import importlib.util
import json
from pathlib import Path
import sys
import unittest
import numpy as np

HERE=Path(__file__).resolve().parent
BASE=HERE.parent
def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m);return m
c=module('contract',BASE/'contract.py')
a=module('independent_reviewed_sdk_numerics',BASE/'audit.py')
e=module('independent_source_plan',BASE.parent/'sdk_bridge_elf_audit_v1/audit.py')


class Review(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixture=BASE.parent/'sdk_bridge_fixture_v1/fixture-v1'
        cls.inputs,cls.matrix,cls.manifest=c.load_inputs(cls.fixture,e.MATRIX)
        cls.oracle=a.load_oracle(cls.fixture,cls.manifest)

    def test_01_exact_fp32_decoder_independent(self):
        words=np.random.default_rng(91).integers(0,2**32,size=2048,dtype='u4')
        words=np.concatenate([words,np.asarray([0,0x80000000,0x00800000,0x7f7fffff],dtype='u4')])
        for word in words:
            exp=(int(word)>>23)&255;frac=int(word)&0x7fffff
            if exp==255 or (exp==0 and frac):
                with self.assertRaises(ValueError):a.fraction_word(word)
            else:
                exact=Fraction.from_float(float(np.asarray([word],dtype='<u4').view('<f4')[0]))
                self.assertEqual(a.fraction_word(word),exact)

    def test_02_both_vectors_original_to_sdk_output_quality(self):
        o=self.oracle
        original=o['reference64'].astype('<f4').view('<u4')
        seed=original[o['seed_new_to_old']]
        output=np.concatenate([seed[:,ep].reshape(25,40,3) for ep in range(2)],axis=2)
        result=a.numerical(output,self.inputs,o)
        self.assertTrue(result['all6000_exact_gamma117_accepted'])
        self.assertFalse(result['bitwise_Neumaier_equivalence_claimed'])
        with self.assertRaises(ValueError):a.numerical(np.zeros_like(output),self.inputs,o)
        # The frozen quality bound is deliberately preserved. These nearby
        # checkpoint vectors are not a separated-vector reset experiment.
        swapped=np.concatenate([output[:,:,3:],output[:,:,:3]],axis=2)
        swap=a.numerical(swapped,self.inputs,o)
        self.assertTrue(swap['all6000_exact_gamma117_accepted'])
        input_delta=max(abs(a.fraction_word(row[0])-a.fraction_word(row[1])) for row in o['effective_original_bits'])
        exact=[]
        for row in range(3000):
            pair=[]
            for ep in range(2):
                grid=int(o['product_grid_exponents'][row,ep])
                factor=Fraction(1<<grid) if grid>=0 else Fraction(1,1<<-grid)
                pair.append(int(o['exact_sum_numerators'][row,ep])*factor)
            exact.append(abs(pair[0]-pair[1]))
        output_delta=max(exact)
        print(json.dumps(dict(independent_mutation='swap_epoch_outputs',accepted=True,
            numerical_epoch_identity_proven=False,max_error_over_bound=swap['max_error_over_bound'],
            max_absolute_error=swap['max_absolute_error'],
            exact_input_linf_distance=str(input_delta),input_linf_distance=float(input_delta),
            exact_output_linf_distance=str(output_delta),output_linf_distance=float(output_delta))))
        for ep in range(2):
            bad=output.copy();bad[13,21,3*ep+1]=0x7f7fffff
            with self.assertRaises(ValueError):a.numerical(bad,self.inputs,o)

    def test_03_independent_source_phase_counts_and_histories(self):
        parent=e.read(e.PARENT/'initializer-manifest.json')
        plan=e.source_plan(e.CANDIDATE/'source',parent)['plan']
        self.assertEqual([sum(r['send_phase']==p for r in plan) for p in range(3)],[496,496,4])
        self.assertEqual([sum(r['receive_phase']==p for r in plan) for p in range(3)],[496,496,4])
        dynamic=c.expected_dynamic(self.inputs)
        self.assertEqual(2+2*(1+1+3+1),14)  # BOOT/SETUP + two READY/INIT/phase/DONE groups.
        owned=self.inputs['input_bits'].reshape(1000,6)
        for row in plan:
            owner,y,x=row['owner'],row['y'],row['x'];source=row['source_owner']
            for ep in range(2):
                packet=dynamic['transpose_received_history'][y,x,4*ep:4*ep+4]
                if row['local_copy']:
                    np.testing.assert_array_equal(packet,[0xdeadbeef]*4)
                else:
                    self.assertEqual(int(packet[0]),((ep+1)<<16)|(3<<10)|source)
                    np.testing.assert_array_equal(packet[1:],owned[source,3*ep:3*ep+3])
                np.testing.assert_array_equal(dynamic['row_history_bits'][y,x,3*ep:3*ep+3],owned[owner,3*ep:3*ep+3])
                np.testing.assert_array_equal(dynamic['x_history_bits'][y,x,3*ep:3*ep+3],owned[source,3*ep:3*ep+3])
            self.assertEqual(int(dynamic['bridge_status'][y,x,18]),14)
            np.testing.assert_array_equal(dynamic['bridge_lifecycle'][y,x],[1,2,2,0])

    def test_04_actual_matrix_supports_conservative_depth(self):
        # Matrix proof already establishes single unique (row,column) positions.
        # Verify each packed row uses no more than the 75 local columns.
        maximum=0
        for y,x in np.ndindex(25,40):
            nz=int(self.matrix['input_local_nnz'][y,x,0])
            count=np.bincount(self.matrix['input_mat_rows_buf'][y,x,:nz].astype('i8'),minlength=120)
            maximum=max(maximum,int(count.max()))
            self.assertLessEqual(int(count.max()),75)
        self.assertLessEqual(1+maximum+1+40,117)
        self.assertEqual(1+75+1+40,117)
        self.assertGreaterEqual(int(self.oracle['product_grid_exponents'].min()),-126)
        self.assertTrue(self.manifest['strict_enlarged_absolute_sum_below_max_finite'])


if __name__=='__main__':unittest.main(verbosity=2)
