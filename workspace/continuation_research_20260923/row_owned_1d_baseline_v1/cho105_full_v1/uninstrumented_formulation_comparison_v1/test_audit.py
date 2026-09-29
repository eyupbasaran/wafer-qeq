import copy,unittest
import numpy as np
import audit as a
UNCENTERED='541e9787f9653e95a767ba15f702b7e2f8af87f22bc3be1aab60957d57997656'

class Comparison(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rd=a.Reader();cls.source=a.source_join(cls.rd)
        cls.actual=a.arm(cls.rd,'uncentered',UNCENTERED)
        base=a.BASE/'paired_auxiliary_source_v1';ret=base/'runtime_control_v3/runtime-v1/retrieved'
        with np.load(ret/'output/capture.npz',allow_pickle=False) as z:cls.cap={k:z[k].copy() for k in z.files}
        cls.final=a.closed((base/'native-final-audit-v3/result.json').read_bytes())
        cls.ledger=cls.final['local_terminal_audit']['numerical']['terminal']

    def rows(self):
        rows=[]
        for i,name in enumerate(a.ARMS):
            r=copy.deepcopy(self.actual);r.update(arm=name,resident_cycles=1000+100*i);rows.append(r)
        return rows

    def test_available_actual_arm_complete_join(self):
        self.assertTrue(self.actual['accepted']);self.assertEqual(self.actual['resident_cycles'],5868365)
        self.assertEqual(self.actual['work']['useful_H_products'],113)
        self.assertEqual(self.actual['work']['physical_H_traversals'],60)
        self.assertEqual(self.actual['work']['executed_mathematical_SUM_values'],258)
        self.assertEqual(self.actual['work']['mathematical_SUM_phases'],145)
        self.assertEqual(self.actual['work']['all_collective_calls'],327)
        self.rd.finish()

    def test_nonroot_timestamp_is_rejected(self):
        clocks=self.cap['final_aux_time'].copy();clocks[0,0,0]=1
        with self.assertRaises(ValueError):a.clock(clocks)

    def test_wrap_and_nonpositive_are_rejected(self):
        clocks=self.cap['final_aux_time'].copy();clocks[-1,-1,3:]=0
        with self.assertRaises(ValueError):a.clock(clocks)

    def test_changed_counter_or_phase_rejected(self):
        for key,index in [('final_aux_status',3),('final_aux_status',14),('final_aux_phase_counts',20)]:
            cap={k:v.copy() for k,v in self.cap.items()};cap[key][:,:,index]+=1
            with self.assertRaises(ValueError):a.paired_work(cap,self.ledger)

    def test_full_CSR_and_input_mutations_rejected(self):
        s=a.ARMS['uncentered'];root=a.BASE/s['directory']/s['runtime']
        c=a.module(a.Reader(),root/'contract.py',s['contract_sha'],'tamper_contract')
        fixture={n:self.cap['initial_'+n].copy() for n in c.PREFIX}
        fixture['aux_input_bits']=self.cap['prepared_aux_input_bits'].copy()
        c.check_capture(self.cap,fixture)
        for key,index in [('initial_csr_values',195),('final_csr_values',195),('final_csr_columns',195),
            ('final_csr_rowptr',3),('prepared_aux_input_bits',0),('final_aux_input_bits',5)]:
            cap={k:v.copy() for k,v in self.cap.items()};cap[key][0,0,index]^=1
            with self.assertRaises(ValueError):c.check_capture(cap,fixture)

    def test_source_pins_exclude_old_QFP_candidate(self):
        self.assertNotEqual(a.ARMS['projected']['candidate_sha'],'efebf952523537f6e283cb9e55fdac2b38bbb628e3aea7cbc274c1e9cfbbd173')
        self.assertTrue(self.source['all_QFP_prints_absent'])
        self.assertFalse(self.source['local_cold_initialization_included'])

    def test_canonical_ledger_mismatch_rejected(self):
        ledger=copy.deepcopy(self.ledger);ledger['useful_H_products']+=1
        with self.assertRaises(ValueError):a.paired_work(self.cap,ledger)

    def test_failed_arm_stays_visible_no_ratios(self):
        rows=self.rows();rows[1]['accepted']=False
        out=a.compare(rows);self.assertEqual(out['arm_denominator'],3);self.assertEqual(out['accepted_arms'],2)
        self.assertEqual(out['ratios'],[]);self.assertIsNone(out['fastest_accepted_arm'])

    def test_unmatched_input_or_matrix_rejected(self):
        rows=self.rows();rows[1]['input_bits_sha256']='0'*64
        with self.assertRaises(ValueError):a.compare(rows)
        rows=self.rows();rows[2]['matrix_bits_sha256']['csr_values']='0'*64
        with self.assertRaises(ValueError):a.compare(rows)

    def test_actual_iterations_not_forced_equal(self):
        rows=self.rows();rows[1]['work']['useful_H_products']=77
        out=a.compare(rows);self.assertEqual(out['fastest_accepted_arm'],'uncentered');self.assertEqual(len(out['ratios']),3)
        self.assertFalse(out['statistical_speedup_established'])

    def test_false_ack_or_uncancelled_timer_rejected(self):
        spec=a.ARMS['uncentered'];folder=a.BASE/spec['directory']/spec['control']
        ack=a.closed((folder/'acknowledgement-v1/result.json').read_bytes());sha=self.actual['runtime_receipt_sha256']
        a.ack_join(ack,sha,spec['job'],spec['runtime_status'],1)
        for key,value in [('shutdown_timer_cancelled',False),('acknowledged_runtime_sessions',2),('receipt_sha256','0'*64)]:
            changed=copy.deepcopy(ack);changed[key]=value
            with self.assertRaises(ValueError):a.ack_join(changed,sha,spec['job'],spec['runtime_status'],1)

    def test_projected_source_zero_payload_census(self):
        spec=a.ARMS['projected'];folder=a.BASE/spec['directory']/spec['candidate']
        rd=a.Reader();manifest=rd.json(folder/'manifest.json',spec['candidate_sha'])
        text=rd.read(folder/'source/kernel.csl',manifest['sources']['kernel.csl']).decode()
        phases=a.re.findall(r'pilot_reduce\((\d+), 0\.0\);',text)
        self.assertEqual(sorted(map(int,phases)),[28,30,31,100])
        self.assertIn('pilot_reduce(30, 0.0);',a.function(text,'pilot_update_direction'))
        callback=a.function(text,'pilot_barrier_done')
        self.assertIn('else { pilot_reduce(31, 0.0); }',callback)
        self.assertIn('pilot_reduce(28, 0.0);',callback)
        self.assertIn('if (pilot_restart) { pilot_update_direction(); return true; }',callback)

    def test_projected_prior_raw_grammar_only_not_comparison_timing(self):
        # The earlier instrumented capture is a count regression only, never
        # admitted by arm() into the print-free timing comparison.
        base=a.BASE;final=a.closed((base/'abi6-native-final-audit-v3/result.json').read_bytes())
        ret=base/'runtime_control_abi6_v3/runtime-v1/retrieved'
        raw=(ret/'output/capture.npz').read_bytes()
        self.assertEqual(a.identity(raw),final['local_terminal_audit']['session']['capture'])
        with np.load(a.io.BytesIO(raw),allow_pickle=False) as z:cap={k:z[k].copy() for k in z.files}
        work=a.projected_work(cap,final['local_terminal_audit']['numerical']['terminal'])
        self.assertEqual(work['solver_guarded_ADD_calls'],298)
        self.assertEqual(work['solver_validation_only_ADD_calls'],58)
        self.assertEqual(work['executed_mathematical_SUM_values'],240)
        self.assertEqual(work['mathematical_SUM_phases'],240)
        self.assertEqual(work['unused_initial_restart_residual_norm_SUMs'],4)
        changed={k:v.copy() for k,v in cap.items()};changed['final_pilot_status'][:,:,8]+=1
        with self.assertRaises(ValueError):a.projected_work(changed,final['local_terminal_audit']['numerical']['terminal'])

if __name__=='__main__':unittest.main()
