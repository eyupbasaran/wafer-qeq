import copy,unittest
import schedule as s
def fixture(ks=2,kt=3):
    counter=0
    def hs(k):
        nonlocal counter
        rows=[]
        for _ in range(k):counter+=1;rows.append(dict(source_H_call=counter))
        return rows
    g=dict(round=0,solves={rhs:dict(event=i,updates=k,budget=400,H=hs(k),initial_H_elided=True) for i,(rhs,k) in enumerate((('s',ks),('t',kt)))},fresh={})
    counter+=1;c=dict(round=0,accepted=True,H=dict(source_H_call=counter))
    return [g],[c],list(range(1,counter+1))
class Tests(unittest.TestCase):
    def test_unequal_freezes_lane(self):
        g,c,ids=fixture();r=s.build(g,c,ids);self.assertEqual(r['counts']['useful_H_products'],6);self.assertEqual(r['counts']['true_two_RHS_matrix_traversals'],4)
        p=next(p for p in r['H_traversals'] if p['stage']=='group0:update3:H');self.assertEqual([x['rhs'] for x in p['lanes']],['t'])
    def test_equal_lanes(self):
        g,c,ids=fixture(2,2);r=s.build(g,c,ids);self.assertEqual(r['counts']['H_active_width_counts'],{2:2,1:1})
    def test_zero_update_initials_still_initialize(self):
        g,c,ids=fixture(0,0);r=s.build(g,c,ids);self.assertEqual(r['counts']['useful_scalar_SUM_lanes'],16);self.assertEqual(r['counts']['paired_mathematical_SUM_phases'],13)
    def test_exact_zero_and_exhausted_replacement(self):
        g,c,ids=fixture();c[0]['accepted']=False;last=max(ids)
        g.append(dict(round=1,solves={},fresh={'s':dict(event=4,disposition='EXACT_ZERO',H=dict(source_H_call=last+1)),'t':dict(event=5,disposition='BUDGET_EXHAUSTED')}))
        c.append(dict(round=1,accepted=True,H=dict(source_H_call=last+2)))
        r=s.build(g,c,range(1,last+3));self.assertEqual(r['groups'][1]['paired_ordinary_traversals'],0)
        self.assertEqual(r['groups'][1]['dispositions']['t'],'BUDGET_EXHAUSTED')
    def test_unrecorded_or_duplicate_H_rejected(self):
        g,c,ids=fixture()
        with self.assertRaises(ValueError):s.build(g,c,ids+[99])
        g[0]['solves']['t']['H'][0]=g[0]['solves']['s']['H'][0]
        with self.assertRaises(ValueError):s.build(g,c,ids)
    def test_premature_acceptance_and_wrong_branch_rejected(self):
        g,c,ids=fixture();g.append(dict(round=1,solves={},fresh={'s':dict(event=4,disposition='ACTIVE'),'t':dict(event=5,disposition='BUDGET_EXHAUSTED')}));c.append(dict(round=1,accepted=True,H=dict(source_H_call=7)))
        with self.assertRaises(ValueError):s.build(g,c)
        c[0]['accepted']=False
        with self.assertRaises(ValueError):s.build(g,c)
    def test_no_solver_imports_or_execution(self):
        text=s.Path(s.__file__).read_text();self.assertNotIn('import adapter',text);self.assertNotIn('import core',text);self.assertNotIn('importlib',text);self.assertNotIn('subprocess',text)
if __name__=='__main__':unittest.main(verbosity=2)
