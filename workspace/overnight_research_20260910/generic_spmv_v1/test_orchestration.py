"""Offline deadline and package-input checks; no real process or SDK imports."""
import argparse
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import unittest
from unittest import mock

HERE=Path(__file__).resolve().parent

def module(name):
    spec=importlib.util.spec_from_file_location(name,HERE/(name+'.py'))
    result=importlib.util.module_from_spec(spec);spec.loader.exec_module(result)
    return result

runner=module('remote_runner')
launcher=module('launch_tiny')

class OrchestrationTests(unittest.TestCase):
    def test_expected_deadline(self):
        self.assertEqual(runner.DEADLINE,1789016400.0)
        self.assertEqual(launcher.DEADLINE,runner.DEADLINE)

    def test_late_command_starts_no_process(self):
        with mock.patch.object(runner.time,'time',return_value=runner.DEADLINE-345), \
             mock.patch.object(runner,'write') as write, \
             mock.patch.object(runner.subprocess,'Popen') as popen:
            self.assertFalse(runner.command('compile',['never-run'],300,HERE))
            popen.assert_not_called()
            self.assertEqual(write.call_args.args[1]['status'],'NOT_STARTED_DEADLINE')

    def test_late_launch_consumes_no_intent_or_process(self):
        with mock.patch.object(launcher.time,'time',return_value=launcher.DEADLINE-800), \
             mock.patch.object(launcher.subprocess,'Popen') as popen, \
             mock.patch.object(launcher.Path,'mkdir') as mkdir:
            with self.assertRaisesRegex(AssertionError,'Insufficient time'):
                launcher.launch()
            popen.assert_not_called();mkdir.assert_not_called()

    def test_exact_fixture_preserved(self):
        path=HERE/'host/evidence-v1/fixture.json'
        self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(),
                         'f4f9190ace3a9fc47f34797eb0b522d962a180a96c13d3d36f1407a554861766')

    def test_single_transport_and_process_limits_remain_explicit(self):
        text=(HERE/'launch_tiny.py').read_text()
        self.assertEqual(text.count('subprocess.Popen('),1)
        for required in ['ConnectionAttempts=1','StrictHostKeyChecking=yes','BatchMode=yes',
                         'ConnectTimeout=15','p.communicate(raw,timeout=750)',
                         "'ip-172-31-47-234'","root.mkdir(mode=0o700)"]:
            self.assertIn(required,text)
        remote=(HERE/'remote_runner.py').read_text()
        for required in ['start_new_session=True','os.killpg(p.pid,signal.SIGTERM)',
                         'os.killpg(p.pid,signal.SIGKILL)',"command('compile',compile_args,300", 
                         "command('runtime',runtime_args,300"]:
            self.assertIn(required,remote)

    def test_compile_parameters_equal_frozen_fixture(self):
        fixture=json.loads((HERE/'host/evidence-v1/fixture.json').read_bytes())
        remote=(HERE/'remote_runner.py').read_text()
        self.assertEqual(fixture['geometry'],dict(width=8,height=8,owners=64,rows_per_pe=3,phases=12,epoch=1))
        expected='--params=width:8,height:8,'+','.join(f'{k}:{v}' for k,v in fixture['capacities'].items())
        self.assertIn(expected,remote)
        self.assertIn('--fabric-dims=15,10',remote)
        self.assertIn('len(paths)==64',remote)

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();args.output.mkdir()
    stream=io.StringIO()
    result=unittest.TextTestRunner(stream=stream,verbosity=2).run(
        unittest.defaultTestLoader.loadTestsFromTestCase(OrchestrationTests))
    with (args.output/'tests.txt').open('x') as f:f.write(stream.getvalue())
    record=dict(status='PASS' if result.wasSuccessful() else 'FAIL',tests_run=result.testsRun,
                failures=len(result.failures),errors=len(result.errors),scope='Offline orchestration checks only',
                source_sha256={name:hashlib.sha256((HERE/name).read_bytes()).hexdigest()
                               for name in ['launch_tiny.py','remote_runner.py','test_orchestration.py']})
    with (args.output/'result.json').open('x') as f:json.dump(record,f,indent=2)
    print(json.dumps(record,indent=2))
    if not result.wasSuccessful():print(stream.getvalue())
    return 0 if result.wasSuccessful() else 1

if __name__=='__main__':raise SystemExit(main())
