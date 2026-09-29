"""Exclusive local source/model test receipt; no remote or device actions."""
import hashlib
import io
import json
from pathlib import Path
import unittest

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
out=HERE/'source-tests-v1'
out.mkdir()
stream=io.StringIO()
suite=unittest.defaultTestLoader.discover(str(HERE),pattern='test_source_model.py')
result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
with (out/'tests.txt').open('x') as f:f.write(stream.getvalue())
record={'status':'PASS' if result.wasSuccessful() else 'FAIL','tests':result.testsRun,
        'failures':len(result.failures),'errors':len(result.errors),
        'files':{p.relative_to(ROOT/'source').as_posix():{'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
                 for p in sorted((ROOT/'source').rglob('*')) if p.is_file()},
        'scope':'Source identities, ABI/resources and abstract epoch-contract models; no compile, SDK or source numerical execution.'}
with (out/'result.json').open('x') as f:json.dump(record,f,indent=2)
print(json.dumps(record,indent=2))
raise SystemExit(0 if result.wasSuccessful() else 1)
