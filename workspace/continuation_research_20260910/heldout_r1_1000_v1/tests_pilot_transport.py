"""Synthetic-only source/transport gates. Never starts SSH or LAMMPS."""
import ast
import base64
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import types
import unittest
from unittest.mock import patch
import launch_pilot as launch
import remote_pilot as remote


def envelope():
    result = dict(process_passed=True)
    raw = {'result.json':json.dumps(result).encode(), 'state.dump':b'synthetic'}
    manifest = {k:dict(size=len(v),sha256=remote.sha(v)) for k,v in raw.items()}
    raw['evidence-manifest.json'] = json.dumps(manifest).encode()
    return dict(schema='qeq-stock-md-r1-1000-v1',result=result,manifest=manifest,
        manifest_sha256=remote.sha(raw['evidence-manifest.json']),
        files={k:dict(size=len(v),sha256=remote.sha(v),base64=base64.b64encode(v).decode()) for k,v in raw.items()})


class Child:
    def __init__(self, hang=False, kill_error=False):
        self.pid=12345; self.returncode=None if hang else 0
        self.stdin=io.BytesIO(); self.stdout=io.BytesIO(b'{}'); self.stderr=io.BytesIO()
        self.hang=hang; self.kill_error=kill_error; self.kills=0
    def poll(self): return self.returncode
    def wait(self,timeout):
        if self.returncode is None: raise subprocess.TimeoutExpired('fake',timeout)
        return self.returncode
    def kill(self):
        self.kills+=1
        if self.kill_error: raise OSError('synthetic kill failure')
        self.returncode=-9


class Tests(unittest.TestCase):
    def test_syntax_and_one_process_callsite(self):
        for filename in ('remote_pilot.py','launch_pilot.py'):
            source=(launch.HERE/filename).read_text()
            tree=ast.parse(source)
            calls=[n for n in ast.walk(tree) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr=='Popen']
            self.assertEqual(len(calls),1)
        self.assertEqual(remote.LIMITS['cpu_seconds'],600)
        self.assertEqual(remote.LIMITS['wall_seconds'],660)
        self.assertEqual(remote.LIMITS['total_output_bytes'],64*1024**2)

    def test_derive_narrow(self):
        source=b'fix 2 all nvt temp 300 300 50.0\nthermo 10\nthermo_style custom step temp press density vol\nrun 20\n'
        value=remote.derive(source).decode()
        self.assertIn('fix 2 all nvt temp 300 300 50.0\nthermo 100\n',value)
        self.assertEqual(value.count('run 1000'),1)
        self.assertIn('custom 1000 state.dump id type x y z q vx vy vz',value)
        self.assertEqual(value.count('%.17g'),8)
        with self.assertRaises(ValueError): remote.derive(b'run 100')

    def test_payload_guards(self):
        original=b'thermo 10\nthermo_style custom step temp press density vol\nrun 20\n'
        raw={'in.water.qeq':original,'data.water':b'a','qeq_ff.water':b'b','LICENSE':b'c'}
        expected={k:remote.sha(v) for k,v in raw.items()}
        raw['in.pilot']=remote.derive(original)
        payload={'protocol':{},'files':{k:dict(base64=base64.b64encode(v).decode(),size=len(v),sha256=remote.sha(v)) for k,v in raw.items()}}
        with patch.object(remote,'EXPECTED',expected):
            self.assertEqual(remote.validate_payload(payload),raw)
            payload['files']['in.pilot']['size']+=1
            with self.assertRaises(ValueError): remote.validate_payload(payload)

    def test_pinned_official_input_whitespace(self):
        original=(launch.SOURCE/'in.water.qeq').read_bytes()
        self.assertEqual(remote.sha(original),remote.EXPECTED['in.water.qeq'])
        derived=remote.derive(original).decode()
        self.assertIn('thermo_style custom step atoms temp pe ke etotal press density vol',derived)
        self.assertIn('velocity all create 300.0 4928459 rot yes dist gaussian',derived)
        before=original.decode().replace('\r\n','\n').splitlines()
        for line in before:
            if line.split()[:1] not in (['thermo_style'],['thermo'],['run']):
                self.assertIn(line,derived)

    def test_full_prepared_intent_wire_roundtrip_and_lf_protocol(self):
        original_here=launch.HERE
        with tempfile.TemporaryDirectory(dir=original_here) as d:
            here=Path(d)
            for name in ('remote_pilot.py','launch_pilot.py','SAMPLING_PROTOCOL.md','PLAN.md'):
                with (here/name).open('xb') as f: f.write((original_here/name).read_bytes())
            key=here/'synthetic-key'; key.write_bytes(b'not-an-ssh-key')
            def fake_capture(cmd,wire,directory):
                self.assertIn('ConnectionAttempts=1',cmd)
                payload=json.loads(wire)
                raw=remote.validate_payload(payload)
                protocol=(json.dumps(payload['protocol'],indent=2,allow_nan=False)+'\n').encode()
                self.assertNotIn(b'\r\n',protocol)
                self.assertEqual((here/'prepared/protocol.json').read_bytes(),protocol)
                raw['protocol.json']=protocol
                result=dict(process_passed=True,namespace=remote.WORK.as_posix())
                raw['result.json']=json.dumps(result).encode()
                manifest={k:dict(size=len(v),sha256=remote.sha(v)) for k,v in raw.items()}
                raw['evidence-manifest.json']=json.dumps(manifest).encode()
                value=dict(schema='qeq-stock-md-r1-1000-v1',result=result,manifest=manifest,
                    manifest_sha256=remote.sha(raw['evidence-manifest.json']),
                    files={k:dict(size=len(v),sha256=remote.sha(v),base64=base64.b64encode(v).decode()) for k,v in raw.items()})
                with (directory/'stdout.wire.json').open('xb') as f: f.write(json.dumps(value).encode())
                return dict(returncode=0,known_terminated=True,stream_errors=[],failure=None,ssh_process_count=1)
            with patch.object(launch,'HERE',here), patch.object(launch,'KEY',key), patch.object(launch,'capture',side_effect=fake_capture) as transport, patch.object(sys,'argv',['launch_pilot.py','launch']), patch.object(sys,'stdout',io.StringIO()):
                launch.prepare()
                wire,seal=launch.verify_prepared()
                self.assertEqual(json.loads(wire)['protocol']['steps'],1000)
                self.assertEqual(json.loads(wire)['protocol']['dump_steps'],[0,1000])
                self.assertEqual(json.loads(wire)['protocol']['thermo_steps'],list(range(0,1001,100)))
                self.assertEqual(launch.main(),0)
                self.assertEqual(transport.call_count,1)
                intent=json.loads((here/'pilot-launch-intent.json').read_bytes())
                self.assertEqual(intent['namespace'],'/home/ubuntu/qeq-heldout-r1-1000-20260910-v1/run')
                self.assertEqual(intent['transport_seconds'],720)
                self.assertEqual(intent['seal'],seal)
                self.assertEqual((here/'retrieved/run/protocol.json').read_bytes(),(here/'prepared/protocol.json').read_bytes())

    def test_envelope_roundtrip_and_rejections(self):
        self.assertEqual(launch.validate_envelope(envelope())['state.dump'],b'synthetic')
        for mutation in ('size','hash','traversal','manifest','result','unexpected'):
            value=envelope()
            if mutation=='size': value['files']['state.dump']['size']+=1
            elif mutation=='hash': value['files']['state.dump']['sha256']='0'*64
            elif mutation=='traversal':
                value['files']['../state.dump']=value['files'].pop('state.dump')
                value['manifest']['../state.dump']=value['manifest'].pop('state.dump')
            elif mutation=='manifest': value['manifest_sha256']='0'*64
            elif mutation=='result': value['result']['process_passed']=False
            else: value['extra']=0
            with self.assertRaises(ValueError,msg=mutation): launch.validate_envelope(value)

    def test_ssh_options(self):
        cmd=launch.ssh_command('print(1)')
        for item in ('ConnectionAttempts=1','BatchMode=yes','StrictHostKeyChecking=yes','ubuntu@13.48.56.68'):
            self.assertIn(item,cmd)
        self.assertEqual(cmd.count('ssh'),1)

    def test_capture_success_exact_one_child(self):
        with tempfile.TemporaryDirectory() as d, patch.object(launch.subprocess,'Popen',return_value=Child()) as popen:
            result=launch.capture(['never-run'],b'payload',Path(d))
            self.assertEqual(popen.call_count,1)
            self.assertTrue(result['known_terminated'])
            self.assertEqual(result['stream_errors'],[])
            self.assertEqual((Path(d)/'stdout.wire.json').read_bytes(),b'{}')

    def test_timeout_and_ambiguous_kill_no_retry(self):
        for broken in (False,True):
            child=Child(hang=True,kill_error=broken)
            with tempfile.TemporaryDirectory() as d, patch.object(launch.subprocess,'Popen',return_value=child) as popen, patch.object(launch.time,'monotonic',side_effect=[0,721,722]):
                result=launch.capture(['never-run'],b'payload',Path(d))
                self.assertEqual(popen.call_count,1)
                self.assertEqual(child.kills,1)
                self.assertIsNotNone(result['failure'])
                self.assertIn('TimeoutError',result['failure'])
                self.assertEqual(result['known_terminated'],not broken)

    def test_interrupt_handlers_cover_disconnect(self):
        with patch.object(remote.signal,'SIGHUP',1,create=True), patch.object(remote.signal,'signal') as handler:
            remote.install_interrupt_handlers()
            self.assertEqual({c.args[0] for c in handler.call_args_list},
                             {remote.signal.SIGTERM,remote.signal.SIGHUP,remote.signal.SIGINT})
            for call in handler.call_args_list:
                with self.assertRaises(InterruptedError): call.args[1](call.args[0],None)

    def test_wire_cap_retains_prefix(self):
        child=Child(); child.stdout=io.BytesIO(b'0123456789')
        with tempfile.TemporaryDirectory() as d, patch.object(launch.subprocess,'Popen',return_value=child), patch.object(remote,'WIRE_LIMIT',5):
            result=launch.capture(['never-run'],b'payload',Path(d))
            self.assertTrue(result['stream_errors'])
            self.assertEqual((Path(d)/'stdout.wire.json').read_bytes(),b'01234')

    def test_termination_proceeds_to_kill_on_unknown_census(self):
        child=Child(); child.pid=12345
        with patch.object(remote.os,'killpg',create=True) as kill, patch.object(remote,'group_members',side_effect=OSError('census')), patch.object(remote.time,'monotonic',side_effect=[0,0,0,0]), patch.object(remote.signal,'SIGKILL',9,create=True):
            ended,errors=remote.terminate_owned(child)
            self.assertFalse(ended); self.assertTrue(errors)
            self.assertEqual(kill.call_count,2)

    def test_remote_child_success_and_sampled_guard_cleanup(self):
        usage=types.SimpleNamespace(ru_utime=0.1,ru_stime=0.02)
        fake_resource=types.SimpleNamespace(RUSAGE_CHILDREN=1,getrusage=lambda _:usage)
        for bad in (False,True):
            child=Child()
            record=dict(command=['pinned-stock-only'],environment={'OMP_NUM_THREADS':'1'})
            size=remote.TOTAL_LIMIT if bad else 10
            with tempfile.TemporaryDirectory() as d, patch.dict('sys.modules',resource=fake_resource), patch.object(remote,'WORK',Path(d)), patch.object(remote.subprocess,'Popen',return_value=child) as popen, patch.object(remote,'sample_output',return_value=(size,10,remote.FREE_FLOOR+1)), patch.object(remote,'group_members',return_value=[]), patch.object(remote,'terminate_owned',return_value=(True,[])) as cleanup:
                result=remote.run_child(record)
                self.assertEqual(popen.call_count,1)
                self.assertEqual(result['source_process_count'],1)
                self.assertEqual(result['process_passed'],not bad)
                self.assertEqual(cleanup.call_count,int(bad))
                self.assertTrue(popen.call_args.kwargs['start_new_session'])
                self.assertEqual(popen.call_args.kwargs['preexec_fn'],remote.child_limits)

    def test_remote_monitor_exception_and_wall_timeout_fail_closed(self):
        usage=types.SimpleNamespace(ru_utime=0.1,ru_stime=0.02)
        fake_resource=types.SimpleNamespace(RUSAGE_CHILDREN=1,getrusage=lambda _:usage)
        for mode in ('monitor','wall'):
            child=Child(hang=True)
            record=dict(command=['pinned-stock-only'],environment={})
            samples=RuntimeError('sample failure') if mode=='monitor' else None
            times=[0,1] if mode=='monitor' else [0,661,662]
            with tempfile.TemporaryDirectory() as d, patch.dict('sys.modules',resource=fake_resource), patch.object(remote,'WORK',Path(d)), patch.object(remote.subprocess,'Popen',return_value=child) as popen, patch.object(remote,'sample_output',side_effect=samples,return_value=(0,0,remote.FREE_FLOOR+1)), patch.object(remote,'terminate_owned',return_value=(False,['ambiguous'])) as cleanup, patch.object(remote.time,'monotonic',side_effect=times):
                result=remote.run_child(record)
                self.assertEqual(popen.call_count,1); self.assertEqual(cleanup.call_count,1)
                self.assertFalse(result['process_passed']); self.assertFalse(result['known_terminated'])
                self.assertIsNotNone(result['guard_failure'])


if __name__=='__main__':
    import argparse
    ap=argparse.ArgumentParser(); ap.add_argument('--output',required=True); args=ap.parse_args()
    started=time.perf_counter(); cpu=time.process_time()
    out=Path(args.output); out.mkdir()
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(Tests)
    stream=io.StringIO(); result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
    receipt=dict(scope='synthetic/mock only; no SSH/LAMMPS/source trajectory',
        groups=result.testsRun,passed=result.wasSuccessful(),failures=len(result.failures),errors=len(result.errors),
        active_wall_seconds=time.perf_counter()-started,cpu_seconds=time.process_time()-cpu,
        transcript=stream.getvalue(),
        source_hashes={n:remote.digest(launch.HERE/n) for n in ('remote_pilot.py','launch_pilot.py','tests_pilot_transport.py')})
    launch.save(out/'tests.json',receipt)
    print(json.dumps(receipt,indent=2))
    raise SystemExit(0 if result.wasSuccessful() else 2)
