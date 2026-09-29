"""Tiny counter/grammar tests; no scientific arrays or real trajectory replay."""
import ast
import copy
from pathlib import Path
import unittest
import ledger as l


def catalog():
    return {
      'auxiliary_charge_setup':[dict(sums=['a']),dict(sums=['b']),dict(sums=['c'])],
      'auxiliary_initialization':[dict(sums=['bnorm','rho'])],
      'auxiliary_update':[dict(sums=['curvature']),dict(sums=['newrho'])],
      'fresh_auxiliary_residual':[dict(sums=['rho0'])],
      'charge_reconstruction':[dict(sums=['sum_s','sum_t'])],
      'projected_checkpoint':[dict(sums=['q1']),dict(sums=['q2']),dict(sums=['g1']),dict(sums=['g2']),dict(sums=['norm','charge','abscharge'])],
    }


def fixture():
    counts=dict(auxiliary={},charge={},extra={});records=[];updates=dict(s=0,t=0)
    def add(group,key,n):counts[group][key]=counts[group].get(key,0)+n
    def event(kind,label,metadata=None):
        before=copy.deepcopy(counts);e=dict(metadata or {},kind=kind,label=label)
        if kind=='prediction':
            for key,n in [('sum32_projection_initial',2),('sum32_recursive_denominator',1),('global_scalar_reductions_fp32',3)]:add('charge',key,n)
        elif kind=='solve':
            u=e['updates'];updates[e['rhs']]+=u
            for key,n in [('logical_sum_reductions',2+2*u),('initial_H_products',1),('krylov_H_products',u),('completed_updates',u),('pcg_invocations',1)]:add('auxiliary',key,n)
            e.update(status='INNER_CANDIDATE',budget=400,target_mode='SOURCE_ETA_1E6' if e['role']=='initial' else 'RHO_FRACTION_001')
        elif kind=='residual':
            add('auxiliary','logical_sum_reductions',1);add('auxiliary','fresh_residual_H_products',1)
            e['disposition']='ACTIVE'
        elif kind=='check':
            for key,n in [('sum32_projection_charge_checkpoint',2),('sum32_projection_replacement',2),('sum32_online_norm',1),('sum32_online_charge',1),('sum32_online_abs_charge',1),('global_scalar_reductions_fp32',7),('H32_checkpoint',1)]:add('charge',key,n)
            add('extra','reconstruction_reductions',2)
        e.update(counts_before=before,counts_after=copy.deepcopy(counts),cumulative_updates=dict(updates))
        records.append(e)
    event('prediction','predictor')
    for rhs,u in [('s',2),('t',3)]:event('solve',rhs+'-initial',dict(rhs=rhs,role='initial',round=0,updates=u))
    event('check','check-00',dict(round=0,accepted=False))
    for r in (1,2):
        before=copy.deepcopy(counts)
        for rhs in ('s','t'):
            event('residual',f'{rhs}-residual-{r:02d}',dict(rhs=rhs,round=r))
            event('solve',f'{rhs}-refine-{r:02d}',dict(rhs=rhs,role='refinement',round=r,updates=1))
        records.append(dict(kind='commit',label=f'round-{r:02d}',round=r,counts_before=before,
            counts_after=copy.deepcopy(counts),cumulative_updates=dict(updates),dispositions={'s':'ACTIVE','t':'ACTIVE'},
            counts_scope='entire_round_including_nested_residual_and_solve_events'))
        event('check',f'check-{r:02d}',dict(round=r,accepted=r==2))
    frame=dict(step=997,status='FIRST_ACCEPTED',history_committed=True,refinement_rounds=2,
        counts=counts,updates=updates,kernel_events=records,solves=[e for e in records if e['kind']=='solve'],checks=[e for e in records if e['kind']=='check'])
    return frame,records


class Tests(unittest.TestCase):
    def test_complete_frame_and_overlap(self):
        frame,records=fixture();r=l.frame_ledger(frame,records,catalog())
        self.assertEqual((r['ordinary_H'],r['accurate_H'],r['logical_scalar_sums'],r['prospective_sum_phases']),(15,7,64,49))
        self.assertEqual(r['phase_width_counts'],{1:37,2:9,3:3})
        self.assertEqual(r['event_metadata_count'],16)
        self.assertEqual(r['commit_events_not_double_counted'],2)
    def test_missing_nested_event_rejected(self):
        f,r=fixture();r.pop(4)
        with self.assertRaisesRegex(ValueError,'event order'):l.frame_ledger(f,r,catalog())
    def test_reordered_s_t_rejected(self):
        f,r=fixture();r[1],r[2]=r[2],r[1]
        with self.assertRaisesRegex(ValueError,'event order'):l.frame_ledger(f,r,catalog())
    def test_earlier_acceptance_rejected(self):
        f,r=fixture();r[3]['accepted']=True
        with self.assertRaisesRegex(ValueError,'First accepted'):l.frame_ledger(f,r,catalog())
    def test_commit_double_count_detected(self):
        f,r=fixture();commit=next(e for e in r if e['kind']=='commit')
        commit['counts_after']['auxiliary']['logical_sum_reductions']+=1
        with self.assertRaisesRegex(ValueError,'Commit overlaps'):l.frame_ledger(f,r,catalog())
    def test_wrong_commit_origin_rejected(self):
        f,r=fixture();commit=next(e for e in r if e['kind']=='commit');commit['counts_before']=r[0]['counts_before']
        with self.assertRaisesRegex(ValueError,'Commit starts'):l.frame_ledger(f,r,catalog())
    def test_noninteger_counter_rejected(self):
        f,r=fixture();r[0]['counts_after']['charge']['sum32_projection_initial']=True
        with self.assertRaises(ValueError):l.frame_ledger(f,r,catalog())
    def test_unknown_charge_sum_rejected(self):
        _,r=fixture();e=r[0];e['counts_after']['charge']['sum32_unreviewed']=1;e['counts_after']['charge']['global_scalar_reductions_fp32']+=1
        with self.assertRaisesRegex(ValueError,'Exact sum/H'):l.units(e,catalog())
    def test_zero_start_H_cannot_be_removed(self):
        _,r=fixture();e=r[5];e['counts_after']['auxiliary']['initial_H_products']-=1
        with self.assertRaisesRegex(ValueError,'Exact sum/H'):l.units(e,catalog())
    def test_fresh_residual_rho_cannot_be_removed(self):
        _,r=fixture();e=r[4];e['counts_after']['auxiliary']['logical_sum_reductions']-=1
        with self.assertRaisesRegex(ValueError,'Exact sum/H'):l.units(e,catalog())
    def test_unseen_residual_branch_unresolved(self):
        _,r=fixture();e=r[4];e['disposition']='EXACT_ZERO'
        with self.assertRaisesRegex(ValueError,'Only observed'):l.units(e,catalog())
    def test_counter_chain_detects_unpriced_sum(self):
        f,r=fixture();r[1]['counts_before']['auxiliary']['logical_sum_reductions']=1
        with self.assertRaisesRegex(ValueError,'Counter chain'):l.frame_ledger(f,r,catalog())
    def test_unknown_counter_decrease_rejected(self):
        e=dict(kind='residual',label='x',disposition='ACTIVE',counts_before=dict(auxiliary={'logical_sum_reductions':2},charge={},extra={}),counts_after=dict(auxiliary={'logical_sum_reductions':1},charge={},extra={}))
        with self.assertRaisesRegex(ValueError,'Monotone'):l.units(e,catalog())
    def test_reader_blocks_arrays_and_escape(self):
        for name in ('never-opened.npz','../outside.json'):
            with self.assertRaisesRegex(ValueError,'source/JSON'):l.Reader().raw(name)
    def test_aggregate_payload_counts(self):
        f,r=fixture();one=l.frame_ledger(f,r,catalog());a=l.aggregate([one,one])
        self.assertEqual(a['prospective_sum_phases'],98)
        self.assertEqual(sum(k*v for k,v in a['phase_width_counts'].items()),a['logical_scalar_sums'])
    def test_no_scientific_process_or_network_imports(self):
        allowed={'argparse','ast','collections','hashlib','json','pathlib','time'}
        for node in ast.walk(ast.parse(Path(l.__file__).read_text(encoding='utf8'))):
            if isinstance(node,ast.Import):
                for name in node.names:self.assertIn(name.name,allowed)
            elif isinstance(node,ast.ImportFrom):self.assertIn(node.module,allowed)
    def test_catalog_extraction_without_execution(self):
        c=l.source_catalog("raise RuntimeError('never execute')\nCATALOG={'x':[phase(['a','b'],'d')]}")
        self.assertEqual(c,{'x':[{'sums':['a','b'],'dependency':'d'}]})
        with self.assertRaises(ValueError):l.source_catalog("CATALOG={'x':[other(['a'],'d')]}")
    def test_frozen_common_catalog_consistency(self):
        reader=l.Reader();source=reader.raw('native_checkpoint_v1/phase_ledger/ledger.py').decode('utf8')
        c=l.source_catalog(source)
        self.assertEqual([len(p['sums']) for p in c['projected_checkpoint']],[1,1,1,1,3])
        self.assertEqual([len(p['sums']) for p in c['auxiliary_initialization']],[2])
        self.assertEqual([len(p['sums']) for p in c['auxiliary_update']],[1,1])


if __name__=='__main__':unittest.main(verbosity=2)
