"""Reconcile non-overlapping evidence counts; never recalculate or rerun solves."""
import collections
import datetime as dt
import hashlib
import json
from pathlib import Path
R=Path(__file__).resolve().parent;W=R.parent
SOURCES={
    'native':'openmm_native_residual_readback_20261002_v1/RESULTS.json',
    'factorial':'openmm_gauge_factorial_20261002_v1/RESULTS.json',
    'boundary':'openmm_prospective_boundary_20261002_v1/RESULTS.json',
    'replay':'openmm_cg_gauge_replay_20261002_v1/RESULTS.json',
    'alpha':'openmm_gauge_alpha_intervention_20261002_v1/RESULTS.json',
    'regression':'openmm_upstream_static_regression_20261002_v1/RESULTS.json',
    'water':'openmm_water_response_20261002_v1/TERMINAL_SCOPE.json',
    'source_freshness':'openmm_upstream_review_20261002_v1/CURRENT_SOURCE_CHECK.json',
    'raw_recovery':'openmm_native_residual_readback_20261002_v1/READBACK_RECOVERY_VALIDATION.json',
    'raw_discrepancy':'openmm_native_residual_readback_20261002_v1/READBACK_BYTE_DISCREPANCY.json',
    'logger':'local_log_integrity_20261002_v1/RESULTS.json'
}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    s={k:json.loads((W/p).read_text()) for k,p in SOURCES.items()}
    old=s['native']['rows'];new=[r for r in s['factorial']['rows'] if r['new_endpoint']]
    assert len(old)==432 and len(new)==72
    keys={(r['name'],r['point']) for r in old}
    for row in new:
        key=('official-'+row['name'],row['point']);assert key not in keys;keys.add(key)
    assert len(keys)==504
    counts=dict(collections.Counter(r['verdict'] for r in old+new));assert counts=={'passes_native_pme':460,'violates_native_pme':44}
    b=s['boundary'];assert b['endpoints']==30 and b['contexts']==18 and b['all_predictions_matched'] and b['all_control_gates_passed']
    assert b['all_repetitions_word_identical'] and b['exact_inconsistent_pairs']==3
    replay=s['replay'];matched=[c['fixture'] for c in replay['cases'] if c['qualifies_numerically_corresponding']]
    assert len(matched)==3 and not replay['all_charge_words_equal']
    alpha=s['alpha'];assert alpha['all_native_residuals_passed'] and alpha['all_cold_charge_gates_passed']
    assert alpha['prior_replay_unqualified_cases']==['unequal-pos-gauge']
    regression=s['regression'];assert regression['all_passed']
    calls=sum(r['passed'] for r in regression['rows']);assert calls==68
    assert s['water']['native_processes_started']==s['water']['completed_response_endpoints']==s['water']['qualification_solves_completed']==0
    assert s['source_freshness']['solver_body_identical_to_tested_pin'] and not s['source_freshness']['runtime_current_head_executed']
    result={'utc':dt.datetime.now(dt.timezone.utc).isoformat(),
        'native_pme_distinct_response_endpoints':504,'native_pme_counts':counts,'boundary_endpoints_not_in_native_pme_count':30,
        'boundary_process_contexts':18,'boundary_predicted_classifications':12,'boundary_predictions_matched':12,
        'boundary_repeated_exact_inconsistent_pairs':3,'boundary_repeats_one_positive_size_not_three_independent_fixtures':True,
        'factorial_new_endpoints':72,'factorial_exposed_endpoints_not_counted_twice':72,
        'warm_CG_native_violations':[{k:r[k] for k in ['fixture','point','rms_over_tolerance']} for r in s['factorial']['rows'] if r['method']=='cg' and r['verdict']=='violates_native_pme'],
        'replay_numerical_correspondence_pass_count':3,'replay_case_count':4,'replay_unqualified':['unequal-pos-gauge'],
        'alpha_counterfactual_native_pass_count':4,'alpha_counterfactual_max_native_rms':max(c['native_rms'] for c in alpha['cases']),
        'selected_upstream_static_calls_passed':calls,'selected_upstream_calls_per_build':34,
        'water_response_endpoints':0,'planned_water_response_endpoints':288,'water_block':4551,
        'source_freshness':{k:s['source_freshness'][k] for k in ['latest_release','head_sha','solver_body_identical_to_tested_pin','runtime_current_head_executed']},
        'sources':[{'id':k,'path':p,'bytes':(W/p).stat().st_size,'sha256':sha(W/p)} for k,p in SOURCES.items()],
        'interpretation':'Reproducible Reference-only stopping-contract and metamorphic verification result with bounded causal evidence. Not independent-machine reproduction, production MD impact, a new PCG theorem or confirmed publication readiness.',
        'excluded_from_endpoint_aggregation':'Readback qualifications, replay iterations, counterfactual steps, upstream function calls, blocked water endpoints and earlier discovery/scaling tests are not pooled as independent response endpoints.'}
    with (R/'EVIDENCE_SUMMARY.json').open('x',encoding='utf-8') as f:json.dump(result,f,indent=2)
    print(json.dumps({k:v for k,v in result.items() if k not in ['sources','source_freshness','warm_CG_native_violations']}),flush=True)
if __name__=='__main__':main()
