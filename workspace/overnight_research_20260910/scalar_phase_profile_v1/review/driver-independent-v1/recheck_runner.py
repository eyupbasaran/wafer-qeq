"""Fresh phase runner watchdog tests, with only fake Popen and fake killpg."""
from pathlib import Path
import ast,hashlib,importlib.util,io,json,sys,unittest
HERE=Path(__file__).resolve().parent;CASE=HERE.parents[1]
OUT=HERE/'runner-evidence-v1';OUT.mkdir();sys.path.insert(0,str(CASE))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
spec=importlib.util.spec_from_file_location('phase_runner_independent',CASE/'remote_runner.py')
r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)
source=CASE.parent/'scalar_custom_timing_v1/review/driver-independent-v1/test_runner.py'
old=json.loads((source.parent/'runner-evidence-v1/result.json').read_bytes())
assert sha(source)==old['test_sha256']
pin=sha(CASE/'remote_runner.py')
tree=ast.parse(source.read_text())
selected=[n for n in tree.body if isinstance(n,(ast.Import,ast.ImportFrom,ast.FunctionDef,ast.ClassDef))]
env={'__name__':'phase_runner_fakes','OUT':OUT,'r':r}
exec(compile(ast.Module(body=selected,type_ignores=[]),str(source),'exec'),env)
stream=io.StringIO()
result=unittest.TextTestRunner(stream=stream,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(env['Tests']))
assert sha(CASE/'remote_runner.py')==pin
with (OUT/'tests.txt').open('x') as f:f.write(stream.getvalue())
with (OUT/'result.json').open('x') as f:json.dump(dict(status='PASS' if result.wasSuccessful() else 'FAIL',tests=result.testsRun,
    failures=len(result.failures),errors=len(result.errors),runner_sha256=pin,launcher_sha256=sha(CASE/'launch_tiny.py'),
    reused_test_sha256=sha(source),review_sha256=sha(__file__),actual_processes_launched=0),f,indent=2)
print(stream.getvalue());raise SystemExit(0 if result.wasSuccessful() else 1)
