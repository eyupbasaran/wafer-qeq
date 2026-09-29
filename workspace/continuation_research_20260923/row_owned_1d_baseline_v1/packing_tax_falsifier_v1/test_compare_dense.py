import copy,json,unittest
import numpy as np
import compare_dense_saved as m

def synthetic():
    cases=json.loads((m.HERE/'fixture-v1/manifest.json').read_text())['cases']
    rows=[]
    for case in cases:
        clocks=[[10,10,10,10,10]]+[[10,10,10,0,0] for _ in range(24)]
        rows.append(dict(**case,all_segment_cycles=clocks,local_processing_cycles=270,metadata_and_entry_validation_cycles=250,reset_cycles=250))
    report=dict(status='PASS_ALL_PACKING_TAX_RAW_WORDS_AND_LOCAL_CLOCKS',complete_case_denominator=14,entries_audited=350,cases=rows)
    return report,cases,np.full((25,40,7),1000,dtype='u8')

class Tests(unittest.TestCase):
    def test_same_owner_and_rhs2_scope(self):
        r,c,d=synthetic();owner=c[0]['owner'];d[owner//40,owner%40,3]=200
        out=m.compare(r,c,d)
        self.assertEqual(out['cases'][0]['dense_same_owner_cycles'],200)
        self.assertEqual(out['cases'][0]['engineering_decision'],'STOP_SPEED_FIRST_SCALAR_PATH_TODAY')
        self.assertIsNone(out['cases'][1]['dense_same_owner_cycles']);self.assertFalse(out['native_custody_joined'])
    def test_decision_boundaries(self):
        self.assertEqual(m.decision(1),'STOP_SPEED_FIRST_SCALAR_PATH_TODAY')
        self.assertEqual(m.decision(.5),'DEFER_FULL_PORT_TODAY')
        self.assertEqual(m.decision(.499),'LOW_PACKING_COST_ONLY_NETWORK_AND_FIT_UNRESOLVED')
    def test_cannot_use_largest_phase_or_metadata(self):
        r,c,d=synthetic();r['cases'][0]['all_segment_cycles'][0][0]=9999
        r['cases'][0]['metadata_and_entry_validation_cycles']=9999+240
        self.assertEqual(m.compare(r,c,d)['cases'][0]['instrumented_local_packing_cycles'],270)
        r['cases'][0]['local_processing_cycles']+=1
        with self.assertRaisesRegex(ValueError,'re-sum'):m.compare(r,c,d)
    def test_missing_reordered_and_bad_clock_rejected(self):
        r,c,d=synthetic();r['cases']=r['cases'][:-1]
        with self.assertRaisesRegex(ValueError,'14-case'):m.compare(r,c,d)
        r,c,d=synthetic();r['cases'][0],r['cases'][2]=r['cases'][2],r['cases'][0]
        with self.assertRaisesRegex(ValueError,'frozen'):m.compare(r,c,d)
        r,c,d=synthetic();r['cases'][0]['all_segment_cycles'][1][3]=1
        with self.assertRaisesRegex(ValueError,'clock'):m.compare(r,c,d)
    def test_actual_dense_evidence_shape_and_pins_read_only(self):
        spec=json.loads((m.HERE/'DENSE_BASELINE.json').read_text())
        for e in spec.values():
            if isinstance(e,dict) and 'path' in e:self.assertEqual(m.identity(m.read(m.HERE/e['path']))['sha256'],e['sha256'])
        with np.load(m.HERE/spec['durations']['path'],allow_pickle=False) as z:self.assertEqual(z['local_durations'].shape,(25,40,7))

if __name__=='__main__':unittest.main()
