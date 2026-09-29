"""Synthetic two-atom histories/states only; no real source data."""
import copy
import io
import unittest
import numpy as np
import source_history as subject
from source_state import State


def fixture(step=997,previous=None):
    ids=np.array([1,2],dtype=np.int64);types=np.array([1,2],dtype=np.int64)
    sp=np.array([[1,2,3,4],[5,6,7,8]],dtype=float) if previous is None else previous.s_post.copy()
    tp=np.array([[-1,-2,-3,-4],[-5,-6,-7,-8]],dtype=float) if previous is None else previous.t_post.copy()
    sf=np.array([-.5,-1.]);tf=np.array([-.5,-.5]);q=np.array([.25,-.25])
    so=np.column_stack((sf,sp[:,:3]));to=np.column_stack((tf,tp[:,:3]))
    h=subject.History(step,'1',ids.copy(),sp,tp,so,to)
    s0=4*(sp[:,0]+sp[:,2])-(6*sp[:,1]+sp[:,3]);t0=tp[:,2]+3*(tp[:,0]-tp[:,1])
    meta={**subject.FIXED_META,'timestep':str(step),'fix_id':'1','box_origin':'0 0 0',
          'cell_a':'31 0 0','cell_b':'0 31 0','cell_c':'0 0 31','periodic':'1 1 1','triclinic':'0',
          'cutoff_lower':'0','cutoff_upper':'10','solver_tolerance':'1e-6','max_iterations':'400',
          'history_depth':'4','matvecs_s':'3','matvecs_t':'2','n_atoms':'2','n_offdiag_entries':'1'}
    v=np.column_stack((np.array([1.,2.]),np.full(2,4.),np.ones(2),np.array([1.,2.]),
        np.ones(2),np.ones(2),np.array([-1.,-2.]),-np.ones(2),s0,t0,sf,tf,q))
    p=subject.AtomPrefix(meta,ids,types,v,np.eye(3)*31,np.zeros(3))
    state=State(step,((0.,31.),)*3,{i:(typ,x,1.,1.,charge,0.,0.,0.) for i,typ,x,charge in ((1,1,1.,.25),(2,2,2.,-.25))})
    return p,h,state


def history_text(h):
    lines=['WAFERQEQ_QEQ_HISTORY 1','lammps_commit '+subject.COMMIT,'timestep '+str(h.timestep),
        'fix_id '+h.fix_id,'capture_window 997 1016','history_depth 4','n_atoms 2',subject.HISTORY_HEADER]
    for i,tag in enumerate(h.ids):
        values=np.r_[h.s_pre[i],h.t_pre[i],h.s_post[i],h.t_post[i]]
        lines.append(str(tag)+' '+' '.join(format(v,'.17g') for v in values))
    return '\n'.join(lines+['end'])+'\n'


def prefix_text(p):
    lines=['WAFERQEQ_QEQ_SYSTEM 1']+[f'{k} {v}' for k,v in p.metadata.items()]+[subject.ATOM_HEADER]
    for i,tag in enumerate(p.ids):lines.append(f'{tag} {p.types[i]} '+' '.join(format(v,'.17g') for v in p.values[i]))
    return '\n'.join(lines+['offdiag tag_i tag_j dx dy dz value','EDGE SECTION INTENTIONALLY NOT PARSED'])+'\n'


def dump_text(steps):
    lines=[]
    for step in steps:
        lines+=['ITEM: TIMESTEP',str(step),'ITEM: NUMBER OF ATOMS','2','ITEM: BOX BOUNDS pp pp pp',
                '0 31','0 31','0 31','ITEM: ATOMS id type x y z q vx vy vz',
                '1 1 1 1 1 0.25 0 0 0','2 2 2 1 1 -0.25 0 0 0']
    return '\n'.join(lines)+'\n'


def thermo(elapsed='1.0'):
    lines=[' '.join(subject.THERMO)]
    for step in (*range(0,1001,100),1016):lines.append(f'{step} 2 300 -1 1 0 1 1 29791')
    return '\n'.join(lines+[f'Loop time of {elapsed} on 1 procs for 1016 steps with 2 atoms'])+'\n'


class Tests(unittest.TestCase):
    def test_parse_prefix_and_history_roundtrip(self):
        p,h,state=fixture();pp=subject.parse_atom_prefix(io.StringIO(prefix_text(p)));hh=subject.parse_history(io.StringIO(history_text(h)))
        result=subject.validate_frame(pp,hh,state)
        self.assertEqual(result['predictors']['s']['exact_bit_matches'],2)
        self.assertFalse(result['offdiagonal_inventory_checked'])
        self.assertFalse(result['source_true_residual_checked'])
        self.assertEqual(result['charge_sum_abs'],0)

    def test_exact_consecutive_history(self):
        p,h,state=fixture();p2,h2,state2=fixture(998,h)
        self.assertTrue(subject.validate_frame(p2,h2,state2,h)['consecutive_link_checked'])
        for field in ('s_post','t_post'):
            bad=copy.deepcopy(h);getattr(bad,field)[0,1]+=1e-8
            with self.assertRaises(ValueError):subject.validate_frame(p2,h2,state2,bad)

    def test_predictor_shift_final_identity_and_charge_corruptions(self):
        changes=[lambda p,h:setattr(h,'timestep',996),lambda p,h:h.s_pre.__setitem__((0,0),100),
            lambda p,h:h.s_post.__setitem__((0,1),123),lambda p,h:h.t_post.__setitem__((0,0),123),
            lambda p,h:p.values.__setitem__((0,12),.3),lambda p,h:p.values.__setitem__((0,7),1),
            lambda p,h:p.metadata.__setitem__('matvecs_s','400')]
        for mutate in changes:
            p,h,state=fixture();mutate(p,h)
            with self.assertRaises(ValueError):subject.validate_frame(p,h,state)

    def test_history_bad_headers_truncation_duplicates_and_nonfinite(self):
        _,h,_=fixture();text=history_text(h)
        variants=[text.replace('HISTORY 1','HISTORY 2'),text.replace('history_depth 4','history_depth 3'),
            text.replace('capture_window 997 1016','capture_window 997 1017'),text.rsplit('end',1)[0],
            text+'extra\n',text.replace('\n2 5','\n1 5'),text.replace('1 1 2 3 4','1 nan 2 3 4')]
        for bad in variants:
            with self.assertRaises(ValueError):subject.parse_history(io.StringIO(bad))

    def test_atom_prefix_strict_and_scope(self):
        p,_,_=fixture();text=prefix_text(p)
        for bad in [text.replace('n_atoms 2','n_atoms 3'),text.replace('external_field 0','external_field 1'),
                    text.replace('fix_id 1','fix_id 1\nfix_id 1'),text.replace('1 1 1 4','1 1 inf 4')]:
            with self.assertRaises(ValueError):subject.parse_atom_prefix(io.StringIO(bad))

    def test_matched_states_and_old_checkpoints(self):
        text=dump_text(subject.OBSERVATIONS);old=dump_text((0,1000))
        states,result=subject.compare_observables(text,text,old,2)
        self.assertEqual((len(states),result['frames']),(21,21))
        self.assertFalse(result['thermostat_state_identity_claim'])
        with self.assertRaises(ValueError):subject.compare_observables(text,text.replace('0.25','0.2',1),old,2)
        with self.assertRaises(ValueError):subject.compare_observables(text,text,old.replace('0.25','0.2',1),2)

    def test_thermo_order_completion_and_matched_observations(self):
        a=thermo();b=thermo('2.0')
        result=subject.compare_thermo(a,a,'',b,b,'',2)
        self.assertEqual(result['thermo_records'],12)
        self.assertNotEqual(result['stock_loop_seconds'],result['exporter_loop_seconds'])
        for bad in [a.replace('1016 2','1015 2'),a.replace('1016 steps','1015 steps'),a+'ERROR: x\n',a.replace('300 -1','nan -1',1)]:
            with self.assertRaises(ValueError):subject.parse_temporal_thermo(bad,2)
        with self.assertRaises(ValueError):subject.compare_thermo(a,a,'x',b,b,'',2)


if __name__=='__main__':unittest.main()
