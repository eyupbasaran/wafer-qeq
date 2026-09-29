import json,re,unittest
import derive as d

class SourceScope(unittest.TestCase):
    def setUp(self):
        self.sources={a:(d.PARENT/a/'source/kernel.csl').read_text() for a in ('dense','sparse')}
    def test_parents_and_exact_reversal(self):
        for arm,source in self.sources.items():
            raw=(d.PARENT/arm/'manifest.json').read_bytes()
            self.assertEqual(d.ident(raw)['sha256'],d.PINS[arm])
            candidate,changes=d.transform(source,arm)
            self.assertEqual(len(changes),1 if arm=='dense' else 3)
            for change in reversed(changes):candidate=candidate.replace(change['new'],change['old'],1)
            self.assertEqual(candidate,source)
    def test_only_target_functions_change(self):
        for arm,source in self.sources.items():
            candidate,changes=d.transform(source,arm)
            changed={'validate_matrix'}|({'transport_setup','copy_group'} if arm=='sparse' else set())
            names=re.findall(r'^fn (\w+)\(',source,re.M)
            for name in names:
                if name not in changed:self.assertEqual(d.function(candidate,name),d.function(source,name),name)
    def test_metadata_is_never_mutated(self):
        names=('csr_values','csr_columns','csr_rowptr','owner_tag','local_masks','farther_masks',
            'descriptor_words','descriptor_offsets','rank_prefix','incoming_counts','outgoing_counts')
        for arm,source in self.sources.items():
            candidate,_=d.transform(source,arm)
            for name in names:
                self.assertIsNone(re.search(r'\b'+name+r'\s*\[[^\]\n]*\]\s*(?:\+=|-=|\|=|&=|=(?!=))',candidate),name)
    def test_final_normality_scan_still_gates_rows(self):
        candidate,_=d.transform(self.sources['sparse'],'sparse')
        finish=d.function(candidate,'transport_finish');gather=d.function(candidate,'finish_gather')
        self.assertIn('!regular(@bitcast(f32, compact_bits[j]))',finish)
        self.assertIn('(valid_bits[j / 32] & bit(j)) == 0',finish)
        self.assertLess(gather.index('transport_finish();'),gather.index('if (status[2] == 0) { complete_rows(); }'))
        copy=d.function(candidate,'copy_group')
        self.assertLess(copy.index('!range_available(dest, count)'),copy.index('copy_run('))
        self.assertLess(copy.index('copy_run('),copy.index('mark_range(dest, count)'))
        self.assertIn('destination_base != 0 or destination_words != VECTOR_SIZE',copy)
        self.assertIn('status[28] += @as(u32, count)',copy)
    def test_fixture_and_initializers_are_not_changed(self):
        for arm in self.sources:
            m=json.loads((d.PARENT/arm/'manifest.json').read_bytes())
            self.assertEqual(len(m['sources']),1004)
            self.assertEqual(m['fixture']['sha256'],'a5dcd623cff8c0e24969ea3aac0018ee5eb82a41ce7d8e3ad39f377c5d72da8b')
            self.assertEqual(len(m['initializers']),4000 if arm=='dense' else 11000)
    def test_unsupported_source_is_rejected(self):
        with self.assertRaises(ValueError):
            d.transform(self.sources['sparse'].replace(d.STORE_AFTER,'/* different store */'),'sparse')

if __name__=='__main__':unittest.main()
