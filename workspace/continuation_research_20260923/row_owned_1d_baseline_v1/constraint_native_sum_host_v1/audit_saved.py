"""Unchanged independent endpoint/census checker with exact new case routing."""
import argparse,hashlib,json,types
from pathlib import Path
HERE=Path(__file__).resolve().parent
PARENT=HERE.parent/'constraint_residual_update_host_v1/audit_saved.py'
PIN='5acec5cd3c46676f5a441e2cd65e1a3d2daf14c1fd5a062bc39375744f02e5ff'
CASE='frame997-constraint-residual-update-native-sum'

def audit(plan,result):
    raw=PARENT.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=PIN:raise ValueError('Pinned independent parent auditor')
    module=types.ModuleType('independent_native_sum_endpoint_auditor');module.__file__=str(Path(__file__).resolve())
    exec(compile(raw,str(PARENT),'exec'),module.__dict__)
    module.HERE=HERE;module.CASE=CASE
    report=module.audit(plan,result)
    saved=json.loads((HERE/'cases'/CASE/'result.json').read_bytes());counts=saved['counts']
    total=counts['global_scalar_reductions_fp32']
    module.need(counts['source_associated_scalar_lanes']==total and counts['source_associated_local_FP32_additions']==2000*total
                and counts['source_associated_global_FP32_additions']==999*total,'Every SUM uses source association')
    module.need(PARENT.read_bytes()==raw,'Independent parent checker unchanged')
    report.update(parent_auditor_sha256=PIN,source_associated_scalar_lanes=total,
        native_division_sqrt_or_task_execution_reproduced=False)
    return report

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--plan-sha256',required=True);p.add_argument('--result-sha256',required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args()
    if a.output.exists():raise ValueError('Fresh independent audit output')
    report=audit(a.plan_sha256,a.result_sha256)
    with a.output.open('x') as f:json.dump(report,f,indent=2,allow_nan=False)
    print(json.dumps({k:report[k] for k in ('status','qualified','endpoint','counts')},indent=2))
