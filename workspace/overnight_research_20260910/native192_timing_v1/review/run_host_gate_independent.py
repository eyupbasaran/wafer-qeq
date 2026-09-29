"""Save a fresh local host-gate result, never launch a process under test."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import unittest

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
p=argparse.ArgumentParser();p.add_argument('--output-name',required=True);a=p.parse_args()
assert a.output_name.startswith('independent-host-gate-v') and a.output_name.removeprefix('independent-host-gate-v').isdecimal()
out=HERE/a.output_name;out.mkdir();stream=io.StringIO()
suite=unittest.defaultTestLoader.discover(str(HERE),pattern='test_host_gate_independent.py')
result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
with (out/'tests.txt').open('x') as f:f.write(stream.getvalue())
record={'status':'PASS' if result.wasSuccessful() else 'FAIL','tests':result.testsRun,
        'failures':len(result.failures),'errors':len(result.errors),
        'files':{name:hashlib.sha256((ROOT/name).read_bytes()).hexdigest() for name in ('simulator_driver.py','remote_runner.py','launch_tiny.py','elf_gate.py')},
        'scope':'Local validators, mocked compiled-parameter and command gates, actual bootstrap AST and failed-transport capture; no SDK, compile, SSH or scientific run.'}
with (out/'result.json').open('x') as f:json.dump(record,f,indent=2)
print(json.dumps(record,indent=2));raise SystemExit(0 if result.wasSuccessful() else 1)
