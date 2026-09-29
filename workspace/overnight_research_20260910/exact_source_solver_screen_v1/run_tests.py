"""Exclusive capture of the small host protocol tests, without full-water solves."""
import io
import json
import unittest
from preflight import HERE,sha

def main():
    output=HERE/'tests-v1';output.mkdir(exist_ok=False)
    stream=io.StringIO()
    suite=unittest.defaultTestLoader.discover(str(HERE),pattern='test_screen.py')
    result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
    with (output/'unittest.txt').open('x',encoding='utf8') as handle:handle.write(stream.getvalue())
    record={'status':'PASS' if result.wasSuccessful() else 'FAIL','tests_run':result.testsRun,
        'errors':len(result.errors),'failures':len(result.failures),
        'source_sha256':{n:sha(HERE/n) for n in ('preflight.py','screen.py','test_screen.py','analyze_results.py')},
        'scope':'Small CPU fixtures only. No rerun of the36 prescribed full-water solves.'}
    with (output/'result.json').open('x',encoding='utf8') as handle:json.dump(record,handle,indent=2)
    print(json.dumps(record))
    return 0 if result.wasSuccessful() else 1

if __name__=='__main__':raise SystemExit(main())
