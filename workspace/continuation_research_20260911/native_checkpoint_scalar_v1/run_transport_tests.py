"""Preserve one fresh mocked transport and synthetic driver qualification attempt."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import time
import unittest

HERE=Path(__file__).resolve().parent
SOURCES=('launch_tiny.py','remote_runner.py','elf_gate.py','simulator_driver.py','test_transport.py','run_transport_tests.py')


def pins():
    return {name:hashlib.sha256((HERE/name).read_bytes()).hexdigest() for name in SOURCES}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True,type=Path)
    args=parser.parse_args()
    args.output.mkdir(parents=True,exist_ok=False)
    start=time.monotonic()
    before=pins()
    import test_transport
    suite=unittest.defaultTestLoader.loadTestsFromModule(test_transport)
    stream=io.StringIO()
    result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
    after=pins()
    stable=before==after
    with (args.output/'tests.txt').open('x',encoding='utf8') as handle:
        handle.write(stream.getvalue())
    report=dict(status='PASS_TRANSPORT_FIXTURE_TESTS' if result.wasSuccessful() and stable else 'FAIL_TRANSPORT_FIXTURE_TESTS',
                tests_run=result.testsRun,failures=len(result.failures),errors=len(result.errors),
                wall_seconds=time.monotonic()-start,ssh_processes=0,compiler_invocations=0,
                simulator_sessions=0,scientific_array_operations=0,
                actual_input_array_loads=0,synthetic_driver_tests=True,
                unchanged_tested_sources=stable,sources=before,post_test_sources=after)
    with (args.output/'result.json').open('x',encoding='utf8') as handle:
        json.dump(report,handle,indent=2)
    print(stream.getvalue())
    print(json.dumps(report,indent=2))
    return 0 if result.wasSuccessful() and stable else 2

if __name__=='__main__':
    raise SystemExit(main())

