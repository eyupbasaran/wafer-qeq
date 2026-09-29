"""Save one fresh focused host-test record without changing prior evidence."""
import hashlib
import io
import json
from pathlib import Path
import unittest

HERE=Path(__file__).resolve().parent


def main():
    output=HERE/'tests-v1'
    output.mkdir(exist_ok=False)
    log=io.StringIO()
    suite=unittest.defaultTestLoader.discover(str(HERE),pattern='test_native_bundle.py')
    result=unittest.TextTestRunner(stream=log,verbosity=2).run(suite)
    with (output/'unittest.txt').open('x',encoding='utf-8') as handle:handle.write(log.getvalue())
    report={'status':'PASS' if result.wasSuccessful() else 'FAIL','tests_run':result.testsRun,
            'errors':len(result.errors),'failures':len(result.failures),
            'source_sha256':{name:hashlib.sha256((HERE/name).read_bytes()).hexdigest() for name in ('native_bundle.py','test_native_bundle.py','run_host_tests.py')},
            'scope':'CPU-only tiny numerical, layout and negative tests; no SDK or remote action.'}
    with (output/'result.json').open('x',encoding='utf-8') as handle:json.dump(report,handle,indent=2)
    print(json.dumps(report))
    return 0 if result.wasSuccessful() else 1


if __name__=='__main__':raise SystemExit(main())
