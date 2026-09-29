import unittest
import numpy as np
import compare_saved as s
def toy(durations,root_delta):
    clocks=np.concatenate(([100],100+np.cumsum(durations))).astype('u8')
    words=np.zeros((25,40,25),dtype='u2')
    for i,value in enumerate(clocks):
        for j in range(3):words[:,:,3*i+j]=int(value)>>(16*j)&65535
    words[:,:,24]=255
    t=np.zeros((25,40,6),dtype='u2')
    for j in range(3):t[24,39,j]=50>>(16*j)&65535;t[24,39,3+j]=(50+root_delta)>>(16*j)&65535
    return dict(final_input_bits=np.ones((25,40,3),dtype='u4'),final_output_bits=np.full((25,40,3),2,dtype='u4'),
        final_profile_words=words,final_time_words=t)
class Tests(unittest.TestCase):
    def test_same_PE_full_and_root_guard_intervals_separate(self):
        a=toy([100]*7,500);b=toy([80]*7,300);r=s.compare_arrays(a,b)
        self.assertEqual(r['root_full_local']['baseline_cycles'],700)
        self.assertEqual(r['root_full_local']['candidate_cycles'],560)
        self.assertTrue(r['root_full_local']['meets_prespecified_20_percent_reduction'])
        self.assertEqual(r['root_READY_to_DONE']['candidate_cycles'],300)
        self.assertFalse(r['cross_PE_absolute_alignment_assumed']);self.assertFalse(r['phase_maxima_summed'])
    def test_phase_gain_does_not_promote_whole_gain(self):
        a=toy([100]*7,500);b=toy([100,100,1,100,100,100,100],401);r=s.compare_arrays(a,b)
        self.assertFalse(r['root_full_local']['meets_prespecified_20_percent_reduction'])
        self.assertFalse(r['root_READY_to_DONE']['meets_prespecified_20_percent_reduction'])
        self.assertFalse(r['phase_only_speedup_is_whole_operation'])
    def test_all_output_bits_required(self):
        a=toy([100]*7,500);b=toy([100]*7,500);b['final_output_bits'][0,0,0]+=1
        with self.assertRaisesRegex(ValueError,'All3000'):s.compare_arrays(a,b)
    def test_bad_clocks_rejected(self):
        a=toy([100]*7,500);b=toy([100]*7,500);b['final_profile_words'][1,2,24]=254
        with self.assertRaises(ValueError):s.compare_arrays(a,b)
        b=toy([100]*7,500);b['final_time_words'][0,0,0]=1
        with self.assertRaises(ValueError):s.compare_arrays(a,b)
    def test_existing_baseline_raw_replay_no_products(self):
        for n,sha in s.HELPERS.items():s.pin(s.HERE/n,sha)
        cap,proof=s.evidence(s.BASE_AUDIT,s.BASE_AUDIT_SHA,s.ROW/'naive_hp_subphase_runtime_control_v3',s.BASE_CANDIDATE,
            'PASS_NATIVE_NAIVE_HP_PROFILE_DIAGNOSTIC','qeq-naive-hp-subphase-runtime-v3-20260923')
        self.assertFalse(proof['accepted_solver_endpoint']);self.assertFalse(proof['numerical_screen_pass'])
        out=s.compare_arrays(cap,cap);self.assertEqual(out['root_full_local']['reduction_fraction'],0)
        self.assertEqual(out['root_READY_to_DONE']['reduction_fraction'],0)
    def test_future_audit_never_defaulted(self):
        with self.assertRaises(ValueError):s.pin(s.BASE_AUDIT,'')
if __name__=='__main__':unittest.main(verbosity=2)
