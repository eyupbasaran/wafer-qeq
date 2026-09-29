import copy
import unittest
import compare as m

def fixture():
    cases=[dict(case_id=str(i),mapping='geometric_rcb' if i<8 else 'current_random',owner=i//2,rhs=1+i%2,epoch=i+1,selection_rules=['fixed']) for i in range(14)]
    def report(status,processing,metadata):
        rows=[]
        for case in cases:
            clocks=[[metadata,7,processing,processing,processing]]+[[3,7,processing,0,0] for _ in range(24)]
            rows.append(dict(**case,all_segment_cycles=clocks,local_processing_cycles=27*processing,
                metadata_and_entry_validation_cycles=metadata+72,reset_cycles=175,
                exact_forward_words_audited=6266,exact_compact_words_audited=2552))
        return dict(status=status,cases=rows,complete_case_denominator=14,entries_audited=350,scientific_products=0,NoC_measured=False)
    return cases,report(m.SCALAR_LOCAL,20,10),report(m.DSD_LOCAL,10,1000)

class Checks(unittest.TestCase):
    def test_processing_win_is_not_total_win(self):
        cases,a,b=fixture();r=m.compare(a,b,cases)
        self.assertEqual(r['processing_wins'],14);self.assertEqual(r['measured_segment_wins'],0)
        self.assertFalse(r['whole_entry_elapsed_measured'])
    def test_total_win_recorded(self):
        cases,a,b=fixture()
        for row in b['cases']:
            row['all_segment_cycles'][0][0]=10;row['metadata_and_entry_validation_cycles']=82
        self.assertEqual(m.compare(a,b,cases)['measured_segment_wins'],14)
    def test_case_order_rejected(self):
        cases,a,b=fixture();b['cases'][0],b['cases'][1]=b['cases'][1],b['cases'][0]
        with self.assertRaises(ValueError):m.compare(a,b,cases)
    def test_subset_rejected(self):
        cases,a,b=fixture();b['cases'].pop()
        with self.assertRaises(ValueError):m.compare(a,b,cases)
    def test_misreported_cost_rejected(self):
        cases,a,b=fixture();b['cases'][0]['reset_cycles']-=1
        with self.assertRaises(ValueError):m.compare(a,b,cases)
    def test_unused_clock_rejected(self):
        cases,a,b=fixture();b['cases'][0]['all_segment_cycles'][1][4]=1
        with self.assertRaises(ValueError):m.compare(a,b,cases)
    def test_different_output_work_rejected(self):
        cases,a,b=fixture();b['cases'][0]['exact_compact_words_audited']=1
        with self.assertRaises(ValueError):m.compare(a,b,cases)

if __name__=='__main__':unittest.main()
