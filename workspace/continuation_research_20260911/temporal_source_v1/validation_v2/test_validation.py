"""Tiny synthetic/source tests only; never open real temporal frame files."""
import os
for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[key] = '1'
import ast
import copy
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import numpy as np
from scipy import sparse
import qualify_window as q
import source_history as h
from source_state import State
import sparse_validation as sv

HERE = Path(__file__).resolve().parent
WORK = HERE.parents[2]
OLD = WORK/'continuation_research_20260910/r1_1000_qeq_v1'


def fixture(step=997):
    ids = np.array([1,2], dtype=np.int64)
    types = np.array([1,2], dtype=np.int64)
    pre = np.array([[1,2,3,4],[5,6,7,8]], dtype=np.float64)
    sf, tf = np.array([-.5,-1.]), np.array([-.5,-.5])
    charge = np.array([.25,-.25])
    history = h.History(step, '1', ids.copy(), pre.copy(), -pre.copy(),
        np.column_stack((sf,pre[:,:3])), np.column_stack((tf,-pre[:,:3])))
    s0 = 4*(pre[:,0]+pre[:,2])-(6*pre[:,1]+pre[:,3])
    t0 = -pre[:,2]+3*(-pre[:,0]+pre[:,1])
    state = State(step, ((0.,31.0430456),)*3,
        {1:(1,1.,1.,1.,.25,0.,0.,0.),2:(2,15.,1.,1.,-.25,0.,0.,0.)})
    parameters = {'O':dict(chi=1.,eta_effective=2.,gamma=1.0898),
                  'H':dict(chi=2.,eta_effective=2.,gamma=.8203)}
    matrix, cv, pairs, _ = q.reconstruct_state(state,parameters,lambda:None)
    meta = dict(sv.EXACT_META, timestep=str(step), fix_id='1',box_origin='0 0 0',
        cell_a='31.0430456 0 0',cell_b='0 31.0430456 0',cell_c='0 0 31.0430456',
        periodic='1 1 1',triclinic='0',cutoff_lower='0',cutoff_upper='10',
        solver_tolerance='1e-6',max_iterations='400',history_depth='4',
        matvecs_s='3',matvecs_t='2',n_atoms='2',n_offdiag_entries='0')
    values = np.column_stack((cv['chi'],cv['diagonal'],cv['gamma'],cv['positions'],
        cv['b_s'],cv['source_b_t'],s0,t0,sf,tf,charge))
    frame = sv.Frame(meta,ids,types,values,cv['cell'],cv['origin'],np.ones(3,dtype=np.int64),
        pairs['edge_rows'].copy(),pairs['displacements'].copy(),pairs['values'].copy(),0,0)
    return frame,history,state,matrix,cv,pairs


def evaluate_fixture(f):
    frame,history,state,matrix,cv,pairs = f
    return sv.evaluate(frame,matrix,q.dump_from_state(state),q.dump_from_state(state),matrix,cv,pairs,
        byte_identical=True,history=history,state=state,expected_step=state.timestep)


class Tests(unittest.TestCase):
    def test_exact_dependencies_and_numerical_source_reversal(self):
        q.source_pins()
        self.assertEqual((HERE/'kernel.py').read_bytes(),(OLD/'reconstruction/kernel.py').read_bytes())
        for name in ('kernel.py','source_history.py','source_state.py','audit_source.py'):
            self.assertEqual((HERE/name).read_bytes(),(HERE.parent/'validation'/name).read_bytes())
        old = ast.parse((OLD/'validation/sparse_validation.py').read_text())
        new = ast.parse((HERE/'sparse_validation.py').read_text())
        oldf = {n.name:n for n in old.body if isinstance(n,(ast.FunctionDef,ast.ClassDef))}
        newf = {n.name:n for n in new.body if isinstance(n,(ast.FunctionDef,ast.ClassDef))}
        for name,node in newf.items():
            if name not in ('evaluate','zero_storage_equivalence'):
                self.assertEqual(ast.dump(node),ast.dump(oldf[name]),name)
        self.assertEqual(set(newf)-set(oldf), {'zero_storage_equivalence'})
        restored = copy.deepcopy(newf['evaluate']); restored.args = copy.deepcopy(oldf['evaluate'].args)
        def gate_name(n):
            if isinstance(n,ast.Expr) and isinstance(n.value,ast.Call) and isinstance(n.value.func,ast.Name) and n.value.func.id=='gate':
                return n.value.args[0].value
        oldg = {gate_name(n):n for n in oldf['evaluate'].body if gate_name(n)}
        body = []
        for n in restored.body:
            if isinstance(n,ast.Assign) and (any(isinstance(t,ast.Name) and t.id=='history_result' for t in n.targets)
                    or any(isinstance(x,ast.Name) and x.id=='history_result' for x in ast.walk(n.value))):
                continue
            if isinstance(n,ast.Assign) and (any(isinstance(t,ast.Name) and t.id=='pattern' for t in n.targets)
                    or any(isinstance(x,ast.Name) and x.id=='pattern' for x in ast.walk(n.value))):
                continue
            replacement = {'temporal_timestep_alignment':'timestep_zero',
                           'genuine_history_predictors':'fresh_zero_predictors',
                           'candidate_zero_storage_equivalent':'candidate_exact_pattern'}.get(gate_name(n))
            body.append(copy.deepcopy(oldg[replacement]) if replacement else n)
        restored.body = body
        self.assertEqual(ast.dump(restored),ast.dump(oldf['evaluate']))
        self.assertNotIn('main',newf)

    def test_driver_reversal_only_new_library_pin(self):
        old = (HERE.parent/'validation/qualify_window.py').read_text()
        new = (HERE/'qualify_window.py').read_text()
        self.assertEqual(new.replace(q.SOURCE_PINS['sparse_validation.py'],
            '58c7f8ba68f3c1174dfc204c5412eb25c9ae016fd1c7433ac89713ab6bec520c'), old)

    def test_support_equivalence_both_zero_orientations_and_exact(self):
        frame,*_ = fixture()
        frame.edge_rows = np.array([[0,1]],dtype=np.int64)
        frame.edge_displacements = np.array([[10.,0.,0.]])
        for a,b in ((0.,1e-14),(1e-14,0.),(0.,0.),(1.,1.)):
            frame.edge_values=np.array([a])
            pairs=dict(values=np.array([b]))
            left=q.kernel.assemble(2,frame.edge_rows,frame.edge_values,np.full(2,2.))
            right=q.kernel.assemble(2,frame.edge_rows,pairs['values'],np.full(2,2.))
            before=(left.copy(),right.copy())
            result=sv.zero_storage_equivalence(frame,left,right,pairs)
            self.assertTrue(result['equivalent'])
            self.assertEqual(result['exact_pattern'],(a==0.)==(b==0.))
            self.assertEqual(result['observed_csr_support_mismatch_entries'],0 if (a==0.)==(b==0.) else 2)
            for actual,original in zip((left,right),before):
                np.testing.assert_array_equal(actual.indptr,original.indptr)
                np.testing.assert_array_equal(actual.indices,original.indices)
                np.testing.assert_array_equal(actual.data,original.data)

    def test_support_equivalence_rejects_unexplained_or_excess_disagreements(self):
        frame,*_ = fixture()
        frame.edge_rows=np.array([[0,1]],dtype=np.int64)
        frame.edge_values=np.array([1e-14])
        pairs=dict(values=np.array([1e-14]))
        left=q.kernel.assemble(2,frame.edge_rows,frame.edge_values,np.full(2,2.))
        right=sparse.diags(np.full(2,2.),format='csr')
        self.assertFalse(sv.zero_storage_equivalence(frame,left,right,pairs)['equivalent'])
        frame.edge_values=np.array([sv.MATRIX_ATOL*2]);pairs['values']=np.array([0.])
        left=q.kernel.assemble(2,frame.edge_rows,frame.edge_values,np.full(2,2.))
        self.assertFalse(sv.zero_storage_equivalence(frame,left,right,pairs)['equivalent'])
        frame.edge_values=np.array([1e-14]);left=q.kernel.assemble(2,frame.edge_rows,frame.edge_values,np.full(2,2.))
        for corrupted in (sparse.csr_matrix([[0.,0.],[0.,2.]]),
                          sparse.csr_matrix([[2.,2e-14],[0.,2.]])):
            self.assertFalse(sv.zero_storage_equivalence(frame,left,corrupted,pairs)['equivalent'])
        # Correct support XOR alone is insufficient if CSR stores a changed raw value.
        altered=left.copy();altered.data[altered.indices!=np.repeat(np.arange(2),np.diff(altered.indptr))]*=2
        result=sv.zero_storage_equivalence(frame,altered,right,pairs)
        self.assertTrue(result['support_difference_exactly_explained'])
        self.assertFalse(result['mismatching_raw_coefficients_preserved_in_csr'])
        self.assertFalse(result['equivalent'])

    def test_support_gate_cannot_bypass_omitted_zero_raw_pair(self):
        frame,hist,state,matrix,cv,pairs=fixture()
        pairs['edge_rows']=np.array([[0,1]],dtype=np.int64)
        pairs['atom_id_pairs']=np.array([[1,2]],dtype=np.int64)
        pairs['displacements']=np.array([[10.,0.,0.]])
        pairs['values']=np.zeros(1)
        with patch.object(sv,'zero_storage_equivalence',side_effect=AssertionError('must not reach support check')):
            result=sv.evaluate(frame,matrix,q.dump_from_state(state),q.dump_from_state(state),matrix,cv,pairs,
                byte_identical=True,history=hist,state=state,expected_step=997)
        self.assertFalse(result['gates']['complete_raw_pair_count'])
        self.assertFalse(result['matrix_numerical_match_attempted'])

    def test_nonzero_history_keeps_all_numerical_gates(self):
        f = fixture(); result = evaluate_fixture(f)
        self.assertTrue(np.count_nonzero(f[0].values[:,8:10]))
        self.assertEqual(set(result['failed_gates']),{'water3000_atom_count','water_composition'})
        self.assertEqual(result['completed_validator_H_applications'],5)
        self.assertEqual(result['metrics']['residual_s']['source_preconditioned_relative'],0.)
        self.assertTrue(result['gates']['genuine_history_predictors'])
        for mutate in (lambda a:a[1].s_pre.__setitem__((0,0),10.),
                       lambda a:a[0].metadata.__setitem__('timestep','996'),
                       lambda a:a[1].t_post.__setitem__((0,0),1.),
                       lambda a:a[0].metadata.__setitem__('matvecs_t','400')):
            f = fixture(); mutate(f)
            with self.assertRaises(ValueError): evaluate_fixture(f)

    def test_complete_zero_raw_inventory_before_csr(self):
        f,*_ = fixture()
        f.edge_rows=np.array([[0,1]],dtype=np.int64)
        f.edge_displacements=np.array([[10.,0.,0.]])
        f.edge_values=np.zeros(1)
        pairs=dict(edge_rows=f.edge_rows.copy(),atom_id_pairs=f.ids[f.edge_rows],
                   displacements=f.edge_displacements.copy(),values=f.edge_values.copy())
        self.assertTrue(all(sv.compare_raw_inventory(f,pairs)[0].values()))
        g=copy.deepcopy(f);g.edge_values=np.empty(0);g.edge_rows=np.empty((0,2),dtype=np.int64)
        g.edge_displacements=np.empty((0,3))
        self.assertFalse(sv.compare_raw_inventory(g,pairs)[0]['complete_raw_pair_count'])
        g=copy.deepcopy(f);g.edge_values[0]=1e-7
        self.assertFalse(sv.compare_raw_inventory(g,pairs)[0]['complete_raw_pair_values'])
        g=copy.deepcopy(f);g.edge_displacements[0,0]+=1e-6
        self.assertFalse(sv.compare_raw_inventory(g,pairs)[0]['complete_raw_pair_displacements'])

    def test_reconstruct_periodic_pairs_and_cutoff(self):
        x=np.array([[1.,1.,1.],[11.,1.,1.],[30.,1.,1.]])
        H,p,wrapped,m=q.kernel.reconstruct(x,np.zeros(3),np.full(3,31.),np.full(3,2.),np.ones(3))
        self.assertEqual(m['pairs_examined'],3)
        np.testing.assert_array_equal(p['edge_rows'],[[0,1],[0,2]])
        np.testing.assert_array_equal(p['displacements'],[[10.,0.,0.],[-2.,0.,0.]])
        self.assertEqual(p['distance_squared'][0],100.)
        self.assertTrue(np.isfinite(H.data).all())
        f=fixture(); bad=copy.deepcopy(f[2]); bad.atoms[1]=(3,*bad.atoms[1][1:])
        with self.assertRaises(ValueError): q.reconstruct_state(bad,{},lambda:None)

    def test_full_parser_and_finite_edge_gate(self):
        frame,*_=fixture()
        def render(f):
            return '\n'.join(['WAFERQEQ_QEQ_SYSTEM 1',*[k+' '+v for k,v in f.metadata.items()],sv.ATOM_HEADER,
                *[f'{tag} {typ} '+' '.join(format(x,'.17g') for x in vals)
                  for tag,typ,vals in zip(f.ids,f.types,f.values)],sv.EDGE_HEADER,'end'])+'\n'
        with tempfile.TemporaryDirectory(dir=HERE) as td:
            p=Path(td)/'tiny.wqeq';text=render(frame);p.write_text(text,encoding='ascii')
            parsed=sv.parse_export(p);np.testing.assert_array_equal(parsed.values,frame.values)
            for bad in (text.replace('n_atoms 2','n_atoms 3'),text.replace('end\n',''),
                        text.replace('1 1 1 2','1 1 nan 2'),text+'extra\n'):
                p.write_text(bad,encoding='ascii')
                with self.assertRaises(ValueError): sv.parse_export(p)

    def test_resource_guards_and_no_clobber(self):
        for kwargs in (dict(wall=lambda:540.),dict(cpu=lambda:540.),
                       dict(rss=lambda:q.RSS_CAP+1),dict(size=lambda p:q.OUTPUT_CAP+1)):
            base=dict(wall=lambda:0.,cpu=lambda:0.,rss=lambda:0,size=lambda p:0,origin=0.);base.update(kwargs)
            with self.assertRaises(TimeoutError):q.Guard(HERE,540,**base).check()
        for limit in (0.,float('nan'),541.):
            with self.assertRaises(ValueError):q.Guard(HERE,limit)
        with tempfile.TemporaryDirectory(dir=HERE) as td:
            p=Path(td)/'x.json';q.save(p,{'x':1})
            with self.assertRaises(FileExistsError):q.save(p,{'x':2})
            self.assertNotIn(b'\r',p.read_bytes())

    def test_lineage_pass_identity_and_complete_scope(self):
        with tempfile.TemporaryDirectory(dir=HERE) as td:
            p=Path(td)/'lineage.json'
            result=dict(status='PASS_TEMPORAL_HISTORY_AND_OBSERVABLE_PREFIX',history_frames=20,history_transitions=19,
                frames=[dict(timestep=s) for s in q.STEPS],bindings=dict(root=td),
                scripts={k:q.SOURCE_PINS[k] for k in ('audit_source.py','source_history.py','source_state.py')},
                scope=dict(offdiagonal_inventory_checked=False,source_true_residual_checked=False))
            q.save(p,result);q.bind_lineage(p,q.sha(p),Path(td))
            with self.assertRaises(ValueError):q.bind_lineage(p,'0'*64,Path(td))
            for change in (lambda x:x.update(status='FAIL'),lambda x:x.update(history_frames=19),
                           lambda x:x['frames'].pop(),lambda x:x['scripts'].update({'source_history.py':'0'*64})):
                bad=copy.deepcopy(result);change(bad);p.write_text(json.dumps(bad))
                with self.assertRaises(ValueError):q.bind_lineage(p,q.sha(p),Path(td))

    def test_saved_sparse_output_roundtrip_and_postcheck(self):
        f,hist,_,matrix,_,_=fixture()
        with tempfile.TemporaryDirectory(dir=HERE) as td:
            root=Path(td);folder=root/'frame-997';folder.mkdir()
            files=q.write_frame_outputs(folder,f,matrix,hist)
            self.assertEqual(set(files),{'source_hessian_csr.npz','source_vectors.npz'})
            self.assertEqual((sparse.load_npz(folder/'source_hessian_csr.npz')-matrix).nnz,0)
            with np.load(folder/'source_vectors.npz',allow_pickle=False) as z:
                np.testing.assert_array_equal(z['raw_atom_values'],f.values)
                np.testing.assert_array_equal(z['s_history_before'],hist.s_pre)
            q.save(folder/'validation.json',dict(status='PASS_SOURCE_FRAME',outputs=files))
            summary=[dict(timestep=997,validation_sha256=q.sha(folder/'validation.json'))]
            guard=type('Guard',(),{'check':lambda self:None})()
            q.verify_saved_outputs(root,summary,guard)
            with (folder/'source_vectors.npz').open('ab') as stream:stream.write(b'bad')
            with self.assertRaises(ValueError):q.verify_saved_outputs(root,summary,guard)


if __name__=='__main__':
    unittest.main()
