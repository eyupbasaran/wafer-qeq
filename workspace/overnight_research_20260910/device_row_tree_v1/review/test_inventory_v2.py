"""Synthetic package-schema mutation checks for audit-only v2 correction."""
import time
START=time.perf_counter()
import argparse
import copy
import json
from pathlib import Path
import unittest
from audit_actual_v2 import check_package_contract,PE_SHA,LAYOUT_SHA,MODEL_SHA,sha

MANIFEST='dfeeab260e882b1aa431fab548a47a1b8072d2092bd6579d6c362e1b139a4259'


def fixture():
    pins={'PLAN.md':'2bbc4920d3962e6a2a0cf2ab367935025f91cbc430f679620c28791285d5dc65',
          'device/SOURCE_REVIEW.md':'9c08a520142a77f571a2d2551f54c60c0e8eb29a2bd6e787fdf41a8f9953ea09',
          'model.py':MODEL_SHA,'simulator_driver.py':'63f31bb6d050aa6cb1c1db13ccfebf59efd628b879381e6a14c48f70b4c98b5c',
          'remote_runner.py':'unused-here-bound-by-package','elf_gate.py':'unused-here-bound-by-package',
          'device/layout_halo.csl':LAYOUT_SHA,'device/pe_row_tree.csl':PE_SHA,
          'fixture.json':MANIFEST,'arrays.npz':'unused-here-bound-by-package'}
    return {k:dict(bytes=1,sha256=v) for k,v in pins.items()}


class Tests(unittest.TestCase):
    def test_exact_ten_member_contract(self):check_package_contract(fixture(),MANIFEST)
    def test_each_missing_or_extra_member_rejected(self):
        for name in fixture():
            d=fixture();d.pop(name)
            with self.assertRaises(AssertionError):check_package_contract(d,MANIFEST)
        d=fixture();d['extra']={}
        with self.assertRaises(AssertionError):check_package_contract(d,MANIFEST)
    def test_reviewed_metadata_and_driver_pin_mutation_rejected(self):
        for name in ('PLAN.md','device/SOURCE_REVIEW.md','simulator_driver.py','fixture.json'):
            d=fixture();d[name]['sha256']='0'*64
            with self.assertRaises(AssertionError):check_package_contract(d,MANIFEST)
    def test_original_failed_auditor_is_preserved(self):
        root=Path(__file__).resolve().parent
        self.assertEqual(sha(root/'audit_actual.py'),'15cb6bbccfbe6ab314ffb721dee234a4cf96175d5d45f7ba435b06aa54ec9370')


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args();a.output.mkdir()
    r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests))
    record=dict(status='PASS' if r.wasSuccessful() else 'FAIL',tests=r.testsRun,
        failures=[(str(t),v) for t,v in r.failures+r.errors],scope='Synthetic inventory mutation; no capture audit/SDK/source work',
        wall_seconds=time.perf_counter()-START,whole_process_cpu_seconds=time.process_time(),
        scripts={q.name:sha(q) for q in [Path(__file__),Path(__file__).with_name('audit_actual_v2.py')]})
    with (a.output/'result.json').open('x',encoding='utf8') as f:json.dump(record,f,indent=2)
    print(json.dumps(record));return 0 if r.wasSuccessful() else 2

if __name__=='__main__':raise SystemExit(main())
