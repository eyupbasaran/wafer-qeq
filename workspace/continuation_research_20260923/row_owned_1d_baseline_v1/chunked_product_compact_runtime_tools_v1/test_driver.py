"""Small synthetic SDK/session tests; never invokes SDK or scientific arithmetic."""
import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
import numpy as np
import contract as c
import driver as d
import check_session as s

HERE=Path(__file__).resolve().parent
QPATH=HERE.parents[1]/'parallel_checkpoint_screen_v1/numerics/fixture-v1/native-inputs.npz'
MATRIX=HERE.parent/'source_tools/candidate-v1/matrix-arrays.npz'

def fixtures():
    q=c.load_q(QPATH)
    raw=c.read(MATRIX,7000000);c.need(c.identity(raw)['sha256']==c.MATRIX_ARCHIVE_SHA,'Frozen test input matrix')
    a=c.arrays(raw,c.PREFIX,9000000)
    prefix=dict(csr_values=a['csr_values'][:,:16].copy().view('u4').reshape(25,40,16),
        csr_columns=a['csr_columns'][:,:16].copy().reshape(25,40,16),csr_rowptr=a['csr_rowptr'].reshape(25,40,4))
    return q,prefix

def capture(q,prefix):
    out={r['key']:np.zeros((r['height'],r['width'],r['extent']),dtype=r['kind']) for r in c.PLAN}
    for stage in ('initial','final'):
        for n in prefix:out[stage+'_'+n]=prefix[n].copy()
    for stage in ('prepared','final'):
        out[stage+'_input_bits']=q.copy();out[stage+'_run_config'][:,:,0]=1
    out['prepared_output_bits'][:]=c.POISON
    st=out['final_status'];st[:]=[1,1,0,5,1,0,1,1,1,3,0,1,0,0,3,1]
    st[:,:,10]=prefix['csr_rowptr'][:,:,3];st[24,39,12:14]=1
    for n,a in [('precheck_result',[1.,0.,0.]),('ready_result',[1000.,1000.,0.]),('done_result',[1000.,1000.,0.])]:
        out['final_'+n][:]=np.array(a,dtype='f4').view('u4')
    canon=q.ravel().copy();canon[(canon&np.uint32(0x7fffffff))==0]=0
    for x,y in c.SAMPLES:out['final_global_q_%02d_%02d'%(x,y)][:]=canon
    out['final_time_words'][24,39]=[100,0,0,300,0,0]
    return out

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.q,cls.prefix=fixtures()
    def setUp(self):self.a=capture(self.q,self.prefix)
    def test_plan_counts(self):
        self.assertEqual(len(c.PLAN),19);self.assertEqual(sum(r['width']*r['height']*r['extent']*4 for r in c.PLAN),552000)
        self.assertEqual(len(set(c.SAMPLES)),1)
    def test_protocol_scope(self):
        p=c.check_capture(self.a,self.q,self.prefix);self.assertEqual(p['root_interval_cycles'],200)
        self.assertFalse(p['complete_gather_verified']);self.assertFalse(p['matched_2d_performance_comparison_valid'])
    def test_each_protocol_fault_rejected(self):
        for key,index in [('initial_status',(0,0,0)),('prepared_input_bits',(1,2,1)),('prepared_run_config',(1,2,1)),
                          ('prepared_output_bits',(0,0,0)),('final_status',(24,39,10)),('final_csr_values',(2,3,3)),
                          ('final_global_q_39_24',(0,0,2999)),('final_done_result',(4,5,2)),('final_time_words',(0,0,0))]:
            with self.subTest(key=key):
                b={k:v.copy() for k,v in self.a.items()};b[key][index]^=1
                with self.assertRaises(ValueError):c.check_capture(b,self.q,self.prefix)
    def test_closed_capture_and_dtype(self):
        b=dict(self.a);b['extra']=np.zeros(1,dtype='u4')
        with self.assertRaises(ValueError):c.check_capture(b,self.q,self.prefix)
        b=dict(self.a);b['final_output_bits']=b['final_output_bits'].astype('u8')
        with self.assertRaises(ValueError):c.check_capture(b,self.q,self.prefix)
    def test_output_nonfinite_subnormal_poison(self):
        for value in (0x7f800000,0x7fc00000,1,0xdeadbeef):
            b={k:v.copy() for k,v in self.a.items()};b['final_output_bits'][0,0,0]=value
            with self.assertRaises(ValueError):c.check_capture(b,self.q,self.prefix)
    def test_rectangle_wire_roundtrip(self):
        for row in c.PLAN:
            a=self.a[row['key']];wire=a.astype('u4').ravel(order='F')
            if row['kind']=='u2':wire|=np.uint32(0xa5a50000)
            self.assertTrue(np.array_equal(c.decode(wire,row),a))
    def session(self,path,fail_at=None):
        reads=iter(c.PLAN);a=self.a;calls=[]
        class Fake:
            def __init__(self,*args,**kwargs):calls.append('constructor')
            def load(self):calls.append('load')
            def run(self):calls.append('run')
            def get_id(self,n):return n
            def memcpy_h2d(self,n,wire,x,y,w,h,e,**kwargs):
                calls.append('h2d:'+n)
                expected={'input_bits':a['prepared_input_bits'],'run_config':a['prepared_run_config'],'output_bits':a['prepared_output_bits']}[n]
                np.testing.assert_array_equal(wire,expected.ravel(order='F'))
            def memcpy_d2h(self,wire,n,x,y,w,h,e,**kwargs):
                row=next(reads);calls.append('d2h:'+row['key'])
                if row['key']==fail_at:raise RuntimeError('Synthetic transfer failure')
                c.need((n,x,y,w,h,e)==tuple(row[k] for k in ('symbol','x','y','width','height','extent')),'Exact SDK rectangle')
                wire[:]=a[row['key']].astype('u4').ravel(order='F')
            def launch(self,n,**kwargs):c.need(n=='start','Single entrypoint');calls.append('launch')
            def stop(self):calls.append('stop')
        class Type:MEMCPY_16BIT=16;MEMCPY_32BIT=32
        class Order:COL_MAJOR=1
        result=d.run_session(Path('unused'),self.q,self.prefix,path,{},lambda:(Fake,Type,Order))
        d.write_json(path/'result.json',result)
        return result,calls
    def test_full_synthetic_session_raw_join(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);r,calls=self.session(p);proof,_=s.check_session(p,{k:r['capture'][k] for k in ('bytes','sha256')},self.q,self.prefix)
            self.assertEqual(r['status'],'PASS_1D_READBACK_ONLY');self.assertEqual(calls.count('launch'),1)
            self.assertEqual(proof['raw_wire_records'],19)
    def test_fault_is_preserved_without_retry(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);r,calls=self.session(p,'final_output_bits')
            self.assertEqual(r['status'],'FAIL_1D_SESSION');self.assertEqual(calls.count('launch'),1);self.assertEqual(calls.count('stop'),1)
            self.assertTrue((p/'raw/final_output_bits.npz').is_file())
            with self.assertRaises(ValueError):s.check_session(p,{k:r['capture'][k] for k in ('bytes','sha256')},self.q,self.prefix)
    def test_prestart_mismatch_never_starts(self):
        self.a['initial_status'][0,0,0]=1
        with tempfile.TemporaryDirectory() as t:
            r,calls=self.session(Path(t));self.assertEqual(r['entrypoint_calls'],0);self.assertNotIn('launch',calls)
    def test_raw_tamper_and_extra_file_reject(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);r,_=self.session(p);(p/'extra').write_bytes(b'bad')
            with self.assertRaises(ValueError):s.check_session(p,{k:r['capture'][k] for k in ('bytes','sha256')},self.q,self.prefix)

if __name__=='__main__':unittest.main()
