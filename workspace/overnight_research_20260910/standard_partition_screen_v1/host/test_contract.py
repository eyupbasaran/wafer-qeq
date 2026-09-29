"""Small synthetic arrays and a fake METIS API only; no real partition calls."""
from pathlib import Path
import argparse,importlib.util,io,json,sys,unittest
from types import SimpleNamespace
import numpy as np
from scipy import sparse
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE.parent))
import partition_common as c
import partition_case as p
from build_graph import from_matrix

NAMES=['ptype','objtype','ctype','iptype','rtype','dbglvl','niter','ncuts','seed','no2hop','minconn','contig',
       'compress','ccorder','pfactor','nseps','ufactor','numbering','help','tpwgts','ncommon','nooutput','balance','gtype','ubvec']
class Options:
    def __init__(self,**kw):
        object.__setattr__(self,'raw',[-1]*40)
        for k,v in kw.items():setattr(self,k,v)
    def __getattr__(self,name):return self.raw[NAMES.index(name)]
    def __setattr__(self,name,value):self.raw[NAMES.index(name)]=value
    def _get(self,i):
        if i<0 or i>=40:raise ValueError('index')
        return self.raw[i]
class Adj:
    def __init__(self,x,a):self.adj_starts=x;self.adjacent=a
class Fake:
    version='2025.2.2';version_tuple=(2025,2,2);Options=Options;CSRAdjacency=Adj
    ObjType=SimpleNamespace(CUT=0,VOL=1)
    OptionKey=SimpleNamespace(**{k.upper():i for i,k in enumerate(NAMES)})
    def __init__(self):self.calls=[];self.labels=np.array([0,0,0,1,1,1],dtype=np.int64);self.fault=None
    @staticmethod
    def zero_copy_dtype():return np.dtype('i8')
    def part_graph(self,nparts,adjacency=None,xadj=None,adjncy=None,*,vweights=None,eweights=None,tpwgts=None,
                   recursive=None,contiguous=None,options=None,warn_on_copies=False):
        assert nparts==2 and xadj is None and adjncy is None
        assert recursive is False and contiguous is None and tpwgts is None and warn_on_copies is True
        assert adjacency.adj_starts.dtype==np.dtype('i8') and np.all(vweights==1)
        self.calls.append(dict(options=list(options.raw),weighted=eweights is not None))
        if self.fault=='exception':raise RuntimeError('synthetic C failure')
        cut=0;volume=0
        for row in range(6):
            foreign=set()
            for j in range(adjacency.adj_starts[row],adjacency.adj_starts[row+1]):
                col=adjacency.adjacent[j]
                if self.labels[row]!=self.labels[col]:
                    foreign.add(int(self.labels[col]));cut+=1 if eweights is None else int(eweights[j])
            volume+=len(foreign)
        objective=volume if options.objtype==1 else cut//2
        if self.fault=='objective':objective+=1
        if self.fault=='mutate':adjacency.adjacent[0]=5
        labels=self.labels.astype('f8') if self.fault=='float_labels' else self.labels.copy()
        return SimpleNamespace(edge_cuts=objective,vertex_part=labels)

class Tests(unittest.TestCase):
    def path(self,suffix=''):
        return OUT/(self._testMethodName+suffix)
    def test_small_dense_reference_of_weights(self):
        dense=np.diag(np.array([3,5,7,11,13,17.],dtype=np.float64))
        for i,j,val in [(0,1,.5),(1,2,-.25),(0,3,.125),(3,4,.9),(4,5,.2),(2,5,-.33)]:dense[i,j]=dense[j,i]=val
        graph,summary,q=from_matrix(sparse.csr_matrix(dense),2)
        upper={(i,j):abs(dense[i,j])/np.sqrt(dense[i,i]*dense[j,j]) for i in range(6) for j in range(i+1,6) if dense[i,j]}
        peak=max(upper.values());expected={pair:1+int(np.floor(1023*value/peak)) for pair,value in upper.items()}
        for i in range(6):
            cols=graph['adjncy'][graph['xadj'][i]:graph['xadj'][i+1]]
            self.assertEqual(cols.tolist(),[j for j in range(6) if j!=i and dense[i,j]])
            for k,j in enumerate(cols):self.assertEqual(graph['eweights_strength'][graph['xadj'][i]+k],expected[tuple(sorted((i,int(j))))])
        self.assertEqual(summary['undirected_edges'],6)
    def test_asymmetric_and_nondiagnonal_positive_source_rejected(self):
        for matrix in (np.array([[2.,1.],[0.,2.]]),np.array([[0.,1.],[1.,2.]])):
            with self.assertRaises(ValueError):from_matrix(sparse.csr_matrix(matrix),2)
    def test_graph_mutations_rejected(self):
        for key,idx,val in [('adjncy',0,0),('adjncy',0,6),('xadj',2,-1),('eweights_strength',0,0),('eweights_strength',0,3),('vsize',0,2),('vweights',0,2)]:
            g=c.tiny_graph();g[key][idx]=val
            with self.assertRaises(ValueError):c.validate_graph(g,2)
        g=c.tiny_graph();g['adjncy']=g['adjncy'].astype('i4')
        with self.assertRaises(ValueError):c.validate_graph(g,2)
        g=c.tiny_graph();g['xadj'][1]=g['xadj'][0]
        with self.assertRaises(ValueError):c.validate_graph(g,2)
    def test_cut_volume_independent_known_values(self):
        g=c.tiny_graph();m=c.partition_metrics(g,np.array([0,0,0,1,1,1]),2)
        self.assertEqual((m['unweighted_cut'],m['strength_weighted_cut'],m['unit_volume'],m['aggregate_unique_halo']),(2,2,3,3))
        self.assertEqual(m['status'],'CARDINALITY_ELIGIBLE')
        m=c.partition_metrics(g,np.array([0,0,0,0,1,1]),2)
        self.assertEqual((m['unweighted_cut'],m['strength_weighted_cut'],m['unit_volume']),(2,14,3))
        self.assertEqual(m['status'],'CARDINALITY_INELIGIBLE')
    def test_bad_label_shapes_types_ranges(self):
        for a in (np.zeros(6),np.zeros(6,dtype=bool),np.zeros(5,dtype=int),np.array([-1,0,0,1,1,1]),np.array([0,0,0,1,1,2])):
            with self.assertRaises(ValueError):c.partition_metrics(c.tiny_graph(),a,2)
    def test_api_identity_and_native_dtype(self):
        f=Fake();q=p.qualify_api(f);self.assertEqual(q['idx_bits'],64)
        f.version='other'
        with self.assertRaises(ValueError):p.qualify_api(f)
        f=Fake();f.zero_copy_dtype=lambda:np.dtype('u8')
        with self.assertRaises(ValueError):p.qualify_api(f)
    def test_exact_six_cases_and_complete_raw_options(self):
        f=Fake();g=c.tiny_graph()
        for i,case in enumerate(c.CASES):
            result=p.run_one(f,g,case,2,self.path(str(i)))
            self.assertEqual(result['status'],'PASS_PARTITION_CASE');self.assertTrue(result['objective_match'])
            self.assertEqual(result['metis_calls'],1)
            intent=json.loads((self.path(str(i))/'intent.json').read_bytes())
            self.assertEqual(len(intent['options']['raw_options']),40)
            self.assertEqual(intent['options']['requested'],dict(c.OPTIONS,seed=case['seed'],objtype=1 if case['objective']=='VOL' else 0))
        self.assertEqual(len(f.calls),6)
        self.assertEqual([z['weighted'] for z in f.calls],[False,False,False,False,True,True])
    def test_cardinality_preserved_without_repair(self):
        f=Fake();f.labels=np.array([0,0,0,0,1,1],dtype=np.int64)
        r=p.run_one(f,c.tiny_graph(),c.CASES[0],2,self.path())
        self.assertEqual(r['status'],'CARDINALITY_INELIGIBLE');self.assertEqual(len(f.calls),1)
        with np.load(self.path()/'original_labels.npz') as z:self.assertTrue(np.array_equal(z['labels'],f.labels))
    def test_objective_mismatch_preserved_failure_no_retry(self):
        f=Fake();f.fault='objective';r=p.run_one(f,c.tiny_graph(),c.CASES[2],2,self.path())
        self.assertEqual(r['status'],'FAIL_PARTITION_CASE');self.assertFalse(r['objective_match']);self.assertEqual(len(f.calls),1)
        self.assertTrue((self.path()/'original_labels.npz').is_file())
    def test_mutation_detected_and_no_retry(self):
        f=Fake();f.fault='mutate';r=p.run_one(f,c.tiny_graph(),c.CASES[0],2,self.path())
        self.assertEqual(r['status'],'FAIL_PARTITION_CASE');self.assertFalse(r['native_arrays_unchanged']);self.assertEqual(len(f.calls),1)
    def test_exception_preserved_no_retry(self):
        f=Fake();f.fault='exception';r=p.run_one(f,c.tiny_graph(),c.CASES[0],2,self.path())
        self.assertEqual(r['status'],'FAIL_PARTITION_CASE');self.assertEqual(len(f.calls),1)
        self.assertIn('synthetic C failure',r['error'])
    def test_noninteger_return_is_not_rounded(self):
        f=Fake();f.fault='float_labels';r=p.run_one(f,c.tiny_graph(),c.CASES[0],2,self.path())
        self.assertEqual(r['status'],'FAIL_PARTITION_CASE')
        with np.load(self.path()/'original_labels.npz') as z:self.assertEqual(z['labels'].dtype,np.dtype('f8'))
    def test_exclusive_output_prevents_second_call(self):
        f=Fake();self.path().mkdir()
        with self.assertRaises(FileExistsError):p.run_one(f,c.tiny_graph(),c.CASES[0],2,self.path())
        self.assertEqual(f.calls,[])
    def test_unlisted_seed_rejected_before_call(self):
        f=Fake();case=dict(c.CASES[0],seed=99)
        with self.assertRaises(ValueError):p.run_one(f,c.tiny_graph(),case,2,self.path())
        self.assertEqual(f.calls,[])
    def test_serialized_bundle_checksums_and_arrays(self):
        out=self.path();out.mkdir();g=c.tiny_graph()
        c.write_npz(out/'graph.npz',**g)
        manifest=dict(schema='standard-partition-graph-v1',status='PASS_OFFLINE_GRAPH_PREPARATION',parts=2,
            graph_file='graph.npz',graph_sha256=c.sha(out/'graph.npz'),graph_bytes=(out/'graph.npz').stat().st_size,
            arrays={k:dict(shape=list(a.shape),dtype=a.dtype.str,bytes=a.nbytes,sha256=c.array_sha(a)) for k,a in g.items()},
            graph_summary=c.validate_graph(g,2))
        c.write_json(out/'manifest.json',manifest)
        _,loaded=c.load_graph(out/'manifest.json',out/'graph.npz',c.sha(out/'manifest.json'),source=False)
        for key in g:self.assertTrue(np.array_equal(g[key],loaded[key]))
        with self.assertRaises(ValueError):c.load_graph(out/'manifest.json',out/'graph.npz','0'*64,source=False)
        manifest['arrays']['adjncy']['sha256']='0'*64
        c.write_json(out/'corrupt-manifest.json',manifest)
        with self.assertRaises(ValueError):c.load_graph(out/'corrupt-manifest.json',out/'graph.npz',source=False)

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,required=True);args=parser.parse_args()
    OUT=args.output;OUT.mkdir()
    files=[HERE/'test_contract.py',HERE/'build_graph.py',HERE.parent/'partition_common.py',HERE.parent/'partition_case.py']
    before={p.name:c.sha(p) for p in files};stream=io.StringIO()
    result=unittest.TextTestRunner(stream=stream,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests))
    assert before=={p.name:c.sha(p) for p in files}
    with (OUT/'tests.txt').open('x') as f:f.write(stream.getvalue())
    c.write_json(OUT/'result.json',dict(status='PASS' if result.wasSuccessful() else 'FAIL',tests=result.testsRun,
        failures=len(result.failures),errors=len(result.errors),source_hashes=before,actual_metis_calls=0,actual_source_solver_calls=0))
    print(stream.getvalue());raise SystemExit(0 if result.wasSuccessful() else 1)
