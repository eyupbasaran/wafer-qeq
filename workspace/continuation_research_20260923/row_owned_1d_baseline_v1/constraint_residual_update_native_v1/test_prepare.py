import json,unittest
import prepare as p
class Tests(unittest.TestCase):
    def test_complete_packet_only_kernel_changes(self):
        m,files=p.packet();self.assertEqual(len(m['sources']),1004)
        self.assertEqual(sum(m['sources'][n]==m['source_parent_sources'][n] for n in m['sources']),1003)
        self.assertEqual(m['abi_version'],6);self.assertEqual(m['pilot_collective_lanes'],3)
        self.assertFalse(m['scalar_reduction_packing']);self.assertEqual(m['pilot_SUM_ledger'],'5*K+12*C+5')
        self.assertNotIn('scientific_source_recovers_exact_parent_after_removing_markers',m)
        for n in ('initializer-manifest.json','matrix-arrays.npz'):
            self.assertEqual(files[n],(p.derive.PARENT/n).read_bytes())
        self.assertEqual(files['source/kernel.csl'],p.derive.source())
        for key in ('native_execution','full_solver_qualified','native_fullsolve_accepted','fit_proven','performance_claimed'):
            self.assertFalse(m[key])
    def test_explicit_policy_and_marker_abi(self):
        m,_=p.packet();self.assertEqual(m['online_relative_residual'],5e-7)
        self.assertEqual(m['offline_relative_residual'],1e-6);self.assertEqual(m['offline_charge_max'],1e-6)
        self.assertEqual(m['simulator_progress']['abi_version'],6)
        for name in ('search_projection_passes','residual_projection_passes','Hp_projection_passes'):self.assertEqual(m[name],0)
        for name in ('initial_projection_passes','checkpoint_projection_passes'):self.assertEqual(m[name],2)
if __name__=='__main__':unittest.main(verbosity=2)
