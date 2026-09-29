"""Post-run parser qualification on saved evidence; no source/network execution."""
import argparse
import hashlib
import json
from pathlib import Path
import time
import traceback
import unittest

import audit_pilot_v3 as a
import test_pilot_custody as custody
import test_pilot_audit_v2 as local_tests

custody.a = a
local_tests.a = a
local_tests.prior.a = a


class Serialization(unittest.TestCase):
    def test_exact_linux_and_local_windows(self):
        obj={'scope':'fixed','steps':[0,100],'nested':{'key':True}}
        linux=(json.dumps(obj,indent=2,allow_nan=False)+'\n').encode()
        windows=linux.replace(b'\n',b'\r\n')
        a.remote_protocol_custody(linux,windows,obj)
        a.remote_protocol_custody(linux,linux,obj)
        for remote in (windows,linux+b' ',json.dumps(obj).encode(),linux.replace(b'100',b'101')):
            with self.subTest(remote=remote),self.assertRaises(ValueError):
                a.remote_protocol_custody(remote,windows,obj)
        with self.assertRaises(ValueError):
            a.remote_protocol_custody(linux,windows.replace(b'100',b'101'),obj)


def main():
    start=time.perf_counter()
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True)
    args=ap.parse_args();args.output.mkdir()
    suite=unittest.TestSuite([unittest.defaultTestLoader.loadTestsFromTestCase(custody.Custody),
        unittest.defaultTestLoader.loadTestsFromTestCase(local_tests.LocalIntent),
        unittest.defaultTestLoader.loadTestsFromTestCase(Serialization)])
    tests=unittest.TextTestRunner(verbosity=2).run(suite)
    result=dict(schema='post-run-pilot-parser-qualification-v3',prospective_qualification=False,
        actual_source_runs=0,actual_network_connections=0,tests=tests.testsRun,
        test_failures=len(tests.failures),test_errors=len(tests.errors),
        auditor_sha256=a.sha(Path(a.__file__).read_bytes()))
    if tests.wasSuccessful():
        try:
            result['pipeline']=a.audit(a.HERE,'ebcf1798d6bff43e5f5d25d3e6e7c8ae141e58a85e38327ed89945e8ace06e5c')
            result['status']='PASS_POSTRUN_PARSER_QUALIFICATION'
        except Exception as exc:
            result.update(status='FAIL_POSTRUN_PARSER_QUALIFICATION',error=repr(exc),traceback=traceback.format_exc())
            # Independently report every state/parser stage once even if the
            # complete pipeline stopped earlier. No generated trajectory or H.
            root=a.HERE/'retrieved/pilot-r1-100'
            texts={name:a.regular_bytes(root/name,a.FILE_CAP).decode() for name in
                   ('data.water','state.dump','log.lammps','stdout.txt','stderr.txt')}
            stages={
                'data':lambda:a.evaluate_texts.__globals__['parse_data'](texts['data.water']),
                'dump':lambda:a.evaluate_texts.__globals__['parse_states'](texts['state.dump']),
                'log_thermo':lambda:a.evaluate_texts.__globals__['parse_thermo'](texts['log.lammps']),
                'stdout_thermo':lambda:a.evaluate_texts.__globals__['parse_thermo'](texts['stdout.txt']),
                'all_state':lambda:a.evaluate_texts(*(texts[name] for name in
                    ('data.water','state.dump','log.lammps','stdout.txt','stderr.txt'))),
            }
            result['downstream_stages']={}
            for name,fn in stages.items():
                try:
                    value=fn()
                    result['downstream_stages'][name]={'status':'PASS'}
                    if name=='all_state':result['downstream_stages'][name]['value']=value
                except Exception as stage_exc:
                    result['downstream_stages'][name]={'status':'FAIL','error':repr(stage_exc)}
    else:result['status']='FAIL_SYNTHETIC_GATES'
    result.update(active_wall_seconds=time.perf_counter()-start,
                  process_cpu_seconds_before_terminal_write=time.process_time())
    if result['active_wall_seconds']>10 or result['process_cpu_seconds_before_terminal_write']>10:
        result['status']='FAIL_QUALIFICATION_BUDGET'
    with (args.output/'result.json').open('x',encoding='utf8') as f:
        json.dump(result,f,indent=2,allow_nan=False);f.write('\n')
    print(json.dumps({k:result[k] for k in ('status','active_wall_seconds','process_cpu_seconds_before_terminal_write')}))
    return 0 if result['status']=='PASS_POSTRUN_PARSER_QUALIFICATION' else 2


if __name__=='__main__':raise SystemExit(main())
