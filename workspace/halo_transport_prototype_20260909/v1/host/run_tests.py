"""Save focused local unit-test evidence exclusively, without rerunning fixtures."""
from pathlib import Path
import hashlib
import io
import json
import unittest
import test_protocol_fixture

HERE=Path(__file__).resolve().parent
output=HERE/'evidence-v1'
text_path=output/'unit-tests.txt'
json_path=output/'unit-tests.json'
if text_path.exists() or json_path.exists():
    raise FileExistsError('Preserve existing test evidence; no-clobber output')
stream=io.StringIO()
suite=unittest.defaultTestLoader.loadTestsFromModule(test_protocol_fixture)
result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
with text_path.open('x',encoding='utf8') as f:
    f.write(stream.getvalue())
def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
record={'status':'PASS' if result.wasSuccessful() else 'FAIL',
        'tests_run':result.testsRun,'failures':len(result.failures),'errors':len(result.errors),
        'protocol_script_sha256':digest(HERE/'protocol_fixture.py'),
        'test_script_sha256':digest(HERE/'test_protocol_fixture.py'),
        'runner_sha256':digest(Path(__file__)), 'transcript_sha256':digest(text_path),
        'scope':'Tiny host protocol and independent dense toy reference only; no saved-water reexecution, SDK or solver.'}
with json_path.open('x',encoding='utf8') as f:
    json.dump(record,f,indent=2)
print(json.dumps(record,indent=2))
raise SystemExit(0 if result.wasSuccessful() else 1)
