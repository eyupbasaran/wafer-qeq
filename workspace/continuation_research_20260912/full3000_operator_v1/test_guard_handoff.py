"""Pure-state checks of the actual installed guard/launcher boundary."""
import importlib.util
from pathlib import Path
import unittest
import compile_once

path=Path(__file__).resolve().parents[2]/'vm_autostop_20260912/guard.py'
spec=importlib.util.spec_from_file_location('installed_guard_source',path)
guard=importlib.util.module_from_spec(spec);spec.loader.exec_module(guard)


class GuardHandoff(unittest.TestCase):
    def test_received_blocked_intent_can_begin(self):
        cfg=dict(instance_id=guard.INSTANCE,shutdown_behavior='unverified',verified_evidence=None)
        s=guard.initial('boot')
        for action,values in [('begin',dict(job='old')),('finish',dict(job='old',exit_code=2)),
                              ('received',dict(job='old',receipt='a'*64))]:
            s,fire=guard.transition(s,cfg,'boot',10,[],action,values)
            self.assertFalse(fire)
        self.assertTrue(s['requested']);self.assertEqual(s['phase'],'blocked')
        new,fire=guard.transition(s,cfg,'boot',20,[],'begin',dict(job='next'))
        self.assertFalse(fire);self.assertFalse(new['requested'])
        self.assertEqual(new['jobs']['next']['phase'],'active')

    def test_actual_os_request_remains_blocked(self):
        s=guard.initial('boot');s['phase']='poweroff_requested';s['requested']=True
        with self.assertRaisesRegex(ValueError,'Poweroff already requested'):
            guard.transition(s,{},'boot',20,[],'begin',dict(job='next'))

    def test_bootstrap_uses_phase_and_excludes_zombies(self):
        self.assertIn("assert state['state']['phase']!='poweroff_requested'",compile_once.BOOTSTRAP)
        self.assertNotIn("assert not state['state']['requested']",compile_once.BOOTSTRAP)
        self.assertIn("if procstate=='Z':continue",compile_once.BOOTSTRAP)
        self.assertLess(compile_once.BOOTSTRAP.index("guard+['begin',job]"),compile_once.BOOTSTRAP.index('root.mkdir'))
        compile(compile_once.BOOTSTRAP,'bootstrap','exec')


if __name__=='__main__':unittest.main(verbosity=2)
