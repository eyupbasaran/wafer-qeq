from pathlib import Path
import argparse
import io
import unittest
import stabilize as s

p=argparse.ArgumentParser();p.add_argument('--output-dir',type=Path,required=True);a=p.parse_args()
a.output_dir.mkdir(exist_ok=False)
suite=unittest.defaultTestLoader.discover(str(s.HERE),pattern='test_stabilize.py')
stream=io.StringIO();result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
with (a.output_dir/'tests.txt').open('x',encoding='utf8') as f:f.write(stream.getvalue())
rec={'status':'PASS' if result.wasSuccessful() else 'FAIL','tests_run':result.testsRun,
     'failures':len(result.failures),'errors':len(result.errors),'source_sha256':s.sha(s.HERE/'stabilize.py'),
     'plan_sha256':s.sha(s.HERE/'PLAN.md'),'test_sha256':s.sha(s.HERE/'test_stabilize.py')}
s.write_json(a.output_dir/'result.json',rec);print(stream.getvalue());print(rec)
raise SystemExit(0 if result.wasSuccessful() else 1)
