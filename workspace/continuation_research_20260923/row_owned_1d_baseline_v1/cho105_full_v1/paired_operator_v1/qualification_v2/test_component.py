import contextlib,copy,io,json,tempfile,unittest
from pathlib import Path
import numpy as np
import contract as c
import fixture,audit,driver,check_session

def toy():
    a=fixture.inputs();a['csr_values']=np.zeros((5,7,196),dtype='u4');a['csr_columns']=np.zeros((5,7,196),dtype='u2')
    a['csr_rowptr']=np.tile(np.arange(4,dtype='u4'),(5,7,1))
    for y in range(5):
        for x in range(7):
            a['csr_values'][y,x,:3]=c.bits([1.1,-0.7,2.3]);a['csr_columns'][y,x,:3]=np.arange(3*(y*7+x),3*(y*7+x)+3,dtype='u2')
    return c.fixture_arrays(a)
def capture(a):
    cap={r['key']:np.zeros((5,7,r['extent']),dtype=r['kind']) for r in c.PLAN}
    for n in c.CSR:cap['initial_'+n]=a[n].copy();cap['final_'+n]=a[n].copy()
    for i in range(8):
        h='h%d'%(i+1);s='s%d'%(i+1);mask=(3,2,1,3)[i%4];width=2 if mask==3 else 1
        for n in ('input_bits','run_config'):cap[h+'_'+n]=a[n][i].copy()
        for stage in (h,s):cap[stage+'_operator_lifecycle'][:]=[i+1,i+1,i+1,0]
        cap[h+'_status'][:]=[1,1,0,c.H_TERMINAL_PHASE,i+1,i//4,1,1,1,3*width,0,1,0,0,3*width,7,mask,width]
        cap[h+'_status'][:,:,10]=a['csr_rowptr'][:,:,3]*width;cap[h+'_status'][-1,-1,12:14]=1
        for n,v in [('precheck_result',[i+1,i//4,mask,0]),('ready_result',[35,35*(i+1),35*mask,0]),('done_result',[35,35*(i+1),35*mask,0])]:cap[h+'_'+n][:]=c.bits(v)
        output,replica=audit.expected_h(a,i);cap[h+'_output_bits']=output;cap[h+'_global_q'][:]=replica
        cap[s+'_sum_input_bits']=a['sum_input_bits'][i].copy();cap[s+'_sum_status'][:]=[1,1,0,i+1,35,0,1,7];cap[s+'_sum_status'][-1,-1,5]=1
        cap[s+'_sum_result_bits'][:]=[audit.reduce35(a['sum_input_bits'][i,:,:,k]) for k in range(2)]+[c.bits(35).item(),0]
    return cap
class Tests(unittest.TestCase):
    def test_wire_counts(self):
        self.assertEqual((len(c.PLAN),c.D2H_WIRE_BYTES,c.H2D_WIRE_BYTES),(113,425320,12320))
        a=np.arange(5*7*6,dtype='u4').reshape(5,7,6);r=c.row('toy','input_bits');self.assertTrue(np.array_equal(c.decode(a.ravel(order='F'),r),a))
        r=c.row('toy','csr_columns');wire=np.full(35*196,0xabc00003,dtype='u4');self.assertTrue(np.all(c.decode(wire,r)==3))
    def test_real_fixture_setup_only(self):
        a=fixture.prospective();self.assertEqual(int(a['csr_rowptr'][:,:,3].sum()),4239)
        self.assertTrue(np.all(a['input_bits'][1,:,:,:3]==0x7fc0c0de));self.assertTrue(np.array_equal(a['input_bits'][0],a['input_bits'][3]))
    def test_sum_nonassociativity_both_lanes(self):
        a=fixture.inputs()['sum_input_bits'][0]
        for lane in range(2):
            native=np.array(audit.reduce35(a[:,:,lane]),dtype='u4').view('f4').item()
            exact=float(a[:,:,lane].view('f4').astype('f8').sum());self.assertNotEqual(native,exact)
    def test_toy_exact_audit(self):
        a=toy();out=audit.audit(capture(a),a);self.assertTrue(out['complete_gather_verified']);self.assertFalse(out['native_execution_proven'])
    def test_sum_column_association(self):
        a=fixture.inputs()['sum_input_bits'][3].view('f4')
        for lane in range(2):
            native=np.array(audit.reduce35(a[:,:,lane].copy().view('u4')),dtype='u4').view('f4').item()
            alternate=audit.add(audit.add(a[4,6,lane],a[1,6,lane]),a[0,6,lane])
            self.assertNotEqual(native,float(alternate))
    def test_rejects_stale_width_tail_wrong_mask_and_lifecycle(self):
        a=toy();base=capture(a)
        for key,index,value in [('h2_global_q',(0,0,105),1),('h3_status',(0,0,16),2),('s3_operator_lifecycle',(0,0,2),2),('h1_output_bits',(0,0,0),0x3f800000)]:
            cap={k:v.copy() for k,v in base.items()};cap[key][index]=value
            with self.assertRaises(ValueError):audit.audit(cap,a)
    def test_inactive_input_not_arithmetic(self):
        a=toy();output,replica=audit.expected_h(a,1);self.assertTrue(np.all(output[:,:,:3]==c.POISON));self.assertTrue(np.all(replica[105:]==0))
    def test_driver_and_raw_closure(self):
        a=toy();cap=capture(a);reads=iter(c.PLAN);instances=[]
        class Enum:COL_MAJOR=0;MEMCPY_16BIT=1;MEMCPY_32BIT=2
        class SDK:
            def __init__(self,*args,**kwargs):self.launches=[];self.stops=0;instances.append(self)
            def load(self):pass
            def run(self):pass
            def stop(self):self.stops+=1
            def get_id(self,n):return n
            def memcpy_h2d(self,*args,**kwargs):pass
            def launch(self,symbol,**kwargs):self.launches.append(symbol)
            def memcpy_d2h(self,wire,symbol,*args,**kwargs):
                row=next(reads);self_test.assertEqual(symbol,row['symbol']);wire[:]=cap[row['key']].astype('u4').ravel(order='F')
        self_test=self
        with tempfile.TemporaryDirectory() as d,contextlib.redirect_stderr(io.StringIO()):
            result=driver.run_session('unused',a,Path(d),{},lambda:(SDK,Enum,Enum));self.assertEqual(result['status'],'PASS_ABI7_COMPONENT_READBACK_ONLY')
            driver.write_json(Path(d)/'result.json',result)
            got,proof=check_session.check(Path(d),a);self.assertEqual(proof['raw_wire_records'],113);audit.audit(got,a)
            self.assertEqual(instances[0].launches,['start','start_sum']*8);self.assertEqual(instances[0].stops,1)
    def test_driver_stops_on_protocol_error(self):
        a=toy();cap=capture(a);cap['h1_status'][0,0,2]=1;reads=iter(c.PLAN);state={'launches':[],'stops':0}
        class Enum:COL_MAJOR=0;MEMCPY_16BIT=1;MEMCPY_32BIT=2
        class SDK:
            def __init__(self,*args,**kwargs):pass
            def load(self):pass
            def run(self):pass
            def stop(self):state['stops']+=1
            def get_id(self,n):return n
            def memcpy_h2d(self,*args,**kwargs):pass
            def launch(self,symbol,**kwargs):state['launches'].append(symbol)
            def memcpy_d2h(self,wire,symbol,*args,**kwargs):wire[:]=cap[next(reads)['key']].astype('u4').ravel(order='F')
        with tempfile.TemporaryDirectory() as d,contextlib.redirect_stderr(io.StringIO()):
            r=driver.run_session('unused',a,Path(d),{},lambda:(SDK,Enum,Enum));self.assertEqual(r['status'],'FAIL_ABI7_SESSION')
            self.assertEqual(state,dict(launches=['start'],stops=1));self.assertTrue((Path(d)/'capture.npz').exists())
if __name__=='__main__':unittest.main()
