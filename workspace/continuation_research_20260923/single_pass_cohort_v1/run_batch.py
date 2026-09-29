"""Eight fixed sequential bounded cases; imports the preserved one-child watchdog."""
import argparse
import importlib.util
import json
from pathlib import Path
import sys
import time
import traceback
sys.dont_write_bytecode=True
import run_case as rc
HERE=Path(__file__).resolve().parent

def main(plan_sha):
    started=time.monotonic();plan=rc.load_plan(plan_sha)
    for case in plan['cases']:rc.check_pins(plan,case)
    watchdog=plan['local_once'];rc.need(rc.identity(watchdog['path'])=={k:watchdog[k] for k in ('bytes','sha256')},'Pinned local watchdog')
    for case in plan['cases']:
        rc.need(not (HERE/case['output']).exists() and not (HERE/case['capture']).exists(),'No previous cohort attempt')
    output=HERE/'batch-v1';output.mkdir(exist_ok=False);(HERE/'captures-v1').mkdir(exist_ok=True)
    with (output/'intent.json').open('x') as f:json.dump(dict(plan=rc.identity(HERE/'plan.json'),case_order=plan['case_order'],limit_seconds=960),f,indent=2)
    spec=importlib.util.spec_from_file_location('cohort_bounded_local_once',watchdog['path'])
    local=importlib.util.module_from_spec(spec);spec.loader.exec_module(local)
    result=dict(status='FAIL_OR_INCOMPLETE_FIXED_COHORT',cases=[],max_scientific_attempts=8,source_case_retries=0,
        native_execution=False,limit_seconds=960,plan=rc.identity(HERE/'plan.json'))
    oldargv=sys.argv
    try:
        for case in plan['cases']:
            rc.need(time.monotonic()-started<=840,'At least120s remain before another case')
            sys.argv=[str(watchdog['path']),'--output',str(HERE/case['capture']),'--limit','120',
                str(HERE/'run_case.py'),'--plan-sha256',plan_sha,'--case',case['case_id']]
            code=local.main()
            cap_path=HERE/case['capture']/'result.json';cap=json.loads(cap_path.read_text())
            result['cases'].append(dict(case_id=case['case_id'],watchdog_returncode=code,capture=rc.identity(cap_path),
                known_terminated=cap['known_terminated'],passed=cap['passed']))
            rc.need(cap['known_terminated'] and cap['failure'] is None and not cap.get('cpu_accounting_error'),
                'Watchdog failed or child termination unconfirmed; batch stops')
        rc.need(time.monotonic()-started<=960,'Batch elapsed limit')
        result['status']='COMPLETE_FIXED_EIGHT_CASES_REQUIRES_INDEPENDENT_AUDIT'
    except BaseException as exc:result.update(error=repr(exc),traceback=traceback.format_exc())
    finally:
        sys.argv=oldargv;result['wall_seconds']=time.monotonic()-started
        result['all_case_watchdogs_passed']=len(result['cases'])==8 and all(c['passed'] for c in result['cases'])
        with (output/'result.json').open('x') as f:json.dump(result,f,indent=2,allow_nan=False);f.write('\n')
    print(json.dumps(result,indent=2))
    return 0 if result['status'].startswith('COMPLETE_') and result['all_case_watchdogs_passed'] else 2

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--plan-sha256',required=True);a=p.parse_args();raise SystemExit(main(a.plan_sha256))
