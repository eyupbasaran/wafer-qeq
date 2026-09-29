import argparse,sys,unittest
from pathlib import Path
sys.dont_write_bytecode=True
p=argparse.ArgumentParser();p.add_argument('--abi',type=int,choices=(5,6),required=True);a=p.parse_args()
folder=Path(__file__).resolve().parent/f'abi{a.abi}';sys.path.insert(0,str(folder))
suite=unittest.TestSuite(unittest.defaultTestLoader.loadTestsFromName(n) for n in ('test_audit','test_runtime'))
raise SystemExit(0 if unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful() else 2)
