"""Toy extraction/claim tests only, never read a native packing result."""
import copy,json,tempfile,unittest
from pathlib import Path
import extract as e

def synthetic():
    return dict(status='PASS_NATIVE_ISOLATED_PACKING_MICROKERNEL',native_execution_proven=True,
        all_results_acknowledged=True,hardware_execution=False,NoC_measured=False,whole_halo_speedup=False,
        formal_integrated_lower_bound=False,production_memory_fit=False,solver_qualified=False,scientific_products=0,
        comparison_thresholds_changed=False,local=dict(status='PASS_ALL_PACKING_TAX_RAW_WORDS_AND_LOCAL_CLOCKS',
            complete_case_denominator=14,cases=[dict(id=i) for i in range(14)],entries_audited=350,native_custody_join_required=True))

class Tests(unittest.TestCase):
    def test_preserves_exact_local_object(self):
        final=synthetic();before=copy.deepcopy(final);local=e.select(final)
        self.assertIs(local,final['local']);self.assertEqual(final,before)
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp)/'extract';record=e.write_exclusive(folder,local,dict(status='synthetic_only'))
            self.assertEqual(json.loads((folder/'raw-audit.json').read_bytes()),local)
            self.assertEqual(record['raw_audit'],e.identity((folder/'raw-audit.json').read_bytes()))
            with self.assertRaises(ValueError):e.write_exclusive(folder,local,{})
    def test_unaccepted_or_unclosed_cannot_extract(self):
        for key,value in [('status','FAIL_PACKING_CUSTODY_OR_RAW_AUDIT'),('native_execution_proven',False),
                          ('all_results_acknowledged',False),('hardware_execution',True),('NoC_measured',True),('solver_qualified',True)]:
            with self.assertRaises(ValueError):e.select(synthetic()|{key:value})
    def test_all14_required(self):
        value=synthetic();value['local']['cases'].pop()
        with self.assertRaises(ValueError):e.select(value)
        value=synthetic();value['local']['entries_audited']=349
        with self.assertRaises(ValueError):e.select(value)
    def test_frozen_helper_identities_read_only(self):
        for path,sha in e.PINS.items():self.assertEqual(e.identity(e.read(path))['sha256'],sha)

if __name__=='__main__':unittest.main()


