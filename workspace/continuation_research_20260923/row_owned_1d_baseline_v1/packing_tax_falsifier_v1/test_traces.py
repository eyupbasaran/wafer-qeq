import copy, unittest
import numpy as np
import traces as t

def fixture(owner=480):
    local=np.zeros((25,4),dtype='<u4');far=np.zeros((26,4),dtype='<u4')
    def setbit(a,i,j):a[i,j//32]|=np.uint32(1<<(j%32))
    y=owner//40
    for j in (0,1,2,31,32,63,64,95,96,119):setbit(local,y,j)
    for sy in (0,3,24):
        if sy==y:continue
        for j in (0,32,64,96,119):setbit(local,sy,j)
        for j in (1,32,63,95,119):setbit(far,sy,j)
    for j in (0,31,64,119):setbit(far,y,j)
    for j in (1,32,96):setbit(far,25,j)
    prefix=np.r_[0,np.cumsum(t.bits(local).sum(axis=1))].astype('<u2')
    return local,far,prefix

class Tests(unittest.TestCase):
    def test_both_widths_multiword_oracle_and_poison(self):
        for rhs in (1,2):
            inp,exp=t.construct(*fixture(),480,rhs,rhs)
            got=t.scalar_replay(inp)
            for key in exp:np.testing.assert_array_equal(got[key],exp[key])
            if rhs==1:self.assertTrue(np.all(got['compact_bits'][:,1]==t.POISON))
            self.assertEqual(len(inp['source_order']),24)
    def test_zero_sign_only_owner_canonicalization(self):
        inp,exp=t.construct(*fixture(owner=0),0,2,1)
        self.assertEqual(inp['own_row_precanonical_echo'][0,0],0x80000000)
        self.assertEqual(inp['own_row_bits'][0,0],0)
        self.assertEqual(exp['compact_bits'][0,0],0)
    def test_tail_and_header_tampering_rejected(self):
        a,b,c=fixture();a[0,3]|=np.uint32(1<<24)
        with self.assertRaisesRegex(ValueError,'tail'):t.construct(a,b,c,480,1,1)
        inp,_=t.construct(*fixture(),480,2,2);inp['incoming_bits'][0,0]^=np.uint32(1<<14)
        with self.assertRaisesRegex(ValueError,'header'):t.scalar_replay(inp)
    def test_rank_and_inactive_tampering_rejected(self):
        a,b,c=fixture();c[-1]+=1
        with self.assertRaisesRegex(ValueError,'rank'):t.construct(a,b,c,480,1,1)
        inp,_=t.construct(*fixture(),480,1,1);inp['own_row_bits'][0,1]=0
        with self.assertRaisesRegex(ValueError,'Inactive'):t.scalar_replay(inp)
    def test_bands_follow_source_stage_order(self):
        self.assertEqual(t.band_order(12)[:6],[11,13,10,14,9,15])
        self.assertEqual(t.band_order(0),list(range(1,25)))
        self.assertEqual(t.band_order(24),list(range(23,-1,-1)))
    def test_selection_dedup_ties_and_lower_median(self):
        rows=[dict(owner=i,membership_positions_scanned=i//2,entries_copied=0,compact_slots=1,max_incident_link_words_rhs2=1) for i in range(6)]
        chosen=t.select(rows)
        self.assertEqual([r['owner'] for r in chosen],[4,0,2])
        self.assertEqual(chosen[1]['selection_rules'],['max_compact','max_incident_link_rhs2'])
    def test_transit_and_local_words_not_confused(self):
        inp,exp=t.construct(*fixture(),480,2,1)
        got=t.scalar_replay(inp)
        np.testing.assert_array_equal(got['forward_bits'][0],exp['forward_bits'][0])
        self.assertNotEqual(int(got['forward_bits'][0,1]),int(got['compact_bits'][0,0]))
    def test_epochs_differ_and_payload_padding_checked(self):
        inp,a=t.construct(*fixture(),480,1,1);_,b=t.construct(*fixture(),480,1,2)
        self.assertFalse(np.array_equal(a['compact_bits'],b['compact_bits']))
        inp['incoming_bits'][0,-1]=0
        with self.assertRaisesRegex(ValueError,'poison'):t.scalar_replay(inp)
    def test_declared_scope_remains_local(self):
        plan=(t.HERE/'PLAN.md').read_text(encoding='utf8')
        self.assertIn('not a formal lower bound',plan)
        self.assertIn('No RLE',plan)

if __name__=='__main__':unittest.main()
