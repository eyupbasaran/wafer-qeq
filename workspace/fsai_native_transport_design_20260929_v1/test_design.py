"""Separate structural checks of generated schedules and finite protocol tests."""
from collections import Counter
from copy import deepcopy
import json
import time
import unittest
from pathlib import Path
from protocol_model import Gather,packet,execute

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
TOPO=ROOT/'fsai_cho_feasibility_20260929_v1/native_feasibility/topology-capture-v1/stdout.txt'

def validate(groups,expected,rectangles=False):
    flat=[tuple(e) for group in groups for e in group]
    if Counter(flat)!=Counter(expected):raise ValueError('Exact original pair census')
    for group in groups:
        used=set();boxes=[]
        for source,dest in group:
            if not 0<=source<35 or not 0<=dest<35 or source==dest:raise ValueError('Owner range')
            if source in used or dest in used:raise ValueError('Conflicting endpoint')
            used.update((source,dest))
            if rectangles:
                # Separate arithmetic, not schedule.box or the first-fit generator.
                a,b=sorted((source%5,dest%5));c,d=sorted((source//5,dest//5))
                for w,x,y,z in boxes:
                    if not(b<w or x<a or d<y or z<c):raise ValueError('Overlapping rectangles')
                boxes.append((a,b,c,d))

class DesignTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.t=json.loads(TOPO.read_bytes())
        cls.s=json.loads((HERE/'SCHEDULES.json').read_bytes())['variants']

    def test_all_pair_census_and_exclusions(self):
        for name,variant in self.s.items():
            for kind in ('G','GT'):
                expected=[(r['source'],r['destination']) for r in self.t[kind]['directed_pair_serial_proposal']]
                validate(variant[kind+'_phases'],expected,name=='rectangle')

    def test_reverse_symmetry(self):
        for variant in self.s.values():
            for g,t in zip(variant['G_phases'],variant['GT_phases'],strict=True):
                self.assertEqual(t,[[d,s] for s,d in g])

    def test_role_tables(self):
        for v in self.s.values():
            for phase,group in enumerate(v['G_phases']):
                self.assertEqual(v['phase_expected_pairs_u16'][phase],len(group))
                actual=set()
                for owner,row in enumerate(v['per_owner_G_role_peer_u16']):
                    word=row[phase];self.assertLess(word,256);role=word>>6;peer=word&63
                    if role==0:self.assertEqual(peer,63)
                    elif role==1:actual.add((owner,peer));self.assertEqual(v['per_owner_G_role_peer_u16'][peer][phase],128|owner)
                    else:self.assertEqual(role,2);self.assertEqual(v['per_owner_G_role_peer_u16'][peer][phase],64|owner)
                self.assertEqual(actual,{tuple(x) for x in group})

    def test_demand_words_and_fresh_GT_operands(self):
        for v in self.s.values():
            for kind,epoch,base in (('G',1,0x3f000000),('GT',2,0x3f800000)):
                words=[base+i for i in range(105)]
                for reverse in (False,True):
                    m=execute(v[kind+'_phases'],epoch,4 if kind=='G' else 5,1,words,reverse)
                    for row in self.t[kind]['owners']:
                        for col in row['remote_columns']+row['local_columns']:
                            self.assertEqual(m.cache[row['owner']][col],words[col])

    def test_structural_corruptions_rejected(self):
        expected=[(r['source'],r['destination']) for r in self.t['G']['directed_pair_serial_proposal']]
        good=self.s['endpoint']['G_phases']
        missing=deepcopy(good);missing[0].pop()
        with self.assertRaises(ValueError):validate(missing,expected)
        duplicate=deepcopy(good);duplicate.append([duplicate[0][0]])
        with self.assertRaises(ValueError):validate(duplicate,expected)
        with self.assertRaises(ValueError):validate([[[0,1],[1,2]]],[(0,1),(1,2)])
        with self.assertRaises(ValueError):validate([[[0,6],[1,5]]],[(0,6),(1,5)],True)

    def test_invalid_tags_and_payload_rejected(self):
        good=packet(1,4,0,0,0,1,[0x3f800000]*3)
        corrupt=[]
        for index,mask in ((0,1),(0,1<<10),(0,1<<16),(1,1),(1,1<<8),(1,1<<16)):
            row=list(good);row[index]^=mask;corrupt.append(row)
        corrupt += [good[:-1],good+[0],good[:2]+[0x7f800000,0,0]]
        for row in corrupt:
            m=Gather([[[0,1]]],1,4,0,[0]*105);m.begin(0)
            self.assertFalse(m.receive(1,row))
            self.assertEqual(m.seen[1],{1})
            m.send_done(0);m.join()
            with self.assertRaises(ValueError):m.finish()

    def test_callback_and_lifetime_guards(self):
        m=Gather([[[0,1]]],1,4,0,[0]*105);m.begin(0)
        with self.assertRaises(ValueError):m.join()
        with self.assertRaises(ValueError):m.begin(1)
        with self.assertRaises(ValueError):m.send_done(1)
        m.send_done(0)
        with self.assertRaises(ValueError):m.send_done(0)
        m.receive(1,packet(1,4,0,0,0,1,[0,0,0]))
        with self.assertRaises(ValueError):m.receive(1,packet(1,4,0,0,0,1,[0,0,0]))
        with self.assertRaises(ValueError):m.begin(1)
        m.join()
        with self.assertRaises(ValueError):m.join()
        m.finish()
        with self.assertRaises(ValueError):m.begin(0)

    def test_epoch_bounds(self):
        for epoch in (0,403,65536):
            with self.assertRaises(ValueError):packet(epoch,4,0,0,0,1,[0]*3)
        self.assertEqual(len(packet(402,5,219,1,34,0,[0]*3)),5)

    def test_bad_packet_does_not_skip_later_traffic(self):
        m=Gather([[[0,1]],[[2,3]]],1,4,0,[0]*105)
        m.begin(0);m.send_done(0)
        self.assertFalse(m.receive(1,packet(2,4,0,0,0,1,[0]*3)))
        m.join();m.begin(1);m.send_done(2)
        self.assertTrue(m.receive(3,packet(1,4,1,0,2,3,[0]*3)))
        m.join()
        self.assertEqual(len(m.joins),2)
        with self.assertRaises(ValueError):m.finish()

    def test_empty_demand_and_max_star(self):
        m=execute([],1,4,0,[0]*105);self.assertTrue(m.done)
        groups=[[[0,x]] for x in range(1,35)]
        validate(groups,[(0,x) for x in range(1,35)])
        self.assertTrue(execute(groups,1,4,0,[0]*105).done)

if __name__=='__main__':
    start=time.monotonic()
    result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(DesignTests))
    payload=dict(status='PASS_LOCAL_STRUCTURAL_PROTOCOL_MODEL' if result.wasSuccessful() else 'FAIL',
        tests=result.testsRun,failures=[(str(t),err) for t,err in result.failures],
        errors=[(str(t),err) for t,err in result.errors],wall_seconds=time.monotonic()-start,
        native_execution=False,independent_author=False,
        limitations=['Expected-event model, not SDK task22 activation provenance proof',
          'No fabric routing/arbitration/deadlock emulation','No receive-header corruption safety',
          'Opaque payload routing only; no factor arithmetic or QEq acceptance'])
    with (HERE/'PROTOCOL_MODEL_TESTS.json').open('x',encoding='utf-8') as f:json.dump(payload,f,indent=2);f.write('\n')
    raise SystemExit(0 if result.wasSuccessful() else 2)
