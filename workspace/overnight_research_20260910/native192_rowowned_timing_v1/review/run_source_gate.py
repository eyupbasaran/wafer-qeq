"""Save exclusive local model/source gate evidence; never compile or import SDK."""
from pathlib import Path
import difflib
import hashlib
import io
import json
import unittest
import test_device_source as suite

out = Path(__file__).resolve().parent / 'source-gate-v3'
out.mkdir(exist_ok=False)
stream = io.StringIO()
result = unittest.TextTestRunner(stream=stream, verbosity=2).run(unittest.defaultTestLoader.loadTestsFromModule(suite))
(out/'tests.txt').write_text(stream.getvalue(),encoding='utf-8')
inventory=[]
diff=[]
for p in sorted(suite.NEW.parents[2].rglob('*')):
    if not p.is_file():
        continue
    rel=p.relative_to(suite.NEW.parents[2])
    before=suite.OLD.parents[2]/rel
    body=p.read_bytes()
    inventory.append(dict(path=rel.as_posix(),bytes=len(body),sha256=hashlib.sha256(body).hexdigest(),
                          identical_to_prior=body==before.read_bytes()))
    if body!=before.read_bytes():
        diff.extend(difflib.unified_diff(suite.text(before).splitlines(True),suite.text(p).splitlines(True),
                                        fromfile='native192_timing_v1/'+rel.as_posix(),
                                        tofile='native192_rowowned_timing_v1/'+rel.as_posix()))
(out/'source.diff').write_text(''.join(diff),encoding='utf-8')
data=dict(status='PASS' if result.wasSuccessful() else 'FAIL',tests=result.testsRun,
          failures=len(result.failures),errors=len(result.errors),source_inventory=inventory,
          compiled=False,simulator=False,ssh=False,new_declared_array_bytes_per_pe=128,
          caveat='Protocol/source model tests do not prove compiler resource allocation or device progress.')
(out/'result.json').write_text(json.dumps(data,indent=2),encoding='utf-8')
print(stream.getvalue())
print(json.dumps(data,indent=2))
raise SystemExit(0 if result.wasSuccessful() else 2)
