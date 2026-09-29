"""Tiny index/traffic tests only: never opens or constructs production mappings."""
import copy
import itertools
import unittest
import numpy as np
import analyze as a


class PackingTests(unittest.TestCase):
    def test_both_address_streams_must_be_contiguous(self):
        self.assertEqual(a.copy_runs([0,1,2],[4,5,6]),1)
        self.assertEqual(a.copy_runs([0,1,2],[4,6,7]),2)
        self.assertEqual(a.copy_runs([0,2,3],[4,5,6]),2)
        self.assertEqual(a.copy_runs([0,2,3],[4,5,7]),3)
        self.assertEqual(a.copy_runs(np.array([],dtype='i8'),np.array([],dtype='i8')),0)
        self.assertEqual(a.copy_runs([7],[2]),1)

    def test_stride_two_is_not_strict_contiguous(self):
        self.assertEqual(a.copy_runs([1,2,3],[2,4,6]),3)
        self.assertEqual(a.copy_runs([1,2,3],[2,4,6],1,2),1)
        self.assertEqual(a.copy_runs([0,2,4],[1,2,3],2,1),1)
        self.assertEqual(a.copy_runs([0,2,6],[1,2,3],2,1),2)

    def test_index_rejections(self):
        for src,dst in (([0,0],[1,2]),([0,1],[2,1]),([-1],[0]),([1.5],[0]),([1],[0,1])):
            with self.assertRaises(ValueError):a.copy_runs(src,dst)
        with self.assertRaises(ValueError):a.copy_runs([0],[1],0,1)

    def test_packet_layout_identities_exhaustive_tiny(self):
        # Three closed per-entry actions, no skipped/unused packet word.
        for n in range(5):
            for actions in itertools.product((1,2,3),repeat=n):
                v=np.asarray(actions,dtype='u1');local=(v&1)!=0;forward=(v&2)!=0
                localruns=a.true_runs(local);forwardruns=a.true_runs(forward)
                for rhs in (1,2):
                    for stride in (rhs,2):
                        got=a.packet_copy_counts(local,forward,rhs,stride,prefix=9)
                        strict=int(local.sum()) if rhs==1 and stride==2 else localruns
                        self.assertEqual(got,[strict,localruns,forwardruns,forwardruns])

    def test_initial_pack_layout_identities_exhaustive_tiny(self):
        for n in range(6):
            for bits in itertools.product((False,True),repeat=n):
                v=np.asarray(bits,dtype=bool)
                for rhs in (1,2):
                    for stride in (rhs,2):
                        strict=int(v.sum()) if rhs==1 and stride==2 else a.true_runs(v)
                        self.assertEqual(a.initial_copy_counts(v,rhs,stride),[strict,a.true_runs(v)])

    def test_dense_directional_link_manual_census(self):
        # Six owners x three values =18 values, full gather=18*5=90 words.
        incoming=np.full((6,2),9,dtype='i8')
        for owner in range(6):incoming[owner,owner//3]=0
        for rhs in (1,2):
            links,base=a.directional_links(incoming,3,2,3,rhs)
            self.assertEqual(len(links),14)
            self.assertEqual(sum(base.values()),90*rhs)
            self.assertEqual(sum(links.values()),90*rhs+6) # Six nonempty vertical packets.
            self.assertEqual(max(links.values()),9*rhs+1)
            self.assertEqual(links[(0,1)],3*rhs)
            self.assertEqual(links[(1,0)],6*rhs)

    def test_empty_and_asymmetric_vertical_links(self):
        incoming=np.zeros((6,2),dtype='i8')
        links,base=a.directional_links(incoming,3,2,3,1)
        self.assertEqual(sum(links.values()),36)
        self.assertEqual(links[(0,3)],0)
        incoming[3,0]=2;incoming[0,1]=7
        links,_=a.directional_links(incoming,3,2,3,2)
        self.assertEqual(links[(0,3)],5)
        self.assertEqual(links[(3,0)],15)
        incoming[0,0]=1
        with self.assertRaises(ValueError):a.directional_links(incoming,3,2,3,1)

    def test_empty_summary_and_joint_runs(self):
        self.assertEqual(a.summary([]),dict(count=0,min=None,median=None,max=None,sum=0))
        self.assertEqual(a.action_runs(np.array([1,1,3,2,2],dtype='u1')),3)

    def test_audit_prerequisite_exact_join(self):
        pin=dict(bytes=123,sha256=a.EXPECTED)
        good=dict(status='PASS_INDEPENDENT_SAVED_STRUCTURAL_AUDIT',plan_sha256=a.PLAN_SHA,
                  cases=[dict(name=n) for n in a.NAMES],
                  input_files={str(a.SCREEN/'result.json'):pin})
        self.assertIs(a.require_audit(good,pin),good)
        for key,value in (('status','FAIL'),('plan_sha256','0'*64),('cases',[]),('input_files',{})):
            bad=copy.deepcopy(good);bad[key]=value
            with self.assertRaises(ValueError):a.require_audit(bad,pin)


if __name__=='__main__':unittest.main(verbosity=2)
