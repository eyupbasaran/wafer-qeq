import contextlib, hashlib, io, json, tempfile, types, unittest
from pathlib import Path
from unittest import mock
import derive as d

def module(root):
    m = types.ModuleType('synthetic_supervisor')
    m.__file__ = str(root/'process_support.py')
    exec(compile(d.derive(), m.__file__, 'exec'), m.__dict__)
    return m

class Tests(unittest.TestCase):
    def test_complete_explicit_fatal_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);m=module(root);p=root/'sim.log'
            self.assertIsNone(m.explicit_simulator_fatal(p))
            for value in (b'@10 FATAL: unfinished', b'FATAL: host text\n', b'@x FATAL: bad cycle\n', b'@10 INFO: text contains FATAL: value\n'):
                p.write_bytes(value);self.assertIsNone(m.explicit_simulator_fatal(p))
            raw=b'@0 config\n@19266 FATAL: trying to term ut_instr[2]\npartial'
            p.write_bytes(raw);got=m.explicit_simulator_fatal(p)
            self.assertEqual(got['line_number'],2)
            self.assertEqual(got['observed_prefix_sha256'],hashlib.sha256(raw).hexdigest())
            self.assertFalse(got['interpreted_as_scientific_result'])

    def test_bounds_and_existing_observed_log(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);m=module(root);p=root/'sim.log'
            p.write_bytes(b'x'*(1024*1024+1))
            with self.assertRaises(ValueError):m.explicit_simulator_fatal(p)
            observed=d.HERE.parent/'concurrent_halo_runtime_control_v3/runtime-v1/retrieved/sim.log'
            got=m.explicit_simulator_fatal(observed)
            self.assertIn('trying to term ut_instr[2]',got['line'])
            self.assertTrue(got['line'].startswith('@19266 FATAL:'))

    def test_actual_command_stops_only_spawned_group_on_fatal(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);(root/'logs').mkdir();(root/'sim.log').write_bytes(b'@42 FATAL: synthetic\n')
            m=module(root);p=types.SimpleNamespace(pid=12345,poll=lambda:-15)
            calls=[]
            def stop(pgid,proc):
                self.assertEqual(pgid,12345);self.assertIs(proc,p);calls.append(pgid)
                return dict(pgid=pgid,known_terminated=True,errors=[],signals=[15])
            gate=dict(deadline_epoch=10**12,trace_limit_bytes=1024,hostlog_limit_bytes=1024)
            with mock.patch.object(m.subprocess,'Popen',return_value=p) as spawn, \
                 mock.patch.object(m,'process_start_ticks',return_value=98765), \
                 mock.patch.object(m,'group_state',side_effect=[(0,[12345]),(0,[12345]),(0,[])]), \
                 mock.patch.object(m,'terminate_group',side_effect=stop), contextlib.redirect_stdout(io.StringIO()):
                self.assertFalse(m.command('runtime',['synthetic-only'],30,root,gate))
            self.assertEqual(spawn.call_count,1);self.assertEqual(calls,[12345])
            result=json.loads((root/'logs/runtime.status.json').read_text())
            self.assertEqual(result['status'],'FAIL_COMMAND');self.assertTrue(result['known_terminated'])
            self.assertFalse(result['timeout']);self.assertIsNotNone(result['simulator_fatal'])

    def test_actual_success_unchanged(self):
        for label in ('runtime','compile'):
            with self.subTest(label=label),tempfile.TemporaryDirectory() as tmp:
                root=Path(tmp);(root/'logs').mkdir();m=module(root)
                p=types.SimpleNamespace(pid=12345,poll=lambda:0,wait=lambda **kw:0)
                gate=dict(deadline_epoch=10**12,trace_limit_bytes=1024,hostlog_limit_bytes=1024)
                with mock.patch.object(m.subprocess,'Popen',return_value=p), \
                     mock.patch.object(m,'process_start_ticks',return_value=98765), \
                     mock.patch.object(m,'group_state',return_value=(0,[])), \
                     mock.patch.object(m,'terminate_group',side_effect=AssertionError('Successful group must not be stopped')), contextlib.redirect_stdout(io.StringIO()):
                    self.assertTrue(m.command(label,['synthetic-only'],30,root,gate))
                result=json.loads((root/'logs'/f'{label}.status.json').read_text())
                self.assertEqual(result['status'],'PASS_COMMAND');self.assertIsNone(result['simulator_fatal'])

    def test_fatal_written_in_final_wait_cannot_be_success(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);(root/'logs').mkdir();m=module(root)
            def wait(**kw):
                (root/'sim.log').write_bytes(b'@99 FATAL: final wait race\n')
                return 0
            p=types.SimpleNamespace(pid=12345,poll=lambda:0,wait=wait)
            gate=dict(deadline_epoch=10**12,trace_limit_bytes=1024,hostlog_limit_bytes=1024)
            with mock.patch.object(m.subprocess,'Popen',return_value=p), \
                 mock.patch.object(m,'process_start_ticks',return_value=98765), \
                 mock.patch.object(m,'group_state',return_value=(0,[])), \
                 mock.patch.object(m,'terminate_group',side_effect=AssertionError('Already terminated')), contextlib.redirect_stdout(io.StringIO()):
                self.assertFalse(m.command('runtime',['synthetic-only'],30,root,gate))
            result=json.loads((root/'logs/runtime.status.json').read_text())
            self.assertEqual(result['returncode'],0);self.assertEqual(result['status'],'FAIL_COMMAND')
            self.assertEqual(result['simulator_fatal']['line'],'@99 FATAL: final wait race')
            self.assertIsNone(result['termination']);self.assertFalse(result['timeout'])

if __name__=='__main__':unittest.main()
