"""Fake APIs only. No PyMETIS import, source partition or numerical solve."""
from pathlib import Path
import argparse,contextlib,io,json,sys,unittest
from types import SimpleNamespace
from unittest.mock import patch
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
import partition_case as p
import partition_common as c

NAMES=['ptype','objtype','ctype','iptype','rtype','dbglvl','niter','ncuts','seed','no2hop','minconn','contig',
       'compress','ccorder','pfactor','nseps','ufactor','numbering','help','tpwgts','ncommon','nooutput','balance','gtype','ubvec']
class Options:
    outside=ValueError('index');inside=None;default=-1
    def __init__(self,**kw):
        object.__setattr__(self,'raw',[self.default]*40)
        for k,v in kw.items():setattr(self,k,v)
    def __getattr__(self,k):return self.raw[NAMES.index(k)]
    def __setattr__(self,k,v):self.raw[NAMES.index(k)]=v
    def _get(self,i):
        if i==10 and self.inside is not None:raise self.inside
        if i>=40:
            if self.outside is None:return -1
            raise self.outside
        return self.raw[i]
class DerivedRuntimeError(RuntimeError):pass
class Fake:
    version='2025.2.2';version_tuple=(2025,2,2)
    CSRAdjacency=staticmethod(lambda x,a:SimpleNamespace(adj_starts=x,adjacent=a))
    ObjType=SimpleNamespace(CUT=0,VOL=1)
    OptionKey=SimpleNamespace(**{k.upper():i for i,k in enumerate(NAMES)})
    def __init__(self,outside=ValueError('index'),inside=None,default=-1):
        self.Options=type('ControlledOptions',(Options,),dict(outside=outside,inside=inside,default=default))
        self.calls=0
    @staticmethod
    def zero_copy_dtype():return np.dtype('i8')
    def part_graph(self,nparts,adjacency=None,xadj=None,adjncy=None,*,vweights=None,eweights=None,tpwgts=None,
                   recursive=None,contiguous=None,options=None,warn_on_copies=False):
        self.calls+=1
        raise RuntimeError('synthetic METIS body error')

class Tests(unittest.TestCase):
    def test_value_error_probe_accepted(self):
        f=Fake();self.assertEqual(p.qualify_api(f)['default_raw_options'],[-1]*40);self.assertEqual(f.calls,0)
    def test_exact_runtime_error_probe_accepted(self):
        f=Fake(RuntimeError('Caught an unknown exception!'))
        self.assertEqual(p.qualify_api(f)['idx_bits'],64);self.assertEqual(f.calls,0)
    def test_other_runtime_errors_rejected(self):
        for text in ('Caught an unknown exception','Caught an unknown exception! ', 'other'):
            f=Fake(RuntimeError(text))
            with self.assertRaises(RuntimeError):p.qualify_api(f)
            self.assertEqual(f.calls,0)
    def test_runtime_subclass_rejected(self):
        f=Fake(DerivedRuntimeError('Caught an unknown exception!'))
        with self.assertRaises(DerivedRuntimeError):p.qualify_api(f)
        self.assertEqual(f.calls,0)
    def test_other_exception_classes_rejected(self):
        for error in (TypeError('index'),IndexError('index'),Exception('Caught an unknown exception!')):
            f=Fake(error)
            with self.assertRaises(type(error)):p.qualify_api(f)
            self.assertEqual(f.calls,0)
    def test_exact_runtime_error_inside_valid_range_rejected(self):
        f=Fake(inside=RuntimeError('Caught an unknown exception!'))
        with self.assertRaises(RuntimeError):p.qualify_api(f)
        self.assertEqual(f.calls,0)
    def test_value_error_inside_valid_range_rejected(self):
        f=Fake(inside=ValueError('index'))
        with self.assertRaises(ValueError):p.qualify_api(f)
        self.assertEqual(f.calls,0)
    def test_outside_return_is_rejected(self):
        f=Fake(outside=None)
        with self.assertRaisesRegex(ValueError,'array length'):p.qualify_api(f)
        self.assertEqual(f.calls,0)
    def test_changed_defaults_rejected(self):
        f=Fake(RuntimeError('Caught an unknown exception!'),default=0)
        with self.assertRaisesRegex(ValueError,'sentinel'):p.qualify_api(f)
        self.assertEqual(f.calls,0)
    def test_signature_and_version_remain_strict(self):
        f=Fake();f.version='2025.2.3'
        with self.assertRaisesRegex(ValueError,'version'):p.qualify_api(f)
        f=Fake();f.part_graph=lambda:None
        with self.assertRaisesRegex(ValueError,'API'):p.qualify_api(f)
    def test_preflight_failure_preserves_traceback_and_never_calls_metis(self):
        for i,source in enumerate((False,True)):
            f=Fake(RuntimeError('different runtime error'))
            out=OUT/(self._testMethodName+str(i))
            def verify(_):return f,dict(api=p.qualify_api(f))
            args=['partition_case.py','--software-manifest','unread.json','--output',str(out)]
            args+=['--manifest','unread-graph.json','--graph','unread.npz','--case-id',c.CASES[0]['case_id']] if source else ['--tiny-qualification']
            with patch.object(p,'verify_software',side_effect=verify),patch.object(p,'run_one') as run,patch.object(p,'load_graph') as graph,patch.object(sys,'argv',args),contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(p.main(),2)
            run.assert_not_called();graph.assert_not_called();self.assertEqual(f.calls,0)
            result=json.loads((out/'result.json').read_bytes())
            self.assertEqual(result['status'],'FAIL_PARTITION_PREFLIGHT');self.assertEqual(result['source_metis_calls'],0)
            self.assertIn('qualify_api',result['traceback']);self.assertIn('default._get(40)',result['traceback'])
            self.assertIn('RuntimeError: different runtime error',result['traceback'])
            self.assertFalse((out/'software-qualification.json').exists())
    def test_body_failure_has_traceback_and_no_retry(self):
        f=Fake();out=OUT/self._testMethodName
        r=p.run_one(f,c.tiny_graph(),c.CASES[0],2,out)
        self.assertEqual(f.calls,1);self.assertEqual(r['status'],'FAIL_PARTITION_CASE')
        self.assertIn('part_graph',r['traceback']);self.assertIn('synthetic METIS body error',r['traceback'])
        self.assertTrue(r['input_arrays_unchanged']);self.assertTrue(r['native_arrays_unchanged'])
    def test_v1_preserved_common_and_science_contract_identical(self):
        old=HERE.parent.parent/'standard_partition_screen_v1'
        self.assertEqual(c.sha(old/'partition_case.py'),'f39081d043176c8ad18cf2be1020e14d73d91854d29383b2d2a00b8cd7b28178')
        self.assertEqual(c.sha(old/'partition_common.py'),'8c958b0f5a54ed712da3893ee9a95a6f288183a3139e9403d07af5cf1ea771ea')
        self.assertEqual((old/'partition_common.py').read_bytes(),(HERE.parent/'partition_common.py').read_bytes())
        before=(old/'partition_case.py').read_text()
        after=(HERE.parent/'partition_case.py').read_text()
        expected=before.replace('sys,time,warnings','sys,time,traceback,warnings')
        expected=expected.replace("    except ValueError:pass\n    else:raise ValueError('Pinned METIS option array length')",
            "    except ValueError:pass\n    except RuntimeError as exc:\n        # The pinned wrapper.cpp Options.get throws an invalid_argument pointer.\n        # pybind11 reports that exact out-of-range probe as an unknown exception.\n        # Accept only this class/message here; all other calls remain strict.\n        if type(exc) is not RuntimeError or str(exc)!='Caught an unknown exception!':raise\n    else:raise ValueError('Pinned METIS option array length')")
        expected=expected.replace("        result['error']=repr(exc)\n","        result['error']=repr(exc)\n        result['traceback']=traceback.format_exc()\n")
        self.assertEqual(after,expected)

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,required=True);args=parser.parse_args()
    OUT=args.output;OUT.mkdir()
    files=[Path(__file__),HERE.parent/'partition_case.py',HERE.parent/'partition_common.py']
    before={str(f.resolve()):c.sha(f) for f in files}
    stream=io.StringIO();result=unittest.TextTestRunner(stream=stream,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests))
    assert before=={str(f.resolve()):c.sha(f) for f in files}
    with (OUT/'tests.txt').open('x') as f:f.write(stream.getvalue())
    c.write_json(OUT/'result.json',dict(status='PASS' if result.wasSuccessful() else 'FAIL',tests=result.testsRun,
        failures=len(result.failures),errors=len(result.errors),source_hashes=before,
        actual_metis_imports=0,actual_metis_calls=0,source_solver_calls=0))
    print(stream.getvalue());raise SystemExit(0 if result.wasSuccessful() else 1)
