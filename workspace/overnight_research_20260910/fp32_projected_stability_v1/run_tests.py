from pathlib import Path
import json
import unittest
from fp32_screen import sha
HERE=Path(__file__).resolve().parent
out=HERE/'tests-v1';out.mkdir(exist_ok=False)
with (out/'tests.txt').open('x',encoding='utf8') as f:
    result=unittest.TextTestRunner(stream=f,verbosity=2).run(unittest.defaultTestLoader.discover(str(HERE),pattern='test_fp32_screen.py'))
record={'status':'PASS' if result.wasSuccessful() else 'FAIL','tests_run':result.testsRun,
        'failures':len(result.failures),'errors':len(result.errors),'script_sha256':sha(HERE/'fp32_screen.py'),
        'test_sha256':sha(HERE/'test_fp32_screen.py'),'plan_sha256':sha(HERE/'PLAN.md')}
with (out/'result.json').open('x',encoding='utf8') as f:json.dump(record,f,indent=2)
print(json.dumps(record));raise SystemExit(0 if result.wasSuccessful() else 1)
