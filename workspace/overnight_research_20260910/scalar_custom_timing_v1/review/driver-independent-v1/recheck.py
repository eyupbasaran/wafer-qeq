"""Independent local input/oracle and mocked-driver review. No SDK/network."""
from pathlib import Path
from fractions import Fraction
from types import SimpleNamespace
import contextlib
import importlib.util
import io
import json
import unittest
import numpy as np
from scipy import sparse

HERE=Path(__file__).resolve().parent;CASE=HERE.parents[1]
spec=importlib.util.spec_from_file_location('reviewed_scalar_driver',CASE/'simulator_driver.py')
d=importlib.util.module_from_spec(spec);spec.loader.exec_module(d)
PIN=d.sha(CASE/'simulator_driver.py')
M,A=d.load_fixture(CASE/'host/evidence-v2/manifest.json',CASE/'host/evidence-v2/arrays.npz')
OUT=HERE/'evidence-v1';OUT.mkdir()


def unpack(a):
    a=np.asarray(a,dtype='u4');out=np.empty(2*len(a),dtype='u4');out[0::2]=a&65535;out[1::2]=a>>16;return out


def exact_input_review():
    src=Path(M['source']['matrix_path']);assert d.sha(src)==M['source']['matrix_sha256']
    H=sparse.load_npz(src)[:192,:192].tocsr().astype('f4');assert H.nnz==7180
    parent_path=CASE.parent/'generic_spmv_v1/host/evidence-v1/fixture.json'
    assert d.sha(parent_path)==M['parent_fixture_sha256'];parent=json.loads(parent_path.read_bytes())
    checked=0;references=0;max_gamma=0;max_ratio=0.
    for owner in range(64):
        y,x=divmod(owner,8);owned=np.arange(3*owner,3*owner+3)
        hcols=np.unique(H.indices[H.indptr[3*owner]:H.indptr[3*owner+3]])
        halo=hcols[(hcols<owned[0])|(hcols>owned[-1])];combined=np.r_[owned,halo]
        assert M['owners'][owner]['owned_columns']==owned.tolist() and M['owners'][owner]['halo_columns']==halo.tolist()
        slots=unpack(A['input_csr_slot_packed'][y,x]);values=A['input_csr_value_bits'][y,x]
        ptr=A['input_csr_rowptr'][y,x];splits=A['input_csr_split'][y,x]
        assert np.array_equal(ptr,H.indptr[3*owner:3*owner+4]-H.indptr[3*owner])
        for row in range(3):
            g=3*owner+row;lo,hi=H.indptr[g:g+2];col=H.indices[lo:hi];val=H.data[lo:hi]
            loc=np.flatnonzero((col>=owned[0])&(col<=owned[-1]));rem=np.flatnonzero((col<owned[0])|(col>owned[-1]));order=np.r_[loc,rem]
            start,end=int(ptr[row]),int(ptr[row+1]);assert int(splits[row])==start+len(loc)
            assert np.array_equal(combined[slots[start:end]],col[order])
            assert np.array_equal(values[start:end],val[order].view('u4'));checked+=len(val)
            assert A['row_nnz'][g]==len(val) and A['gamma_depth'][g]==max(34,2*len(val)+1)
            for rhs,label,epoch in ((0,'s',2),(1,'t',3)):
                xb=A['global_rhs_bits'][:,rhs];assert np.array_equal(A['input_owned_'+label].ravel(),xb)
                xf=xb.view('f4');terms=[Fraction(float(v))*Fraction(float(xf[c])) for v,c in zip(val,col)]
                e=int(A['product_grid_exponents'][g,rhs]);quant=Fraction(2)**e
                assert e>=-126 and all((v/quant).denominator==1 for v in terms)
                exact=sum(terms,Fraction(0));scale=sum(map(abs,terms),Fraction(0));depth=int(A['gamma_depth'][g]);bound=Fraction(depth,2**24-depth)*scale
                assert exact==d.dyadic(int(A['exact_sum_numerators'][g,rhs]),e)
                assert scale==d.dyadic(int(A['abs_sum_numerators'][g,rhs]),e)
                assert (1+Fraction(depth,2**24-depth))*scale<Fraction(float(np.finfo(np.float32).max))
                local=np.float32(0);remote=np.float32(0)
                for j in loc:local=np.add(local,np.multiply(val[j],xf[col[j]],dtype='f4'),dtype='f4')
                for j in rem:remote=np.add(remote,np.multiply(val[j],xf[col[j]],dtype='f4'),dtype='f4')
                result=np.add(local,remote,dtype='f4');expected=A[f'epoch_{epoch:02d}_kernel_output'][y,x,row]
                assert result.view('u4')==expected.view('u4')
                error=abs(Fraction(float(expected))-exact);assert error<=bound
                max_ratio=max(max_ratio,float(error/bound) if bound else 0);max_gamma=max(max_gamma,depth);references+=1
        n=int(ptr[-1]);assert np.all(slots[n:]==65535) and np.all(values[n:]==0)
        for key in ('config','csr_rowptr','send_peer_packed','send_group_ptr','send_entry','send_phase_ptr','recv_group_owner_packed','recv_group_start_packed','recv_phase_batches'):
            assert np.array_equal(A['input_'+key][y,x],parent['owners'][owner]['device_arrays'][key])
        for epoch,mode,label in d.SEQUENCE:
            pre=f'epoch_{epoch:02d}_';config=A['input_config'][y,x];n,h,ng,ne,nr=map(int,config)
            assert np.array_equal(A[pre+'run_config'][y,x],[epoch,mode])
            assert np.array_equal(A[pre+'wrapper_status'][y,x],[1,epoch,2,0,int(owner==63),int(owner==63),1,1,1,mode,epoch,epoch])
            assert np.array_equal(A[pre+'status'][y,x],[1,epoch,12 if mode else 0,ng if mode else 0,nr if mode else 0,ne if mode else 0,h if mode else 0,0])
            assert np.array_equal(A[pre+'precheck_result'][y,x],[epoch,mode,0])
            assert np.array_equal(A[pre+'ready_result'][y,x],[64,64*epoch,0])
            assert np.array_equal(A[pre+'done_result'][y,x],[64,64*epoch,0])
            assert np.array_equal(A[pre+'final_collective'][y,x],[64,768,0] if mode else [0,0,0])
            assert A[pre+'cumulative_errors'][y,x,0]==0
            source=A['global_rhs_bits'][:,0 if label=='s' else 1]
            expect=np.full(105,0xdeadbeef,dtype='u4');expect[:3]=source[owned]
            if mode:expect[3:3+h]=source[halo]
            assert np.array_equal(A[pre+'staged_bits'][y,x],expect)
            if not mode:
                assert np.all(A[pre+'kernel_output'][y,x].view('u4')==np.asarray(np.float32(-12345.25)).view('u4'))
                for key in ('phase_counters','halo_seen','recv_group_seen','spmv_counts'):assert not np.any(A[pre+key][y,x])
    assert checked==7180 and references==384 and d.sha(src)==M['source']['matrix_sha256']
    return dict(coefficients_and_columns=checked,exact_dyadic_references=references,max_gamma_depth=max_gamma,
                max_oracle_error_over_common_bound=max_ratio,source_sha256=d.sha(src),stable_local_first=True)


def raw(epoch,mode,label):
    result={k:A[f'epoch_{epoch:02d}_'+k].copy() for k in M['d2h_spec'] if k!='time_words'}
    result['time_words']=np.zeros((8,8,6),dtype='u4')
    # Per-entrypoint enable_tsc permits identical intervals across epochs.
    result['time_words'][7,7]=[633,0,0,3000,0,0]
    return result


class Fake:
    latest=None;fault=None
    def __init__(self,*a,**kw):
        assert kw=={'suppress_simfab_trace':True};self.memory={};self.calls=0;self.stops=0;Fake.latest=self
    def load(self):
        if self.fault=='load':raise RuntimeError('load synthetic')
    def run(self):
        if self.fault=='run':raise RuntimeError('run synthetic')
    def get_id(self,k):return k
    def stop(self):
        self.stops+=1
        if self.fault=='stop':raise RuntimeError('stop synthetic')
    def memcpy_h2d(self,k,w,x,y,width,height,n,**kw):
        assert (x,y,width,height)==(0,0,8,8);assert kw==dict(streaming=False,data_type=32,order='COL',nonblock=False)
        v=np.empty((8,8,n),dtype='u4')
        for word in range(n):
            for xx in range(8):
                for yy in range(8):v[yy,xx,word]=w[(word*8+xx)*8+yy]
        self.memory[k]=v
    def memcpy_d2h(self,w,k,x,y,width,height,n,**kw):
        assert np.all(w.view('u4')==0xa5a5a5a5),'Destination not freshly poisoned'
        v=self.memory[k].copy()
        if self.fault=='initial_echo' and self.calls==0 and k=='csr_split':v.flat[0]^=1
        if self.fault=='final_echo' and self.calls==6 and k=='csr_value_bits':v.flat[-1]^=1
        if self.fault=='post_owned' and self.calls==2 and k=='owned_bits':v.flat[0]^=1
        if self.fault=='skip_d2h' and k=='staged_bits':return
        flat=v.ravel(order='F')
        if self.fault=='partial' and k=='status':
            w[:len(w)//2]=flat[:len(w)//2];raise RuntimeError('partial synthetic')
        for word in range(n):
            for xx in range(8):
                for yy in range(8):w[(word*8+xx)*8+yy]=v[yy,xx,word]
    def launch(self,k,nonblock):
        assert k=='start' and not nonblock;self.calls+=1
        if self.fault=='launch':raise RuntimeError('launch synthetic')
        epoch,mode,label=d.SEQUENCE[self.calls-1]
        assert np.array_equal(self.memory['run_config'],np.tile(np.array([epoch,mode],dtype='u4'),(8,8,1)))
        assert np.array_equal(self.memory['owned_bits'],A['global_rhs_bits'][:,0 if label=='s' else 1].reshape(8,8,3))
        self.memory.update(raw(epoch,mode,label))
        if self.fault=='stale_completion' and epoch==2:self.memory['wrapper_status'][:,:,11]=1
        if self.fault=='last_noop' and epoch==6:self.memory['staged_bits'][0,0,3]=0


def sdk():return Fake,SimpleNamespace(MEMCPY_32BIT=32),SimpleNamespace(COL_MAJOR='COL')


class Tests(unittest.TestCase):
    def setUp(self):Fake.fault=None
    def session(self,label,fault=None):
        Fake.fault=fault;out=OUT/label;out.mkdir()
        with contextlib.redirect_stderr(io.StringIO()) as stream:
            result=d.run_session(Path('mock-build'),M,A,out,sdk)
        return out,result,stream.getvalue()
    def test_01_complete_explicit_column_major_and_repeated_timestamps(self):
        out,result,stream=self.session('success');c=json.loads((out/'capture.json').read_bytes())
        self.assertEqual(result['raw_record_count'],138);self.assertEqual(len(c['operations']),168)
        self.assertEqual(sum(np.prod(v['shape']) for v in c['records']),146816)
        self.assertEqual(len(stream.splitlines()),344);self.assertEqual(Fake.latest.calls,6);self.assertEqual(Fake.latest.stops,1)
        self.assertEqual({v['cycles'] for v in result['epochs']},{2367})
        self.assertEqual({v['start'] for v in result['epochs']},{633})
    def test_02_partial_capture_and_stop(self):
        with self.assertRaisesRegex(RuntimeError,'partial'):self.session('partial','partial')
        c=json.loads((OUT/'partial/capture.json').read_bytes());partials=[v for v in c['records'] if not v['complete']]
        self.assertEqual(len(partials),1);self.assertEqual(Fake.latest.stops,1)
        with np.load(OUT/'partial'/partials[0]['file']) as z:
            a=z['status'].ravel(order='F').view('u4');self.assertTrue(np.all(a[len(a)//2:]==0xa5a5a5a5))
    def test_03_all_failure_paths_end_session(self):
        for fault in ('load','run','launch','skip_d2h','initial_echo','final_echo','post_owned','stale_completion','last_noop','stop'):
            with self.subTest(fault=fault),self.assertRaises((ValueError,RuntimeError)):self.session(fault,fault)
            self.assertEqual(Fake.latest.stops,1)
            self.assertTrue((OUT/fault/'capture.json').exists())
    def test_04_every_exact_output_rejects_one_bit(self):
        for epoch,mode,label in d.SEQUENCE:
            for k in M['d2h_spec']:
                if k=='time_words' or (k=='kernel_output' and mode):continue
                r=raw(epoch,mode,label);r[k].view('u4').flat[0]^=1
                with self.subTest(epoch=epoch,k=k),self.assertRaises(ValueError):d.validate(r,M,A,epoch,mode,label)
    def test_05_timestamp_domain_and_root(self):
        for where,value in [((0,0,0),1),((7,7,0),65536),((7,7,3),0),((7,7,3),633)]:
            r=raw(2,1,'s');r['time_words'][where]=value
            with self.assertRaises(ValueError):d.validate(r,M,A,2,1,'s')
        self.assertEqual(d.timestamp(np.full(3,65535,dtype='u4')),2**48-1)
    def test_06_exact_bound_accepts_order_variation_rejects_invalid(self):
        r=raw(2,1,'s');r['kernel_output'][0,0,0]=np.nextafter(r['kernel_output'][0,0,0],np.float32(np.inf))
        self.assertEqual(d.validate(r,M,A,2,1,'s')['split_reference_bit_differences'],1)
        for value in (np.float32(np.inf),np.float32(np.nan),np.float32(1e30),np.nextafter(np.float32(0),np.float32(1))):
            r=raw(2,1,'s');r['kernel_output'][0,0,0]=value
            with self.assertRaises(ValueError):d.validate(r,M,A,2,1,'s')
    def test_07_dynamic_uniformity_and_input_mapping(self):
        for epoch,mode,label in d.SEQUENCE:
            cfg=A[f'epoch_{epoch:02d}_run_config'];self.assertTrue(np.all(cfg[:,:,0]==epoch));self.assertTrue(np.all(cfg[:,:,1]==mode))
            for y in range(8):
                for x in range(8):np.testing.assert_array_equal(A['input_owned_'+label][y,x],A['global_rhs_bits'][3*(x+8*y):3*(x+8*y)+3,0 if label=='s' else 1])


inventory=exact_input_review();stream=io.StringIO()
tests=unittest.TextTestRunner(stream=stream,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests))
assert d.sha(CASE/'simulator_driver.py')==PIN,'Driver changed during audit'
with (OUT/'tests.txt').open('x') as f:f.write(stream.getvalue())
result=dict(status='PASS' if tests.wasSuccessful() else 'FAIL',tests=tests.testsRun,failures=len(tests.failures),errors=len(tests.errors),
            input_review=inventory,driver_sha256=PIN,manifest_sha256=d.MANIFEST_SHA,arrays_sha256=d.ARRAYS_SHA,
            review_script_sha256=d.sha(Path(__file__)),scope='Independent host arithmetic/coordinate checks and fake-runtime tests; no SDK/process/SSH')
with (OUT/'result.json').open('x') as f:json.dump(result,f,indent=2)
print(stream.getvalue());print(json.dumps(result,indent=2));raise SystemExit(0 if tests.wasSuccessful() else 1)
