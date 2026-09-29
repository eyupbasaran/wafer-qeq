import copy,unittest
import schedule as s
def fixture(ks=2,kt=3):
    g=dict(round=0,solves={},fresh={});counter=0
    for i,(rhs,k) in enumerate((('s',ks),('t',kt))):
        counter+=1;initial=dict(source_H_call=counter);H=[]
        for _ in range(k):counter+=1;H.append(dict(source_H_call=counter))
        g['solves'][rhs]=dict(event=i,updates=k,budget=400,H=H,initial_H=initial,initial_H_elided=False)
    counter+=1;c=dict(round=0,accepted=True,H=dict(source_H_call=counter))
    return [g],[c],list(range(1,counter+1))
class Tests(unittest.TestCase):
    def test_both_paid_initials_and_unequal_tail(self):
        g,c,ids=fixture();r=s.build(g,c,ids);self.assertEqual(r['counts']['useful_H_products'],8);self.assertEqual(r['counts']['true_two_RHS_matrix_traversals'],5)
        self.assertEqual(r['H_traversals'][0]['stage'],'group0:initial_Hx');self.assertEqual(len(r['H_traversals'][0]['lanes']),2)
        self.assertEqual([x['rhs'] for x in r['H_traversals'][-2]['lanes']],['t'])
        self.assertFalse(r['guard_phases']['included_in_mathematical_SUM']);self.assertEqual(r['guard_phases']['conditional_three_H_protocol_collectives'],15)
    def test_warm_initial_adds_no_sum(self):
        g,c,ids=fixture();warm=s.build(g,c,ids);old,_=s.base();cold=copy.deepcopy(g)
        for x in cold[0]['solves'].values():x.pop('initial_H');x['initial_H_elided']=True
        r=old.build(cold,c)
        self.assertEqual(warm['scalar_phases'],r['scalar_phases']);self.assertEqual(warm['counts']['useful_H_products'],r['counts']['useful_H_products']+2)
    def test_zero_updates_still_pay_initial_products(self):
        g,c,ids=fixture(0,0);r=s.build(g,c,ids);self.assertEqual(r['counts']['useful_H_products'],3);self.assertEqual(r['counts']['true_two_RHS_matrix_traversals'],2)
    def test_refinement_matches_by_group_not_previous_tail(self):
        g,c,ids=fixture();c[0]['accepted']=False;last=max(ids)
        g.append(dict(round=1,solves={'t':dict(event=5,updates=1,budget=397,H=[dict(source_H_call=last+3)],initial_H_elided=True)},fresh={'s':dict(event=3,disposition='EXACT_ZERO',H=dict(source_H_call=last+1)),'t':dict(event=4,disposition='ACTIVE',H=dict(source_H_call=last+2))}))
        c.append(dict(round=1,accepted=True,H=dict(source_H_call=last+4)))
        r=s.build(g,c,range(1,last+5));p=next(x for x in r['H_traversals'] if x['stage']=='group1:update1:H');self.assertEqual([x['rhs'] for x in p['lanes']],['t'])
    def test_missing_duplicate_and_cold_elision_rejected(self):
        for fault in ('missing','duplicate','elision'):
            g,c,ids=fixture()
            if fault=='missing':g[0]['solves']['s'].pop('initial_H')
            if fault=='duplicate':g[0]['solves']['t']['initial_H']=g[0]['solves']['s']['initial_H']
            if fault=='elision':g[0]['solves']['s']['initial_H_elided']=True
            with self.assertRaises(ValueError):s.build(g,c,ids)
    def test_source_never_imports_solver_or_runs_real_case(self):
        text=s.raw(s.__file__).decode();self.assertNotIn('import adapter',text);self.assertNotIn('import core',text);self.assertNotIn('subprocess',text);self.assertNotIn('spsolve',text)
if __name__=='__main__':unittest.main(verbosity=2)
