"""Fresh bounded stdlib ledger test record; preserve failed attempts."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import time
import unittest

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();args.output.mkdir(parents=True,exist_ok=False)
    started=time.monotonic()
    import test_ledger
    stream=io.StringIO()
    result=unittest.TextTestRunner(stream=stream,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromModule(test_ledger))
    with (args.output/'tests.txt').open('x',encoding='utf8') as f:f.write(stream.getvalue())
    report=dict(status='PASS_LEDGER_TESTS' if result.wasSuccessful() else 'FAIL_LEDGER_TESTS',
        tests_run=result.testsRun,failures=len(result.failures),errors=len(result.errors),
        wall_seconds=time.monotonic()-started,solver_invocations=0,scientific_array_operations=0,
        sources={name:hashlib.sha256((Path(__file__).parent/name).read_bytes()).hexdigest()
                 for name in ('ledger.py','test_ledger.py','run_tests.py')})
    with (args.output/'result.json').open('x',encoding='utf8') as f:json.dump(report,f,indent=2)
    print(stream.getvalue());print(json.dumps(report,indent=2))
    return 0 if result.wasSuccessful() else 2

if __name__=='__main__':raise SystemExit(main())
