"""Independent local SDK-baseline launcher tests: fakes only, no network/SDK."""
import ast
import datetime
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import shlex
import sys
import types
import unittest
from unittest.mock import patch
import uuid

HERE = Path(__file__).resolve().parent
CASE = HERE.parent
RUNS = HERE / 'orchestration-local-runs'
RUNS.mkdir(exist_ok=True)

def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result

sys.modules['elf_gate'] = load('sdk_review_elf', CASE / 'elf_gate.py')
remote = load('sdk_remote_review', CASE / 'remote_runner.py')
launch = load('sdk_launch_review', CASE / 'launch_tiny.py')
# Extract only test class definitions. Do not import the older module's
# filesystem initialization or load its unrelated device evidence.
old_tree = ast.parse((CASE.parent / 'generic_notrace_v1/review/test_notrace_control.py').read_text())
old_tests = types.ModuleType('shared_watchdog_classes_only')
old_tests.__dict__.update(remote=remote,RUNS=RUNS,Path=Path,patch=patch,
                          unittest=unittest,json=json,types=types,
                          signal=remote.signal,subprocess=remote.subprocess)
selected=ast.Module(body=[n for n in old_tree.body if isinstance(n,ast.ClassDef) and n.name in ('FakeProcess','Review')],type_ignores=[])
exec(compile(selected,'authenticated_old_watchdog_classes_only','exec'),old_tests.__dict__)
old_tests.Review.setUpClass=classmethod(lambda cls:None)

class Watchdog(old_tests.Review):
    def test_simlog_limit_reaps_owned_process(self):
        (self.root/'sim.log').write_bytes(b'x'*(1024*1024+1))
        p=old_tests.FakeProcess([-15])
        result,spawn,terminate=self.call_command(p,[0,0,1])
        self.assertFalse(result);self.assertEqual(spawn.call_count,1)
        self.assertEqual(terminate.call_count,1)
        status=json.loads((self.root/'logs/runtime.status.json').read_text())
        self.assertTrue(status['simlog_limit_exceeded']);self.assertFalse(status['timeout'])
        self.assertEqual(status['returncode'],-15)

class Review(unittest.TestCase):
    def setUp(self):
        self.parent = RUNS / (self._testMethodName + '-' + uuid.uuid4().hex[:8])
        self.parent.mkdir()
        self.root = self.parent / 'qeq-sdk-principal192-rowscratch-20260910-v1'
        self.root.mkdir()

    def test_source_and_shared_watchdog_identity(self):
        current={p.relative_to(CASE/'source').as_posix():p.read_bytes() for p in (CASE/'source').rglob('*') if p.is_file()}
        old={p.relative_to(CASE.parent/'sdk_principal192_v1/source').as_posix():p.read_bytes() for p in (CASE.parent/'sdk_principal192_v1/source').rglob('*') if p.is_file()}
        self.assertEqual(len(current),11);self.assertEqual(set(current),set(old))
        pe='benchmarks/spmv-hypersparse/src/hypersparse_spmv/pe.csl'
        self.assertEqual([k for k in current if current[k]!=old[k]],[pe])
        self.assertEqual(hashlib.sha256(current[pe]).hexdigest(),'c9cef25b25d00da9a74dc1a095ae46d77167fa362779276185fabf34ab0057f3')
        self.assertEqual((CASE/'simulator_driver.py').read_bytes(),(CASE.parent/'sdk_principal192_v1/simulator_driver.py').read_bytes())
        self.assertEqual((CASE/'elf_gate.py').read_bytes(),(CASE.parent/'sdk_baseline_v1/elf_gate.py').read_bytes())
        def node(path,name):
            t=ast.parse(path.read_text());return ast.dump(next(n for n in t.body if isinstance(n,ast.FunctionDef) and n.name==name))
        self.assertEqual(node(CASE/'remote_runner.py','command'),node(CASE.parent/'scalar_phase_profile_v1/remote_runner.py','command'))
        self.assertEqual(hashlib.sha256((CASE/'host/evidence-v1/manifest.json').read_bytes()).hexdigest(),'e8f27666666bda5187c3fd537174b5f166177cdd57b253d45b9e3729237a80f1')
        self.assertEqual(hashlib.sha256((CASE/'host/evidence-v1/arrays.npz').read_bytes()).hexdigest(),'b1382067a9099e887de0725f059f4fa509569fcca6a07c3862979a49373df093')

    def test_launcher_timeout_is_captured_no_retry(self):
        package=self.root/'package-v1';package.mkdir()
        blob=b'local fake';(package/'package.tar.gz').write_bytes(blob)
        (package/'identity.json').write_text(json.dumps(dict(bytes=len(blob),sha256=hashlib.sha256(blob).hexdigest())))
        class Process:
            returncode=-9
            waits=0
            kills=0
            def wait(self,timeout=None):
                self.waits+=1
                if self.waits==1:raise launch.subprocess.TimeoutExpired('fake',timeout)
                return -9
            def kill(self):self.kills+=1
        p=Process()
        def start(args,**kw):
            self.assertIn('ServerAliveInterval=10',args)
            self.assertIn('ServerAliveCountMax=2',args)
            self.assertEqual(Path(kw['stdin'].name).name,'package.tar.gz')
            return p
        with patch.object(launch,'HERE',self.root),patch.object(launch.time,'time',return_value=0),patch.object(launch.subprocess,'Popen',side_effect=start) as spawn:
            with self.assertRaisesRegex(AssertionError,'SSH/bootstrap failed'):launch.launch()
        self.assertEqual(spawn.call_count,1);self.assertEqual((p.waits,p.kills),(2,1))
        status=json.loads((self.root/'launch-v1/status.json').read_text())
        self.assertTrue(status['timeout']);self.assertEqual(status['returncode'],-9)
        self.assertFalse((self.root/'device-evidence-v1').exists())

    def call_main(self, *, compile_ok=True, memory_error=False, runtime_ok=True,
                  trace=False, result_status='PASS_NATIVE_SDK_PRINCIPAL192_S_T_S_T', calls=4, scalars=768,
                  available=4*1024**3, free=4*1024**3, now=0):
        fixture = (CASE / 'host/evidence-v1/manifest.json').read_bytes()
        (self.root / 'fixture.json').write_bytes(fixture)
        (self.root / 'package_manifest.json').write_text(json.dumps({'files': {}}))
        (self.root / 'arrays.npz').write_bytes(b'local fake only')
        original_read = Path.read_text
        def read(path, *args, **kwargs):
            if path == Path('/proc/meminfo'):
                return f'MemTotal: 8388608 kB\nMemAvailable: {available//1024} kB\n'
            return original_read(path, *args, **kwargs)
        def sha(path):
            if Path(path) == remote.IMAGE:
                return '4700f1f4544e0e30b7751840394c517b18ceaf6f35847790ac0bf46f0bfa6b6a'
            if Path(path) == remote.SDK / 'cs_python':
                return '62ae6c68371b453c45b0913bb68c820f8dd4662255c12d15d6d82237da5551c6'
            if Path(path).name == 'arrays.npz':
                return 'b1382067a9099e887de0725f059f4fa509569fcca6a07c3862979a49373df093'
            return hashlib.sha256(Path(path).read_bytes()).hexdigest()
        seen = []
        def command(label, args, limit, cwd):
            seen.append((label, args, limit, cwd))
            if label == 'compile':
                return compile_ok
            (self.root / 'trace-state.json').write_text(json.dumps({'files': [{'bytes': 1}] if trace else []}))
            output = self.root / 'runtime-output'
            output.mkdir()
            (output / 'result.json').write_text(json.dumps(dict(status=result_status, scalar_calls=calls, output_scalars=scalars)))
            return runtime_ok
        with patch.object(remote, 'ROOT', self.root), patch.object(remote, 'sha', side_effect=sha),\
             patch.object(remote.time, 'time', return_value=now), patch.object(Path, 'read_text', read),\
             patch.object(remote.shutil, 'disk_usage', return_value=types.SimpleNamespace(free=free)),\
             patch.object(remote, 'command', side_effect=command),\
             patch.object(remote, 'memory', side_effect=ValueError('simulated static failure') if memory_error else None) as memory,\
             patch.dict(remote.os.environ), patch.object(remote.subprocess, 'Popen', side_effect=AssertionError('No processes permitted')):
            remote.main()
        return json.loads((self.root / 'operation.json').read_text()), seen, memory

    def test_one_compile_one_conditional_session_exact_arguments(self):
        receipt, seen, memory = self.call_main()
        self.assertEqual(receipt, dict(status='PASS_NATIVE_SDK_PRINCIPAL192_S_T_S_T', compile_invocations=1, runtime_sessions_requested=1))
        self.assertEqual([x[0] for x in seen], ['compile', 'runtime'])
        memory.assert_called_once_with()
        label, args, limit, cwd = seen[0]
        self.assertEqual(limit, 180)
        self.assertEqual(cwd, self.root / 'source/benchmarks/spmv-hypersparse/src')
        self.assertIn('./layout.csl', args)
        self.assertIn('--fabric-dims=15,10', args)
        self.assertIn('--fabric-offsets=4,1', args)
        self.assertIn('--width-west-buf=0', args)
        self.assertIn('--width-east-buf=0', args)
        self.assertNotIn('--out-routes', args)
        self.assertEqual(args[args.index('--channels')+1], '1')
        self.assertIn('--params=' + ','.join(f'{key}:{value}' for key, value in remote.PARAMS.items()), args)
        self.assertEqual(seen[1][2], 480)
        self.assertEqual(seen[1][3], self.root)

    def test_compile_failure_prevents_memory_and_runtime(self):
        r, seen, memory = self.call_main(compile_ok=False)
        self.assertEqual(r['status'], 'FAIL_COMPILE')
        self.assertEqual(r['runtime_sessions_requested'], 0)
        self.assertEqual(len(seen), 1)
        memory.assert_not_called()

    def test_memory_failure_prevents_runtime(self):
        r, seen, _ = self.call_main(memory_error=True)
        self.assertEqual(r['status'], 'FAIL_STATIC_MEMORY_GATE')
        self.assertEqual(r['runtime_sessions_requested'], 0)
        self.assertEqual(len(seen), 1)

    def test_runtime_failure_not_retried(self):
        r, seen, _ = self.call_main(runtime_ok=False)
        self.assertEqual(r['status'], 'FAIL_RUNTIME')
        self.assertEqual([x[0] for x in seen], ['compile', 'runtime'])

    def test_trace_file_rejects_numerical_pass(self):
        r, _, _ = self.call_main(trace=True)
        self.assertEqual(r['status'], 'FAIL_RUNTIME')
        self.assertIn('Trace suppression', r['error'])

    def test_wrong_numerical_result_rejected(self):
        r, _, _ = self.call_main(result_status='FAIL_NUMERICAL')
        self.assertEqual(r['status'], 'FAIL_RUNTIME')

    def test_wrong_call_count_rejected(self):
        r, _, _ = self.call_main(calls=3)
        self.assertEqual(r['status'], 'FAIL_RUNTIME')

    def test_wrong_scalar_count_rejected(self):
        r, _, _ = self.call_main(scalars=11999)
        self.assertEqual(r['status'], 'FAIL_RUNTIME')

    def test_low_headroom_prevents_compile(self):
        r, seen, memory = self.call_main(available=1024)
        self.assertEqual(r['status'], 'FAIL_PREFLIGHT')
        self.assertFalse(seen)
        memory.assert_not_called()

    def test_deadline_prevents_compile(self):
        r, seen, memory = self.call_main(now=remote.DEADLINE)
        self.assertEqual(r['status'], 'FAIL_PREFLIGHT')
        self.assertFalse(seen)
        memory.assert_not_called()

    def test_bootstrap_one_ssh_and_one_runner_no_retry(self):
        package = self.root / 'package-v1'
        package.mkdir()
        blob = b'capture only'
        (package / 'package.tar.gz').write_bytes(blob)
        (package / 'identity.json').write_text(json.dumps(dict(bytes=len(blob), sha256=hashlib.sha256(blob).hexdigest())))
        captured = []
        def forbidden(args, **kwargs):
            captured.extend(args)
            raise RuntimeError('captured, no process')
        with patch.object(launch, 'HERE', self.root), patch.object(launch.time, 'time', return_value=0),\
             patch.object(launch.subprocess, 'Popen', side_effect=forbidden) as spawn:
            with self.assertRaisesRegex(RuntimeError, 'captured, no process'):
                launch.launch()
        self.assertEqual(spawn.call_count, 1)
        self.assertEqual(captured[0], 'ssh')
        self.assertIn('ConnectionAttempts=1', captured)
        code = shlex.split(captured[-1])[-1]
        tree = ast.parse(code)
        invocations = [n for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
                       and isinstance(n.func.value, ast.Name) and n.func.value.id == 'subprocess']
        self.assertEqual(len(invocations), 1)
        self.assertEqual(invocations[0].func.attr, 'run')
        self.assertIn("timeout=750", code)
        self.assertIn("not root.exists()", code)
        self.assertIn("p.open('xb')", code)
        self.assertIn("mode='w|gz'", code)
        self.assertNotIn('cslc', code)

if __name__ == '__main__':
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(Review)
    for name in ('test_deadline_prevents_process_creation', 'test_success_zero_trace_one_spawn',
                 'test_trace_threshold_stops_owned_group', 'test_timeout_term_kill_reap',
                 'test_exit_during_timeout_kill_race_is_still_failure', 'test_trace_stat_exception_reaps_owned_process'):
        suite.addTest(old_tests.Review(name))
    suite.addTest(Watchdog('test_simlog_limit_reaps_owned_process'))
    output = io.StringIO()
    result = unittest.TextTestRunner(stream=output, verbosity=2).run(suite)
    target = HERE / ('orchestration-tests-' + datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'))
    target.mkdir()
    with (target / 'tests.txt').open('x') as handle:
        handle.write(output.getvalue())
    with (target / 'result.json').open('x') as handle:
        json.dump(dict(status='PASS' if result.wasSuccessful() else 'FAIL', tests_run=result.testsRun,
                       failures=len(result.failures), errors=len(result.errors), scope='Local fake processes; no SSH, compiler or SDK.'), handle, indent=2)
    print(output.getvalue())
    raise SystemExit(0 if result.wasSuccessful() else 2)
