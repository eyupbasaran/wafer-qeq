"""Local mocked process/transport gates only. Never contacts SSH or SDK."""
import argparse
import ast
import contextlib
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import shlex
import sys
import tempfile
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch

START_WALL=time.perf_counter();START_CPU=time.process_time()
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]

def load(name,filename):
    spec=importlib.util.spec_from_file_location(name,ROOT/filename)
    module=importlib.util.module_from_spec(spec)
    with patch.object(sys,'path',[str(ROOT)]+sys.path):spec.loader.exec_module(module)
    return module
r=load('rowtree_remote_runner','remote_runner.py')
l=load('rowtree_launcher','launch_tiny.py')
e=load('rowtree_elf_gate','elf_gate.py')

# Reuse only the previously reviewed fake-watchdog class. Its sole adaptation
# is the prospective outer wait750 ->330. No former driver/fixture is loaded.
PRIOR=ROOT.parent/'native192_timing_v1/review/test_host_gate_independent.py'
old_tree=ast.parse(PRIOR.read_text(encoding='utf8'))
watchdog=next(n for n in old_tree.body if isinstance(n,ast.ClassDef) and n.name=='WatchdogTests')
class Adapt(ast.NodeTransformer):
    def visit_Constant(self,node):
        return ast.copy_location(ast.Constant(330),node) if node.value==750 else node
watchdog=Adapt().visit(watchdog)
# Bootstrap f-string evaluation also needs newly added cutoff constants.
for node in ast.walk(watchdog):
    if isinstance(node,ast.Dict):
        names=[k.value for k in node.keys if isinstance(k,ast.Constant)]
        if set(names)=={'raw','digest','REMOTE','DEADLINE'}:
            for name,value in vars(l).items():
                if name.isupper() and isinstance(value,(int,float)) and name not in names:
                    node.keys.append(ast.Constant(name));node.values.append(ast.Constant(value))
exec(compile(ast.fix_missing_locations(ast.Module(body=[watchdog],type_ignores=[])),str(PRIOR)+'[watchdog-only]', 'exec'),globals())


class OperationGates(unittest.TestCase):
    def simulate(self,fault=None):
        commands=[];mem=[]
        with tempfile.TemporaryDirectory(dir=HERE) as directory:
            root=Path(directory)/'qeq-device-row-tree-20260910-v1';root.mkdir()
            with (root/'package_manifest.json').open('x') as f:json.dump({'files':{}},f)
            def digest(path):
                if path==r.IMAGE:return '4700f1f4544e0e30b7751840394c517b18ceaf6f35847790ac0bf46f0bfa6b6a'
                if Path(path).name=='cs_python':return '62ae6c68371b453c45b0913bb68c820f8dd4662255c12d15d6d82237da5551c6'
                raise AssertionError(path)
            def path(value):
                if value=='/proc/meminfo':return SimpleNamespace(read_text=lambda:'MemTotal: 16777216 kB\nMemAvailable: 8388608 kB\n')
                return Path(value)
            def command(label,args,limit,cwd):
                commands.append((label,args,limit,cwd))
                if label=='runtime':
                    with (root/'trace-state.json').open('x') as f:json.dump({'files':[{'path':'trace'}] if fault=='trace' else []},f)
                    (root/'runtime-output').mkdir()
                    result=dict(status='PASS_DEVICE_ROW_TREE_TWO_EPOCHS',entrypoint_calls=2,owners=4,output_words=16480)
                    if fault=='count':result['output_words']-=1
                    with (root/'runtime-output/result.json').open('x') as f:json.dump(result,f)
                return label!=fault
            def memory():
                mem.append(1)
                if fault=='memory':raise ValueError('synthetic static-memory failure')
            with patch.object(r,'ROOT',root),patch.object(r,'DEADLINE',10**12),patch.object(r,'START_CUTOFF',10**12),patch.object(r,'sha',side_effect=digest),\
                 patch.object(r,'Path',side_effect=path),patch.object(r.shutil,'disk_usage',return_value=SimpleNamespace(free=8*1024**3)),\
                 patch.object(r,'command',side_effect=command),patch.object(r,'memory',side_effect=memory),patch.dict(r.os.environ):
                r.main()
            result=json.loads((root/'operation.json').read_bytes())
        return result,commands,mem

    def test_one_compile_memory_then_one_session(self):
        result,commands,mem=self.simulate()
        self.assertEqual(result['status'],'PASS_DEVICE_ROW_TREE_TWO_EPOCHS')
        self.assertEqual([(v[0],v[2]) for v in commands],[('compile',120),('runtime',120)])
        self.assertEqual(mem,[1])
        argv=list(map(str,commands[0][1]))
        for part in ('--params=width:2,height:2','--fabric-dims=9,4','--fabric-offsets=4,1','--arch=wse3'):
            self.assertIn(part,argv)
        self.assertNotIn('--out-routes',argv)
        self.assertEqual(commands[0][3].name,'device')

    def test_all_failed_gates_are_terminal(self):
        for fault,n in [('compile',1),('memory',1),('runtime',2),('trace',2),('count',2)]:
            with self.subTest(fault=fault):
                result,commands,_=self.simulate(fault)
                self.assertNotEqual(result['status'],'PASS_DEVICE_ROW_TREE_TWO_EPOCHS')
                self.assertEqual(len(commands),n)
                self.assertLessEqual(result['compile_invocations'],1)
                self.assertLessEqual(result['runtime_sessions_requested'],1)

    def test_elf_helper_is_exact_and_strict_params(self):
        old=ROOT.parent/'native192_rowowned_timing_v1/elf_gate.py'
        self.assertEqual((ROOT/'elf_gate.py').read_bytes(),old.read_bytes())
        e.check_params({'width':'2','height':'2'},r.PARAMS)
        for bad in ({'width':'2','height':'1'},{'width':True,'height':2},{'width':2,'height':2,'extra':1}):
            with self.assertRaises(ValueError):e.check_params(bad,r.PARAMS)

    def launcher(self,timeout=False,kill_failure=False):
        calls=[];waits=[]
        class Child:
            returncode=None if timeout else 255
            def wait(self,timeout=None):
                waits.append(timeout)
                if self.returncode is None:raise l.subprocess.TimeoutExpired('synthetic',timeout)
                return self.returncode
            def kill(self):
                if kill_failure:raise OSError('synthetic kill error')
                self.returncode=-9
        with tempfile.TemporaryDirectory(dir=HERE) as directory:
            here=Path(directory);(here/'package-v1').mkdir();raw=b'inert-local-only-package'
            with (here/'package-v1/package.tar.gz').open('xb') as f:f.write(raw)
            with (here/'package-v1/identity.json').open('x') as f:json.dump(dict(bytes=len(raw),sha256=l.digest(raw)),f)
            with patch.object(l,'HERE',here),patch.object(l,'DEADLINE',10**12),patch.object(l,'START_CUTOFF',10**12),\
                 patch.object(l.subprocess,'Popen',side_effect=lambda *a,**k:(calls.append((a,k)),Child())[1]):
                with self.assertRaisesRegex(AssertionError,'SSH/bootstrap failed'):l.launch()
                with self.assertRaises(FileExistsError):l.launch()
            intent=json.loads((here/'launch-v1/intent.json').read_bytes())
            status=json.loads((here/'launch-v1/status.json').read_bytes())
        return calls,waits,intent,status

    def test_one_ssh_bootstrap_syntax_path_guards_no_retry(self):
        calls,waits,intent,status=self.launcher()
        self.assertEqual(len(calls),1);self.assertEqual(waits,[450])
        argv=intent['command'];self.assertEqual(argv[0],'ssh')
        self.assertIn('ConnectionAttempts=1',argv);self.assertIn('StrictHostKeyChecking=yes',argv)
        self.assertIn('ubuntu@13.48.56.68',argv);self.assertFalse(intent['retry'])
        tokens=shlex.split(argv[-1]);self.assertEqual(tokens[:4],['python3','-B','-u','-c'])
        bootstrap=tokens[4];ast.parse(bootstrap)
        self.assertIn('signal.alarm(60)',bootstrap)
        self.assertIn("m.isfile() and not p.is_absolute() and '..' not in p.parts",bootstrap)
        self.assertIn("assert not path.is_symlink() and stat.S_ISREG",bootstrap)
        tree=ast.parse(bootstrap)
        spawns=[n for n in ast.walk(tree) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr=='Popen']
        self.assertEqual(len(spawns),1)
        self.assertEqual(status['returncode'],255)

    def test_local_ssh_timeout_reaped_with_bounded_wait(self):
        calls,waits,_,status=self.launcher(timeout=True)
        self.assertEqual(len(calls),1);self.assertEqual(waits,[450,10])
        self.assertTrue(status['timeout']);self.assertEqual(status['returncode'],-9)
        self.assertIsNone(status['termination_error'])

    def test_local_ssh_kill_ambiguity_is_preserved_no_retry(self):
        calls,waits,_,status=self.launcher(timeout=True,kill_failure=True)
        self.assertEqual(len(calls),1);self.assertEqual(waits,[450])
        self.assertTrue(status['timeout']);self.assertIsNone(status['returncode'])
        self.assertIsNotNone(status['termination_error'])

    def test_explicit_0430_cutoff_blocks_before_transport(self):
        with patch.object(l,'START_CUTOFF',0),patch.object(l,'DEADLINE',10**12),\
             patch.object(l.subprocess,'Popen') as child:
            with self.assertRaisesRegex(AssertionError,'after04:30UTC'):l.launch()
        child.assert_not_called()


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);args=p.parse_args();args.output.mkdir()
    stream=io.StringIO();suite=unittest.TestSuite()
    for cls in (WatchdogTests,OperationGates):suite.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(cls))
    result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
    with (args.output/'tests.txt').open('x',encoding='utf8') as f:f.write(stream.getvalue())
    receipt=dict(status='PASS' if result.wasSuccessful() else 'FAIL',tests=result.testsRun,failures=len(result.failures),errors=len(result.errors),
        SSH_calls=0,compiler_calls=0,SDK_calls=0,actual_source_cases=0,all_process_launches_mocked=True,
        wall_seconds=time.perf_counter()-START_WALL,cpu_seconds=time.process_time()-START_CPU,
        source_sha256={n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest() for n in ('remote_runner.py','launch_tiny.py','elf_gate.py')},
        reused_watchdog_source_sha256=hashlib.sha256(PRIOR.read_bytes()).hexdigest(),test_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    with (args.output/'result.json').open('x') as f:json.dump(receipt,f,indent=2)
    print(stream.getvalue());print(json.dumps(receipt,indent=2));raise SystemExit(0 if result.wasSuccessful() else 2)
