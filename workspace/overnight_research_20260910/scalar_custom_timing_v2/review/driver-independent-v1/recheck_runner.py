"""Fresh v2 runner tests from preserved fake definitions; no actual processes."""
from pathlib import Path
import ast
import importlib.util
import io
import json
import sys
import unittest

HERE=Path(__file__).resolve().parent;CASE=HERE.parents[1]
OUT=HERE/'runner-evidence-v1';OUT.mkdir();sys.path.insert(0,str(CASE))
spec=importlib.util.spec_from_file_location('scalar_v2_runner_review',CASE/'remote_runner.py')
r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)
source=CASE.parent/'scalar_custom_timing_v1/review/driver-independent-v1/test_runner.py'
old_result=json.loads((source.parent/'runner-evidence-v1/result.json').read_bytes())
assert r.sha(source)==old_result['test_sha256']
pin=r.sha(CASE/'remote_runner.py');tree=ast.parse(source.read_text())
selected=[n for n in tree.body if isinstance(n,(ast.Import,ast.ImportFrom,ast.FunctionDef,ast.ClassDef))]
env={'__name__':'v2_runner_fakes','OUT':OUT,'r':r}
exec(compile(ast.Module(body=selected,type_ignores=[]),str(source),'exec'),env)
stream=io.StringIO();result=unittest.TextTestRunner(stream=stream,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(env['Tests']))
assert r.sha(CASE/'remote_runner.py')==pin
with (OUT/'tests.txt').open('x') as f:f.write(stream.getvalue())
with (OUT/'result.json').open('x') as f:json.dump(dict(status='PASS' if result.wasSuccessful() else 'FAIL',tests=result.testsRun,
    failures=len(result.failures),errors=len(result.errors),runner_sha256=pin,reused_tests_sha256=r.sha(source),
    review_script_sha256=r.sha(Path(__file__)),actual_processes_launched=0),f,indent=2)
print(stream.getvalue());raise SystemExit(0 if result.wasSuccessful() else 1)
