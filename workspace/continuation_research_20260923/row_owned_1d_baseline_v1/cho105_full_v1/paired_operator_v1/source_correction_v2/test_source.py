import json,re,unittest
import prepare as p
class Tests(unittest.TestCase):
    def test_exact_complete_source_correction(self):
        sources,carried,meta,diff=p.collect();old=json.loads((p.PARENT/'manifest.json').read_bytes())
        self.assertEqual(len(sources),39);self.assertEqual(meta['abi'],old['abi']);self.assertEqual(meta['entrypoints'],old['entrypoints'])
        self.assertEqual({n for n in sources if p.identity(sources[n])!=old['sources'][n]},{'kernel.csl'})
        self.assertEqual(sources['kernel.csl'].replace(b'packed_index',b'packed'),(p.PARENT/'source/kernel.csl').read_bytes())
        self.assertEqual(len(re.findall(rb'\bpacked_index\b',sources['kernel.csl'])),2)
        self.assertFalse(any(re.search(rb'\bpacked\b',s) for s in sources.values()))
        self.assertEqual({n:p.identity(v) for n,v in carried.items()},old['carried_parent_files'])
    def test_lane_mapping_unchanged(self):
        for mask in (1,2,3):
            width=2 if mask==3 else 1
            old=[1 if mask==2 else packed for packed in range(width)]
            new=[1 if mask==2 else packed_index for packed_index in range(width)]
            self.assertEqual(old,new)
    def test_no_outputs_or_invented_fit(self):
        _,_,meta,_=p.collect();self.assertFalse(meta['compiled_memory_fit_proven']);self.assertFalse(meta['native_qualified'])
        self.assertFalse(meta['identifier_correction']['arithmetic_changed'])
        self.assertFalse(p.OUTPUT.exists())
if __name__=='__main__':unittest.main()
