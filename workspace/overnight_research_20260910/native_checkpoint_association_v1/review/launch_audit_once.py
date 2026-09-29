"""One bounded local audit child, using the reviewed no-retry process helper.

Only receipts and script hashes are read here. Scientific arrays are read by the
single audit child. Full child CPU includes imports and final evidence writes.
"""
import time
START=time.perf_counter()
import argparse
from datetime import datetime,timezone
import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path
import sys
import traceback

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
HELPER_SHA='ef943c7fbf803f3829b583e305a2fe1084236e4c8061651a44b810076e528d5e'
PRODUCTION_SHA='70d248f5b28854721549793f1e959e17988e8e9fbce271e199caeb1b90977353'
RESULT_SHA='8de5d5de10a02dd968a549f430876897bbed86c7f0b090681817a2991a951be9'
MODEL_SHA='6091dd01957e8028f98616209eccd5425e0e74ab059e96e1fcc3d23462599452'
EVALUATOR_SHA='323b5c6ef209f21552dac448b14d48013677b3568d126d863927a428eff17327'
SOURCES={'audit_actual_v2.py':'00b46cd56568e1ce43e50a92cfbbbe74fb45d39a49a0c9c4370ac8b9954f972f',
         'independent_association.py':'a2c298d9c108a7409fefaafbb91e9bdd28d54fe9fcdb3193881e9d667fd537f7'}
CUTOFF=datetime(2026,9,10,4,30,tzinfo=timezone.utc)
CAP=30.;CLEANUP_RESERVE=10.;FINALIZATION_CHARGE=1.;PRODUCER_TAIL_CHARGE=1.


def need(v,why):
    if not bool(v):raise AssertionError(why)


def sha(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for b in iter(lambda:f.read(1048576),b''):h.update(b)
    return h.hexdigest()


def read(path):return json.loads(Path(path).read_text(encoding='utf8'))


def write(path,data):
    with path.open('x',encoding='utf8') as f:json.dump(data,f,indent=2,allow_nan=False)


def approved_prior(production):
    need(production['status']=='COMPLETE_ONE_SAVED_ASSOCIATION_EVALUATION' and production['no_retries'] is True,'completed sole production')
    child=production['child'];need(child['accepted'] is True and child['termination_ambiguous'] is False and child['returncode']==0,'producer clean termination')
    need(production['producer_result_sha256']==RESULT_SHA,'exact producer result')
    wall=production['aggregate_wall_seconds']+PRODUCER_TAIL_CHARGE
    cpu=production['aggregate_cpu_seconds']+PRODUCER_TAIL_CHARGE
    need(all(math.isfinite(v) and 0<=v<CAP for v in (wall,cpu)),'finite cumulative pre-audit budget')
    return wall,cpu


def child_allowance(prior_wall,prior_cpu,elapsed_wall,process_cpu,seconds_to_cutoff):
    need(all(math.isfinite(v) and v>=0 for v in (prior_wall,prior_cpu,elapsed_wall,process_cpu,seconds_to_cutoff)),'finite budget operands')
    return min(CAP-prior_wall-elapsed_wall,CAP-prior_cpu-process_cpu,seconds_to_cutoff)-CLEANUP_RESERVE-FINALIZATION_CHARGE


def child_status(child):
    need(child['accepted'] is True and child['termination_ambiguous'] is False and child['returncode']==0,'audit child complete')
    need(not any(k in child for k in ('error','kill_error','termination_error','termination_probe_error')),'audit child clean evidence')


def launch(output):
    output.mkdir();receipt=dict(status='FAIL_AUDIT_PREFLIGHT',no_retry=True,scientific_array_reads_in_wrapper=0)
    child_cpu=0.;prior_wall=prior_cpu=0.
    try:
        need(os.name=='nt','reviewed Windows CPU helper')
        production_file=ROOT/'run-v1/result.json';need(sha(production_file)==PRODUCTION_SHA,'root-bound outer production receipt')
        production=read(production_file);prior_wall,prior_cpu=approved_prior(production)
        need(sha(ROOT/'run-v1/evaluation/result.json')==RESULT_SHA,'root-bound completed evaluator output')
        need(sha(ROOT/'launch_once.py')==HELPER_SHA,'reviewed one-child helper')
        for name,pin in SOURCES.items():need(sha(HERE/name)==pin,'frozen audit source '+name)
        spec=importlib.util.spec_from_file_location('qualified_one_child_helper',ROOT/'launch_once.py')
        helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper)
        capture=output/'capture';capture.mkdir()
        elapsed=time.perf_counter()-START;cpu=time.process_time()
        remaining=(CUTOFF-datetime.now(timezone.utc)).total_seconds()
        allowance=child_allowance(prior_wall,prior_cpu,elapsed,cpu,remaining)
        need(allowance>0,'enough remaining budget for child plus bounded cleanup/finalization')
        child_prior_wall=prior_wall+elapsed;child_prior_cpu=prior_cpu+cpu
        argv=[sys.executable,'-B',str(HERE/'audit_actual_v2.py'),'--evidence',str(ROOT/'run-v1/evaluation'),
          '--output',str(output/'evidence'),'--result-sha256',RESULT_SHA,'--model-sha256',MODEL_SHA,'--evaluate-sha256',EVALUATOR_SHA,
          '--prior-wall',repr(child_prior_wall),'--prior-cpu',repr(child_prior_cpu)]
        env=dict(os.environ,OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1',NUMEXPR_NUM_THREADS='1',PYTHONDONTWRITEBYTECODE='1')
        intent=dict(argv=argv,allowance_seconds=allowance,prior_wall=prior_wall,prior_cpu=prior_cpu,
            child_prior_wall=child_prior_wall,child_prior_cpu=child_prior_cpu,cleanup_reserve_seconds=CLEANUP_RESERVE,
            finalization_charge_seconds=FINALIZATION_CHARGE,producer_tail_charge_seconds=PRODUCER_TAIL_CHARGE,
            production_outer_sha256=PRODUCTION_SHA,producer_result_sha256=RESULT_SHA,helper_sha256=HELPER_SHA,sources=SOURCES,no_retry=True)
        write(output/'intent.json',intent)
        need(datetime.now(timezone.utc)<CUTOFF,'no late audit start')
        child=helper.run_child(argv,env,capture,allowance)
        receipt['child']=child;child_cpu=child['charged_cpu_seconds'];write(capture/'result.json',child)
        child_status(child)
        result=read(output/'evidence/result.json')
        need(result['status']=='PASS_INDEPENDENT_SAVED_ASSOCIATION_AUDIT','independent audit result')
        need(result['producer_result_sha256']==RESULT_SHA and result['all_new_H_equivalents']==28 and result['source_solver_calls']==0,'fixed audit accounting')
        need(result['audit_whole_process_cpu_seconds']<=child['process_cpu_seconds']+1e-6,'child includes audit final writes')
        for name,pin in SOURCES.items():need(sha(HERE/name)==pin,'audit source remains unchanged')
        receipt.update(status='COMPLETE_ONE_INDEPENDENT_ASSOCIATION_AUDIT',audit_result_sha256=sha(output/'evidence/result.json'),
            scientific_gate_pass=result['scientific_gate_pass'],auditor_reported_cpu_seconds=result['audit_whole_process_cpu_seconds'])
    except BaseException as exc:
        receipt.update(status='STOPPED_AUDIT_PROCESS_OR_EVIDENCE',error=repr(exc),traceback=traceback.format_exc())
    elapsed=time.perf_counter()-START;cpu=time.process_time()
    receipt.update(prior_wall_seconds=prior_wall,prior_cpu_seconds=prior_cpu,
        wrapper_and_child_wall_seconds_before_finalization=elapsed,wrapper_process_cpu_seconds_before_finalization=cpu,
        full_child_cpu_seconds=child_cpu,finalization_charge_seconds=FINALIZATION_CHARGE,
        aggregate_wall_seconds_charged=prior_wall+elapsed+FINALIZATION_CHARGE,
        aggregate_cpu_seconds_charged=prior_cpu+cpu+child_cpu+FINALIZATION_CHARGE,
        metric_note='Full child CPU measured after exit, including imports/final writes; wrapper own terminal writes conservatively charged1s.')
    if max(receipt['aggregate_wall_seconds_charged'],receipt['aggregate_cpu_seconds_charged'])>=CAP:
        receipt['status']='STOPPED_FINAL_AUDIT_BUDGET_EXCEEDED'
    write(output/'result.json',receipt);print(json.dumps(receipt))
    return 0 if receipt['status']=='COMPLETE_ONE_INDEPENDENT_ASSOCIATION_AUDIT' else 2


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args();raise SystemExit(launch(a.output))
