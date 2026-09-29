"""Synthetic and source tests only for additive snapshot ABI4."""
import json
import unittest
import derive as d
import derive_snapshot as s

class SnapshotTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m,cls.old,cls.f=s.authenticated()
        cls.new,cls.nf,cls.edits=s.transform(cls.old,cls.f)
    def test_exact_reversal(self):
        f=d.text(self.nf)
        for e in reversed(self.edits):f=d.replace(f,e['new'],e['old'])
        self.assertEqual(f,d.text(self.f))
    def test_only_two_files_changed(self):
        self.assertEqual({n for n in self.old if self.old[n]!=self.new[n]},{'kernel.csl','layout.csl'})
        self.assertEqual(sum(n.startswith('matrix/') for n in self.old),1000)
    def test_raw_Hq_before_arithmetic(self):
        f=d.function(d.text(self.nf),'pilot_h_done')
        self.assertLess(f.index('pilot_snapshots[6 + j]'),f.index('pilot_v[j] = pilot_add'))
        self.assertIn('pilot_snapshots[6 + j] = @bitcast(u32, y_local_buf[j]);',f)
        self.assertIn('if (epoch == 1)',f)
    def test_q_snapshot_before_projection(self):
        f=d.function(d.text(self.nf),'pilot_begin_checkpoint')
        self.assertLess(f.index('pilot_snapshots[3 + j]'),f.index('pilot_reduce(20'))
    def test_math_and_protocol_unchanged(self):
        for name in ('pilot_add','pilot_mul','pilot_div','pilot_sqrt','pilot_project','pilot_barrier_done',
                     'pilot_launch_h','pilot_finish','pilot_sum','pilot_dot','pilot_reduce'):
            self.assertEqual(d.function(d.text(self.f),name),d.function(d.text(self.nf),name))
    def test_poison_reset_and_ABI(self):
        f=d.text(self.nf)
        self.assertIn('for (@range(u16, 9)) |j| { pilot_snapshots[j] = PILOT_POISON; }',f)
        self.assertIn('pilot_status[23] = 4;',f)
        a=d.abi(self.nf)
        self.assertEqual(a['exports']['pilot_snapshots'],dict(elements=9,element_type='u32',bytes=36))
        self.assertEqual(sum(v['bytes'] for g in ('arrays','scalar_state') for v in a[g].values()),364)
    def test_generated_identity(self):
        p=d.HERE/'candidate-v2';m=json.loads(d.read(p/'manifest.json'))
        self.assertEqual(m['sources'],{n:d.ident(raw) for n,raw in self.new.items()})
        self.assertEqual(d.read(p/'solver_math.csl'),self.nf)
        self.assertFalse(m['first_update_and_checkpoint_q_projection_bitwise_replay_available'])
        for n,pin in m['sources'].items():self.assertEqual(d.ident(d.read(p/'source'/n)),pin)
    def test_no_clobber(self):
        with self.assertRaises(ValueError):s.generate(d.HERE/'candidate-v2')

if __name__=='__main__':unittest.main(verbosity=2)
