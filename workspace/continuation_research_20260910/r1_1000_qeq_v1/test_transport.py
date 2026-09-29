"""Mock transport and local files only; no SSH or LAMMPS."""
import base64
from contextlib import ExitStack
import io
import json
from pathlib import Path
import subprocess
import tempfile
import time
import unittest
from unittest.mock import patch
import launch_pair as l
import remote_pair as r


class Buffer:
    def __init__(self, data=b''):
        self.buffer=io.BytesIO(data)


class Tests(unittest.TestCase):
    def test_actual_pinned_payload(self):
        p=l.make_payload(); raw=r.validate_payload(p)
        self.assertEqual(set(raw),r.INPUT_NAMES)
        self.assertEqual(len(raw),8)
        self.assertEqual(p['protocol']['integrated_steps'],0)
        self.assertEqual(raw['exporter.in'],raw['stock.in'].replace(b'qeq/reaxff ',b'qeq/reaxff/export '))
        p['files']['stock.in']['size']+=1
        with self.assertRaises(ValueError):r.validate_payload(p)

    def fake_pair(self, fail_stock=False):
        payload=json.dumps(l.make_payload()).encode()
        with tempfile.TemporaryDirectory() as td, ExitStack() as stack:
            root=Path(td)/'fresh'; bins={}
            for arm in ('stock','exporter'):
                p=Path(td)/arm; p.write_bytes(arm.encode()); bins[arm]=(str(p),r.digest(p))
            sink=Buffer(); calls=[]
            def child(rec):
                calls.append(rec['arm'])
                self.assertEqual(rec['command'][1:],['-in','in.run0','-log','log.lammps'])
                self.assertIn(b'run 0',(r.WORK/'in.run0').read_bytes())
                good=not(fail_stock and rec['arm']=='stock')
                for name in ('stdout.txt','stderr.txt','log.lammps','state.dump'):
                    (r.WORK/name).write_bytes(b'')
                if rec['arm']=='exporter':
                    self.assertEqual(rec['environment']['WAFERQEQ_EXPORT_DIR'],str(r.WORK/'raw'))
                    (r.WORK/'raw/waferqeq_1_0.wqeq').write_bytes(b'fake raw')
                else:self.assertNotIn('WAFERQEQ_EXPORT_DIR',rec['environment'])
                rec.update(process_passed=good,source_process_count=1,known_terminated=True,returncode=0 if good else 1)
                return rec
            for obj,name,value in ((r,'ROOT',root),(r,'WORK',root),(r,'BINARIES',bins),
                (r.sys,'stdin',Buffer(payload)),(r.sys,'stdout',sink)):
                stack.enter_context(patch.object(obj,name,value))
            stack.enter_context(patch.object(r.os,'getuid',return_value=1000,create=True))
            stack.enter_context(patch.object(r.platform,'node',return_value='ip-172-31-47-234'))
            stack.enter_context(patch.object(r.Path,'home',return_value=Path('/home/ubuntu')))
            stack.enter_context(patch.object(r,'install_interrupt_handlers'))
            stack.enter_context(patch.object(r,'run_child',side_effect=child))
            rc=r.main(); env=json.loads(sink.buffer.getvalue()); files=l.validate_envelope(env)
            self.assertEqual(calls,['stock'] if fail_stock else ['stock','exporter'])
            self.assertEqual(rc,2 if fail_stock else 0)
            self.assertEqual(files['inputs/data.water'],base64.b64decode(json.loads(payload)['files']['data.water']['base64']))
            self.assertEqual(len(files),21 if fail_stock else 31)
            return env

    def test_complete_pair_wire(self):self.fake_pair()
    def test_stock_failure_skips_exporter(self):self.fake_pair(True)

    def test_nested_path_and_manifest_tamper(self):
        env=self.fake_pair()
        for bad in ('../escape','stock/../../escape','/absolute','stock//state.dump','stock\\state.dump'):
            changed=json.loads(json.dumps(env))
            changed['files'][bad]=changed['files'].pop('stock/state.dump')
            changed['manifest'][bad]=changed['manifest'].pop('stock/state.dump')
            with self.assertRaises(ValueError):l.validate_envelope(changed)
        env['files']['inputs/data.water']['sha256']='0'*64
        with self.assertRaises(ValueError):l.validate_envelope(env)

    def test_limits_and_syntax(self):
        import ast
        for name in ('remote_pair.py','launch_pair.py'):
            tree=ast.parse((l.HERE/name).read_text())
            calls=[n for n in ast.walk(tree) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr=='Popen']
            self.assertEqual(len(calls),1)
        self.assertEqual((r.LIMITS['cpu_seconds'],r.LIMITS['wall_seconds']),(60,90))
        self.assertEqual((r.FILE_LIMIT,r.TOTAL_LIMIT),(96*1024**2,128*1024**2))
        cmd=l.ssh_command('pass')
        for option in ('ConnectionAttempts=1','StrictHostKeyChecking=yes','BatchMode=yes'):
            self.assertIn(option,cmd)


if __name__=='__main__':
    start=time.perf_counter(); cpu=time.process_time()
    out=l.HERE/'transport-tests-v1'; out.mkdir()
    stream=io.StringIO()
    result=unittest.TextTestRunner(stream=stream,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests))
    receipt=dict(passed=result.wasSuccessful(),tests=result.testsRun,transcript=stream.getvalue(),
        source_processes=0,ssh_processes=0,wall_seconds=time.perf_counter()-start,cpu_seconds=time.process_time()-cpu,
        scripts={n:r.digest(l.HERE/n) for n in ('remote_pair.py','launch_pair.py','test_transport.py')})
    l.save(out/'result.json',receipt)
    print(json.dumps(receipt,indent=2))
    raise SystemExit(0 if result.wasSuccessful() else 2)
