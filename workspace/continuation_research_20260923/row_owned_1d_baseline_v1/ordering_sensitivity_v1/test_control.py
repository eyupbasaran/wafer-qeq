"""Toy ordering and source contracts; no production permutation freeze or solver run."""
import ast
import copy
import io
import json
from pathlib import Path
import unittest
from unittest import mock
import numpy as np
from scipy import sparse
import derive as d
import prepare as p
import run_case as rc


class Tests(unittest.TestCase):
    def test_exact_generated_runner_and_unchanged_adapter(self):
        for name in d.PINS:self.assertEqual((p.HERE/name).read_bytes(),d.source(name))
        self.assertEqual((p.HERE/'adapter.py').read_bytes(),(d.PARENT/'adapter.py').read_bytes())
        old=(d.PARENT/'run_case.py').read_text();new=(p.HERE/'run_case.py').read_text()
        start='    try:\n        import numpy as np';end='    except BaseException as exc:'
        self.assertEqual(old.split(start)[1].split(end)[0],new.split(start)[1].split(end)[0])

    def test_six_closed_case_ids_and_fixed_order(self):
        self.assertEqual([x['case_id'] for x in p.CASES],[
            'frame-998-'+order+'-'+label for order in ('identity','seed1') for label in ('ordinary','pairwise','neumaier')])
        plan=dict(cases=list(p.CASES))
        for case in p.CASES:self.assertEqual(rc.select_case(plan,case['case_id']),case)
        with self.assertRaises(ValueError):rc.select_case(plan,'frame-998-seed0-ordinary')
        with self.assertRaises(ValueError):rc.select_case(dict(cases=list(p.CASES)[::-1]),p.CASES[0]['case_id'])

    def test_identity_and_explicit_PCG64_seed1(self):
        a,ia=p.permutation(17,'identity');np.testing.assert_array_equal(a,np.arange(17))
        np.testing.assert_array_equal(ia,a)
        a,ia=p.permutation(17,'seed1')
        np.testing.assert_array_equal(a,np.random.Generator(np.random.PCG64(1)).permutation(17))
        self.assertFalse(np.array_equal(a,ia))
        np.testing.assert_array_equal(ia[a],np.arange(17));np.testing.assert_array_equal(a[ia],np.arange(17))
        self.assertEqual(a.dtype,np.int64)
        for label in ('seed0','seed2','unknown'):
            with self.assertRaises(ValueError):p.permutation(17,label)

    def test_nonselfinverse_CSR_and_nonuniform_vector_bit_roundtrip(self):
        n=17;rows=np.repeat(np.arange(n),3)
        cols=np.stack((np.arange(n),(np.arange(n)+3)%n,(np.arange(n)+8)%n),axis=1).reshape(-1)
        values=(np.arange(n*3,dtype='f4')/np.float32(8)-np.float32(4))
        values[4]=np.float32(-0.0)
        h=sparse.coo_matrix((values,(rows,cols)),shape=(n,n)).tocsr();h.sort_indices()
        q=np.arange(n,dtype='f4')*np.float32(.125)-np.float32(2);q[3]=np.float32(-0.0)
        vectors={'chi':q,'B':np.arange(n,dtype='f4')+np.float32(1.25),
            'w':np.arange(n,dtype='f4')*np.float32(.0625)+np.float32(.5)}
        for label in p.ORDERS:
            perm,inverse=p.permutation(n,label)
            selected=h[perm,:][:,perm].tocsr();selected.sort_indices()
            restored=selected[inverse,:][:,inverse].tocsr();restored.sort_indices()
            for attr in ('indices','indptr'):np.testing.assert_array_equal(getattr(restored,attr),getattr(h,attr))
            np.testing.assert_array_equal(restored.data.view('u4'),h.data.view('u4'))
            for name,value in vectors.items():
                np.testing.assert_array_equal(value[perm][inverse].view('u4'),value.view('u4'),err_msg=name)
            if label=='seed1':self.assertFalse(np.array_equal(vectors['chi'][perm][perm],vectors['chi']))

    def test_archive_deterministic_closed_inverse_ABI(self):
        for label in p.ORDERS:
            first,pins=p.permutation_payload(17,label);second,again=p.permutation_payload(17,label)
            self.assertEqual(first,second);self.assertEqual(pins,again)
            with np.load(io.BytesIO(first),allow_pickle=False) as archive:
                self.assertEqual(set(archive.files),{'new_to_old','old_to_new'})
                perm,inverse=p.permutation(17,label)
                np.testing.assert_array_equal(archive['new_to_old'],perm)
                np.testing.assert_array_equal(archive['old_to_new'],inverse)

    def test_no_global_random_stream_or_seed0_composition(self):
        old=np.random.get_state();p.permutation(11,'seed1');new=np.random.get_state()
        self.assertEqual(old[0],new[0]);np.testing.assert_array_equal(old[1],new[1]);self.assertEqual(old[2:],new[2:])
        text=(p.HERE/'prepare.py').read_text();node=next(n for n in ast.parse(text).body if isinstance(n,ast.FunctionDef) and n.name=='permutation')
        fn=ast.get_source_segment(text,node)
        self.assertNotIn('load(',fn);self.assertNotIn('seed0',fn)

    def test_actual_frame998_bindings_same_H_and_vectors_reference_separate(self):
        frame,audit,old=p.input_bindings()
        self.assertEqual(frame,old['frames']['998'])
        self.assertEqual(frame['frame'],998);self.assertEqual(frame['n'],3000)
        self.assertFalse(audit['solver_may_read'])
        self.assertEqual(set(audit['frames']),{'998'})
        self.assertEqual(set(audit['retained_seed0_case_results']),set(p.LABELS))
        runner=(p.HERE/'run_case.py').read_text()
        self.assertNotIn('audit-inputs',runner);self.assertNotIn('reference_vectors',runner)
        self.assertIn("plan['orderings'][case['ordering_label']]['inputs']",runner)
        self.assertIn("vectors={name:value[p].copy() for name,value in vectors.items()}",runner)

    def test_bounds_gates_zero_start_and_fresh_paths_preserved(self):
        source=(p.HERE/'run_case.py').read_text();batch=(p.HERE/'run_batch.py').read_text()
        for text in ("core.PERIOD==16",'core.MAXITER==200','np.float32(5e-7)',
            'core.ONLINE_TOL=np.float32(1e-6)',"plan['offline_eta']==plan['offline_charge_max']==1e-6",
            "plan['neutrality']==2**-24",'maxiter=200','state={};core=None',"output.mkdir(exist_ok=False)"):
            self.assertIn(text,source)
        for text in ('limit_seconds=720',"'--limit','120'",'max_scientific_attempts=6',
            "len(result['cases'])==6",'<=600',"out.mkdir(exist_ok=False)"):
            self.assertIn(text,batch)
        for name in ('plan.json','audit-inputs.json','permutations-v1','cases','batch-v1'):
            self.assertFalse((p.HERE/name).exists())

    def test_generated_archive_is_frozen_before_plan_no_implicit_prepare(self):
        source=(p.HERE/'prepare.py').read_text()
        body=source[source.index('def prepare():'):]
        self.assertLess(body.index("(HERE/'permutations-v1').mkdir()"),body.index("('plan.json',plan)"))
        self.assertIn("with (HERE/'permutations-v1'/(label+'.npz')).open('xb')",body)
        self.assertNotIn('prepare.prepare()', (p.HERE/'run_batch.py').read_text())


if __name__=='__main__':unittest.main(verbosity=2)
