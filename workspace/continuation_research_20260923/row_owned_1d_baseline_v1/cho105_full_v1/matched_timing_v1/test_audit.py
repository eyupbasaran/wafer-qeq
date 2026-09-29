import unittest
import numpy as np
import audit as a

def words(begin,end):
    v=np.zeros((5,7,6),dtype='u2')
    for i in range(3):v[4,6,i]=(begin>>(16*i))&65535;v[4,6,3+i]=(end>>(16*i))&65535
    return v

class Tests(unittest.TestCase):
    def test_actual_matched_source_boundaries(self):
        r=a.Reader();out=a.source_join(r);r.finish()
        self.assertIs(out['H_implementation_and_timer_boundaries_matched'],True)

    def test_clock_words_and_root(self):
        x=a.clock(words(2**32+17,2**32+117));self.assertEqual(x['cycles'],100)
        for v in (words(7,7),words(2**48-5,2),words(15,14)):
            with self.assertRaises(ValueError):a.clock(v)
        v=words(5,10);v[0,0,0]=1
        with self.assertRaises(ValueError):a.clock(v)

    def test_low16_wire_rule(self):
        raw=a.Reader().read(a.BASE/'runtime_tools/abi5/contract.py',a.CONTRACTS[5]);ns={};exec(raw,ns)
        v=words(23,123);wire=v.astype('u4').ravel(order='F')|np.uint32(0xcafe0000)
        decoded=ns['decode'](wire,dict(extent=6,kind='u2'))
        self.assertTrue(np.array_equal(decoded,v));self.assertEqual(a.clock(decoded)['cycles'],100)

    def test_nonaccepted_endpoint_cannot_be_priced(self):
        for status in ('NATIVE_CHO105_ABI5_ITERATION_CAP_NOT_ACCEPTED','NATIVE_CHO105_ABI5_ENDPOINT_NOT_ACCEPTED','FAIL_CHO105_ABI5_EVIDENCE_JOIN'):
            with self.assertRaises(ValueError):a.accepted(dict(status=status),5)
        f=dict(status='PASS_NATIVE_CHO105_ABI5_SOLVE',native_execution_proven=True,all_results_acknowledged=True,
            full_solver_qualified=True,native_endpoint_accepted=True,original_packaged_files_preserved=True,
            hardware_execution=False,timing_benchmark_qualified=False,
            local_terminal_audit=dict(terminal_outcome='PASS_SOURCE_LEVEL_ONLINE_AND_ENDPOINT',numerical=dict(
                online_and_independent_endpoint_pass=True,endpoint=dict(endpoint_joint_pass=False),terminal={})))
        with self.assertRaises(ValueError):a.accepted(f,5)

    def test_progress_accounting_both_abis(self):
        for abi in (5,6):
            ev=[(1,abi),(2,2),(3,2),(4,1),(2,5),(3,5),(6,0),(7,0),(5,5),(8,1),(9,1)]
            raw=''.join(f'@{i*10} P6.4: QFP R {e} {v}\n' for i,(e,v) in enumerate(ev)).encode()
            r=a.Reader();out=a.progress(r,raw,abi,dict(H_products=2,updates=1,checkpoints=1));r.finish()
            self.assertEqual(out['H_launch_to_callback_sum_cycles'],20)
            self.assertEqual(out['remaining_QFP_span_cycles'],80)
            with self.assertRaises(ValueError):a.progress(a.Reader(),raw,abi,dict(H_products=3,updates=2,checkpoints=1))

    def test_ratio_can_show_loss_and_requires_match(self):
        x=dict(abi=5,input_bits_sha256='same',startup_collective_inclusive_root_cycles=100)
        y=dict(abi=6,input_bits_sha256='same',startup_collective_inclusive_root_cycles=125)
        r=a.compare(x,y);self.assertEqual(r['ABI6_cycle_reduction_fraction'],-.25)
        self.assertFalse(r['statistical_speedup_established'])
        y['input_bits_sha256']='different'
        with self.assertRaises(ValueError):a.compare(x,y)

    def test_all_pe_raw_ledger_consensus(self):
        for abi,S in ((5,25),(6,22)):
            s=np.zeros((5,7,24),dtype='u4')
            for i,v in {0:1,1:0,2:101,3:2,4:2,5:1,6:1,7:0,8:S,9:1,10:0,11:1,12:1,13:1,14:1,15:0,18:S,19:12,20:3,21:0,22:1,23:abi}.items():s[:,:,i]=v
            ptr=np.zeros((5,7,4),dtype='u4');ptr[:,:,3]=9
            native=np.tile(np.array([1,1,0,5,2,0,1,1,1,3,9,1,0,0,3,1],dtype='u4'),(35,1));native[-1,12:14]=1
            cap=dict(final_pilot_status=s,final_operator_lifecycle=np.tile(np.array([2,2,2,0],dtype='u4'),(5,7,1)),
                final_run_config=np.tile(np.array([2,0],dtype='u4'),(5,7,1)),final_csr_rowptr=ptr,final_status=native.reshape(5,7,16))
            ledger=dict(updates=1,checkpoints=1,H_products=2,pilot_SUMs=S,divisions=12,square_roots=3)
            self.assertEqual(a.status_join(cap,abi,ledger)['pilot_SUMs'],S)
            s[0,0,8]+=1
            with self.assertRaises(ValueError):a.status_join(cap,abi,ledger)

if __name__=='__main__':unittest.main(verbosity=2)
