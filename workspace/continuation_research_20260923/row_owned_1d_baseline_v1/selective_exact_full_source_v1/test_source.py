"""Toy arithmetic and source-preservation tests; no CSL execution or scientific solve."""
import hashlib
import importlib.util
from pathlib import Path
import sys
import unittest
sys.dont_write_bytecode=True
import numpy as np
from scipy.sparse import csr_matrix
import derive as d

MODEL=d.HERE.parent/'fullrow_solver_screen_v1/model.py'
MODEL_SHA='9d7afb5a1767edc926b191d091df96dffde499dc7475bb201db6313e55ef179b'
raw=MODEL.read_bytes()
if hashlib.sha256(raw).hexdigest()!=MODEL_SHA:raise ValueError('Pinned forward FP32 row model')
spec=importlib.util.spec_from_file_location('selective_toy_fullrow',MODEL)
M=importlib.util.module_from_spec(spec);exec(compile(raw,str(MODEL),'exec'),M.__dict__)


def toy_dispatch(h,q,*,snapshot,live,pending,epoch=1,pilot_epoch=1,operator_epoch=1,
                 physical=0,active=True,armed=False,gather=True):
    """Source predicate witness, not an execution model of CSL or the runtime."""
    if (not active or armed or not gather or physical!=0 or epoch!=pilot_epoch or
        operator_epoch!=epoch or snapshot>1 or live!=snapshot or pending!=snapshot):
        raise ValueError('Purpose or lifecycle mismatch before row arithmetic')
    result,counts=M.modeled_spmv(h,q,('naive','neumaier')[snapshot])
    return result,dict(rows=len(counts),terms=int(counts.sum()))


class SelectivePreview(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parent,old,new,cls.layout,cls.diff=d.derive()
        cls.old=old.decode();cls.new=new.decode()

    def test_parent_layout_and_only_additive_preview(self):
        self.assertEqual(self.layout,(d.PARENT/'layout.csl').read_bytes())
        self.assertEqual(hashlib.sha256(self.old.encode()).hexdigest(),d.KERNEL_SHA)
        self.assertFalse((d.HERE/'candidate-v1').exists())
        self.assertEqual(self.parent['changed_source_files'],['kernel.csl'])

    def test_exact_gather_and_entire_resident_math_unchanged(self):
        begin='// EXACT-COPY-GATHER-PROTOTYPE-BEGIN';end='// EXACT-COPY-GATHER-PROTOTYPE-END'
        self.assertEqual(self.old.split(begin,1)[1].split(end,1)[0],self.new.split(begin,1)[1].split(end,1)[0])
        self.assertEqual(self.old.split(d.MATH_MARKER,1)[1].replace(d.OLD_COMMENT,d.NEW_COMMENT),
                         self.new.split(d.MATH_MARKER,1)[1])
        self.assertEqual(self.old.count(d.OLD_COMMENT),1)
        self.assertEqual(self.new.count(d.NEW_COMMENT),1)

    def test_numeric_helpers_validation_timing_collectives_unchanged(self):
        for name in ('error','regular','checked','fp_add','fp_sub','fp_mul','abs',
                     'validate_input_matrix','finish_gather','begin_done','before_root_broadcast',
                     'external_completion','barrier_done'):
            self.assertEqual(d.function(self.old,name),d.function(self.new,name),name)
        self.assertEqual(self.old.count('timestamp.'),self.new.count('timestamp.'))
        self.assertEqual(self.old.count('sys_mod.unblock_cmd_stream();'),self.new.count('sys_mod.unblock_cmd_stream();'))
        self.assertEqual(self.old.split('const reduce_mod =',1)[1].split('fn start_operator()',1)[0],
                         self.new.split('const reduce_mod =',1)[1].split('fn start_operator()',1)[0])

    def test_neumaier_body_exact_and_naive_single_counts(self):
        old=d.function(self.old,'complete_rows')
        new=d.function(self.new,'complete_rows_neumaier').replace('fn complete_rows_neumaier()','fn complete_rows()')
        self.assertEqual(old,new)
        naive=d.function(self.new,'complete_rows_naive')
        self.assertIn('const product: f32 = fp_mul(csr_values[k], global_q[csr_columns[k]]);\n            sum = fp_add(sum, product);',naive)
        self.assertIn('output_bits[r] = @bitcast(u32, sum);',naive)
        for body in (new,naive):
            self.assertEqual(body.count('status[10] += 1;'),1)
            self.assertEqual(body.count('status[9] += 1;'),1)
        self.assertNotIn('correction',naive)
        dispatch=d.function(self.new,'complete_rows')
        self.assertNotIn('+=',dispatch)
        self.assertEqual(dispatch.count('complete_rows_naive();'),1)
        self.assertEqual(dispatch.count('complete_rows_neumaier();'),1)

    def test_source_predicate_and_single_entry_snapshot(self):
        entry=d.function(self.new,'start_operator')
        self.assertEqual(entry.count('operator_logical_mode = pilot_status[22];'),1)
        self.assertLess(entry.index('operator_logical_mode ='),entry.index('validate_input_matrix();'))
        self.assertEqual(self.new.count('var operator_logical_mode: u32 = 2;'),1)
        self.assertIn('pilot_status[21] != operator_logical_mode',entry)
        self.assertIn('pilot_status[3] != run_config[0]',entry)
        dispatch=d.function(self.new,'complete_rows')
        for condition in ('!active','pilot_armed','phase != GATHER','run_config[1] != 0',
                          'run_config[0] != pilot_status[3]','operator_lifecycle[0] != run_config[0]',
                          'operator_logical_mode > 1','pilot_status[22] != operator_logical_mode',
                          'pilot_status[21] != operator_logical_mode'):
            self.assertIn(condition,dispatch)
        self.assertIn('{ error(); return; }',dispatch)

    def test_toy_cancellation_mixed_calls_and_reset_census(self):
        h=csr_matrix(np.tile(np.array([2**25,1,-2**25],np.float32),(3,1)))
        q=np.ones(3,np.float32)
        for epoch,mode in enumerate((0,1,0),1):
            result,counts=toy_dispatch(h,q,snapshot=mode,live=mode,pending=mode,
                                      epoch=epoch,pilot_epoch=epoch,operator_epoch=epoch)
            np.testing.assert_array_equal(result,np.full(3,mode,np.float32))
            self.assertEqual(result.dtype,np.dtype('float32'))
            self.assertEqual(counts,dict(rows=3,terms=9))

    def test_toy_rejects_mismatched_dispatch_before_model_call(self):
        base=dict(snapshot=0,live=0,pending=0)
        changes=({'snapshot':2,'live':2,'pending':2},{'live':1},{'pending':1},
                 {'physical':1},{'pilot_epoch':2},{'operator_epoch':2},
                 {'active':False},{'armed':True},{'gather':False})
        for change in changes:
            with self.subTest(change=change),self.assertRaisesRegex(ValueError,'before row arithmetic'):
                toy_dispatch(None,None,**(base|change))

    def test_separately_rounded_nonexact_products_not_fma(self):
        a=np.float32(1+2**-23);b=np.float32(1-2**-23)
        h=csr_matrix(np.tile(np.array([-1,a,0],np.float32),(3,1)));q=np.array([1,b,1],np.float32)
        # Exact product differs from 1, but its FP32 rounding is 1 before adding -1.
        self.assertNotEqual(float(a)*float(b),1.0)
        for arm in ('naive','neumaier'):
            result,counts=M.modeled_spmv(h,q,arm)
            np.testing.assert_array_equal(result,np.zeros(3,np.float32))
            np.testing.assert_array_equal(counts,np.full(3,2,np.int32))
        self.assertNotEqual(np.float32(float(a)*float(b)-1.0),np.float32(0))

    def test_future_review_identity_and_honest_scope_if_present(self):
        target=d.HERE/'review-v1'
        if target.exists():
            import json
            manifest=json.loads((target/'manifest.json').read_bytes())
            for name,pin in manifest['files'].items():self.assertEqual(d.identity((target/name).read_bytes()),pin)
            for key in ('complete_candidate_frozen','compiled_fit_proven','native_execution',
                        'native_accuracy_qualified','performance_claimed','full_solver_qualified'):
                self.assertIs(manifest[key],False)
        self.assertNotIn('8545a2e1082f9ab8a90f1ccefc04c35736e9a0a111d167f2b528e4d7fa406b60',self.new)
        self.assertNotIn('91f299b230956943cda304be160f6c5a0ffda9986e9d772410aa09e43147d5aa',self.new)


if __name__=='__main__':unittest.main(verbosity=2)
