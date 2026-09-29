"""One fixed sequential twelve-case batch; no retry and no implicit preparation."""
import argparse
import importlib.util
import json
from pathlib import Path
import sys
import time
import traceback
sys.dont_write_bytecode=True
import prepare
import run_case as rc
HERE=Path(__file__).resolve().parent


def main(plan_sha):
    started=time.monotonic();rc.need(rc.identity(HERE/'plan.json')['sha256']==plan_sha,'Explicit frozen twelve-case plan')
    plan=json.loads((HERE/'plan.json').read_bytes());rc.need(plan==prepare.prospective(),'Exact complete prospective plan')
    for case in plan['cases']:
        rc.check_pins(plan,case)
        rc.need(not(HERE/'cases'/case['case_id']).exists() and not(HERE/('capture-'+case['case_id']+'-v1')).exists(),'No prior case attempt')
    watchdog=plan['dependencies']['outer_watchdog']
    spec=importlib.util.spec_from_file_location('generality_one_child_watchdog',watchdog['path']);local=importlib.util.module_from_spec(spec);spec.loader.exec_module(local)
    out=HERE/'batch-v1';out.mkdir(exist_ok=False)
    with (out/'intent.json').open('x') as f:json.dump(dict(plan=rc.identity(HERE/'plan.json'),case_order=plan['case_order'],limit_seconds=1440),f,indent=2)
    result=dict(status='INCOMPLETE_FIXED_TWELVE_CASES',cases=[],max_scientific_attempts=12,source_case_retries=0,
        native_execution=False,limit_seconds=1440,plan=rc.identity(HERE/'plan.json'))
    oldargv=sys.argv
    try:
        for case in plan['cases']:
            rc.need(time.monotonic()-started<=1320,'At least120 seconds remain before another case')
            capture=HERE/('capture-'+case['case_id']+'-v1')
            sys.argv=[str(watchdog['path']),'--output',str(capture),'--limit','120',str(HERE/'run_case.py'),'--plan-sha256',plan_sha,'--case-id',case['case_id']]
            code=local.main();cap=json.loads((capture/'result.json').read_bytes())
            result['cases'].append(dict(case_id=case['case_id'],watchdog_returncode=code,capture=rc.identity(capture/'result.json'),known_terminated=cap['known_terminated'],passed=cap['passed']))
            rc.need(cap['known_terminated'] and cap['failure'] is None and not cap.get('cpu_accounting_error'),'Infrastructure or unresolved termination stops batch')
        rc.need(time.monotonic()-started<=1440,'Whole batch bound')
        result['status']='COMPLETE_FIXED_TWELVE_CASES_REQUIRES_INDEPENDENT_AUDIT'
    except BaseException as exc:result.update(error=repr(exc),traceback=traceback.format_exc())
    finally:
        sys.argv=oldargv;result['wall_seconds']=time.monotonic()-started
        result['all_case_watchdogs_passed']=len(result['cases'])==12 and all(c['passed'] for c in result['cases'])
        with (out/'result.json').open('x') as f:json.dump(result,f,indent=2,allow_nan=False)
    print(json.dumps(result,indent=2))
    return 0 if result['status'].startswith('COMPLETE_') else 2


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--plan-sha256',required=True);args=p.parse_args();raise SystemExit(main(args.plan_sha256))
