from pathlib import Path
import json
import unittest
from dual_control import sha
HERE=Path(__file__).resolve().parent
out=HERE/'tests-v1';out.mkdir(exist_ok=False)
with (out/'tests.txt').open('x',encoding='utf8') as f:
    result=unittest.TextTestRunner(stream=f,verbosity=2).run(unittest.defaultTestLoader.discover(str(HERE),pattern='test_dual_control.py'))
record={'status':'PASS' if result.wasSuccessful() else 'FAIL','tests_run':result.testsRun,
        'failures':len(result.failures),'errors':len(result.errors),'source_sha256':sha(HERE/'dual_control.py'),
        'plan_sha256':sha(HERE/'PLAN.md'),'test_sha256':sha(HERE/'test_dual_control.py')}
with (out/'result.json').open('x',encoding='utf8') as f:json.dump(record,f,indent=2)
print(json.dumps(record));raise SystemExit(0 if result.wasSuccessful() else 1)
