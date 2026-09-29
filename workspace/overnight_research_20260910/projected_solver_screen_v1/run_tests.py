from pathlib import Path
import json
import unittest
from projected_screen import sha

HERE=Path(__file__).resolve().parent
out=HERE/'tests-v1';out.mkdir(exist_ok=False)
suite=unittest.defaultTestLoader.discover(str(HERE),pattern='test_projected_screen.py')
with (out/'output.txt').open('x',encoding='utf8') as stream:
    result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
record={'status':'PASS' if result.wasSuccessful() else 'FAIL','tests':result.testsRun,
        'failures':len(result.failures),'errors':len(result.errors),
        'script_sha256':sha(HERE/'projected_screen.py'),'test_sha256':sha(HERE/'test_projected_screen.py')}
with (out/'result.json').open('x',encoding='utf8') as f:json.dump(record,f,indent=2)
print(json.dumps(record))
raise SystemExit(0 if result.wasSuccessful() else 1)
