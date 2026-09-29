"""Post-hoc mathematical objective diagnostics, never an acceptance gate or solver."""
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import sys
sys.dont_write_bytecode=True
import numpy as np
HERE=Path(__file__).resolve().parent
AUDITOR_SHA='c4f23866ccdf3a02f1a1ca87f23082693d7e9b06ff73c13a76bde97d4cfa0137'

def need(ok,label):
    if not bool(ok):raise ValueError(label)
def ident(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def scalar_dot(a,b):return math.fsum(float(x)*float(y) for x,y in zip(a,b))
def project64(q):return q-np.float64(math.fsum(map(float,q))/q.size)
def diagnostics(h,chi,q,ref):
    q=np.asarray(q,dtype='f8');ref=np.asarray(ref,dtype='f8')
    g=np.asarray(h@ref+chi);error=q-ref
    raw_linear=scalar_dot(error,g);raw_quadratic=0.5*scalar_dot(error,h@error)
    qf=project64(q);rf=project64(ref);ef=qf-rf;gf=np.asarray(h@rf+chi)
    feasible_linear=scalar_dot(ef,gf);feasible_quadratic=0.5*scalar_dot(ef,h@ef)
    curvature=scalar_dot(rf,h@rf)
    return dict(raw_charge_sum=math.fsum(map(float,q)),raw_linear_objective_difference=raw_linear,
        raw_quadratic_objective_difference=raw_quadratic,raw_objective_difference=raw_linear+raw_quadratic,
        posthoc_fp64_neutral_charge_sum=math.fsum(map(float,qf)),
        neutralized_objective_difference=feasible_linear+feasible_quadratic,
        neutralized_linear_difference=feasible_linear,neutralized_quadratic_difference=feasible_quadratic,
        neutralized_relative_energy_norm=math.sqrt(2*feasible_quadratic/curvature) if curvature>0 and feasible_quadratic>=0 else None,
        neutralized_max_charge_error=float(np.max(np.abs(ef))),reference_curvature=curvature,
        native_output_modified=False,neutralization_is_posthoc_fp64_diagnostic=True,
        physical_energy_units_assigned=False,force_error_evaluated=False,acceptance_gate_changed=False)

def main():
    path=HERE/'objective-diagnostic-v1.json';need(not path.exists(),'Exclusive posthoc diagnostic')
    raw=(HERE/'audit_saved.py').read_bytes();need(ident(raw)['sha256']==AUDITOR_SHA,'Frozen independently reviewed auditor')
    spec=importlib.util.spec_from_file_location('objective_existing_auditor',HERE/'audit_saved.py')
    a=importlib.util.module_from_spec(spec);exec(compile(raw,str(HERE/'audit_saved.py'),'exec'),a.__dict__)
    saved=json.loads((HERE/'audit-result-v1.json').read_bytes())
    need(saved['status']=='PASS_ALL_FOUR_OWNER_FIRST_OUTCOMES_AUDITED' and saved['audited_outcome_count']==4,'All saved scientific outcomes already audited')
    plan=a.verify_plan();g=a.helpers();r=a.recurrence_helpers(g);problem=g.load_problem(plan,r)
    reports=[]
    for case in saved['cases']:
        root=HERE/'cases'/case['case_id']
        need(case['full_replay_performed'] and case['completed_scientific_outcome'],'Complete audited outcome')
        for name,pin in case['source_case_files'].items():need(ident((root/name).read_bytes())==pin,'Exact audited case '+name)
        with np.load(root/'vectors.npz',allow_pickle=False) as z:q=z['last_q'].copy()[problem['inverse']]
        reports.append(dict(case_id=case['case_id'],candidate_status=case['candidate_status'],
            independent_endpoint=case['endpoint'],**diagnostics(problem['h64'],problem['chi'],q,problem['reference'])))
    output=dict(status='COMPLETE_POSTHOC_QUADRATIC_OBJECTIVE_DIAGNOSTICS',cases=reports,
        formula='F(q)=chi^Tq+0.5q^THq; F(q)-F(qref)=e^T(Hqref+chi)+0.5e^THe',
        interpretation='Mathematical objective sensitivity in the represented input model only; no force/trajectory accuracy or physical significance established.',
        units='Unassigned represented-model objective units; no eV or kcal/mol claim',
        endpoint_acceptance_unchanged=True,scientific_solver_reruns=0,native_execution=False,
        saved_audit_identity=ident((HERE/'audit-result-v1.json').read_bytes()),script_identity=ident(Path(__file__).read_bytes()))
    with path.open('x') as f:json.dump(output,f,indent=2,allow_nan=False)
    print(json.dumps(output,indent=2))

if __name__=='__main__':main()
