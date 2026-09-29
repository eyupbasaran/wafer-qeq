"""LOCAL descriptive comparison: preserve valid secondary failures, never relax native release."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
V1_SHA='ab7446b375c0425787b1b10883fdf925f688b5d80e3bbf1a7a765ccff34f55de'
NUM_SHA='6d249a375ea4e5d49df224c3c662076baf434d345e1d8cf525167a65f087add6'
raw=(HERE/'compare.py').read_bytes()
if hashlib.sha256(raw).hexdigest()!=V1_SHA:raise ValueError('Unchanged reviewed v1 reader required')
spec=importlib.util.spec_from_file_location('immutable_sdk_comparison_v1',HERE/'compare.py')
c=importlib.util.module_from_spec(spec);sys.modules[spec.name]=c;spec.loader.exec_module(c)
PASS='PASS_HOST_FP64_PROXY_NUMERICAL_SCREEN_ONLY'

def classify(row):
    t=c.THRESHOLDS
    for name in ('host_fp64_proxy_residual','projected_product_error_relative','true_projected_relative_residual',
                 'charge_max_abs_error','scaled_neutrality'):
        c.need(type(row[name]) in (int,float) and c.np.isfinite(row[name]) and row[name]>=0,'Finite nonnegative screen metric '+name)
    endpoint=(row['true_projected_relative_residual']<=t['endpoint_residual'] and
              row['charge_max_abs_error']<=t['endpoint_charge_max_abs'] and row['scaled_neutrality']<=t['endpoint_scaled_neutrality'])
    proxy=row['host_fp64_proxy_residual']<=t['online_residual'] and row['scaled_neutrality']<=t['endpoint_scaled_neutrality']
    true_online=row['true_projected_relative_residual']<=t['online_residual'] and row['scaled_neutrality']<=t['endpoint_scaled_neutrality']
    # Exact branch order of the pinned September 23 helper, with no changed threshold.
    if proxy and not endpoint:decision='FAIL_HOST_FP64_PROXY_UNSAFE_ENDPOINT_ACCEPTANCE_RISK'
    elif row['projected_product_error_relative']>t['projected_product_screen_budget']:decision='INDETERMINATE_HOST_FP64_PROXY_ERROR_BUDGET'
    elif true_online and not proxy:decision='INDETERMINATE_HOST_FP64_PROXY_FALSE_REJECTION_RISK'
    elif endpoint:decision=PASS
    else:decision='INDETERMINATE_FIXED_INPUT_OUTSIDE_ENDPOINT_GATES'
    return dict(decision=decision,endpoint_joint_pass=bool(endpoint),host_fp64_proxy_online_gate=bool(proxy),
                true_residual_online_threshold_gate=bool(true_online),actual_device_online_acceptance_proven=False)

def validate_quality(q,arm,receipt,capture,producer,oracle):
    c.exact_fields(q,dict(status='COMPLETE_SECONDARY_QEQ_PRODUCT_QUALITY_DIAGNOSTIC',arm=arm,
        secondary_analysis=True,primary_operator_gate_changed=False,full_solver_qualified=False,actual_device_online_acceptance_proven=False))
    c.need(q['receipt']==receipt and q['capture']==capture,'Quality binds exact terminal capture')
    c.need(q['producer']==producer and q['coordinate_oracle']==oracle,'Reviewed quality producer and coordinates')
    c.need(q['numerical_helper']['sha256']==NUM_SHA,'Unchanged numerical helper')
    c.need(q['input_words_original_sha256']==c.INPUT_SHA and q['thresholds']==c.THRESHOLDS,'Frozen inputs and unchanged thresholds')
    c.need([r['checkpoint_update'] for r in q['cases']]==[55,48],'Exactly q55 then q48')
    for row in q['cases']:
        c.exact_fields(row,classify(row))
        margins=dict(endpoint_residual=c.THRESHOLDS['endpoint_residual']-row['true_projected_relative_residual'],
          endpoint_charge=c.THRESHOLDS['endpoint_charge_max_abs']-row['charge_max_abs_error'],
          neutrality=c.THRESHOLDS['endpoint_scaled_neutrality']-row['scaled_neutrality'],
          proxy_online=c.THRESHOLDS['online_residual']-row['host_fp64_proxy_residual'],
          projected_product_budget=c.THRESHOLDS['projected_product_screen_budget']-row['projected_product_error_relative'])
        c.need(row['margins']==margins,'Reported screen margins match unchanged thresholds')
    passed=all(row['decision']==PASS for row in q['cases'])
    c.need(type(q['all_cases_pass_screen']) is bool and q['all_cases_pass_screen']==passed,'Consistent all-cases screen flag')
    return passed

def descriptive_comparisons(records,quality):
    out={}
    for arm in ('dense','sparse'):
        comparable=quality['sdk']['all_cases_pass_screen'] and quality[arm]['all_cases_pass_screen']
        out[arm]={}
        for metric in records['sdk']:
            item=c.ratio(records['sdk'][metric],records[arm][metric])
            item.update(quality_comparable_under_secondary_screen=bool(comparable),quality_qualified_ratio=bool(comparable),
              accepted_solve_speedup=False,interpretation=(
                'Observed whole-implementation cycles; both pass the secondary product screen; no accepted-solve speedup'
                if comparable else 'DESCRIPTIVE RAW-CYCLE RATIO ONLY: secondary product-quality screen did not pass; NOT quality-qualified or accepted-solve speedup'))
            out[arm][metric]=item
    return out

def run(args):
    output=Path(args.output).resolve();c.need(output.parent==HERE and not output.exists(),'Exclusive v2 output in owned folder')
    evidence={};fixed={name:c.read(c.W/name,pin,evidence) for name,pin in c.PINS.items()}
    c.read(HERE/'compare.py',V1_SHA,evidence)
    numeric=c.W.parent/'continuation_research_20260923/parallel_checkpoint_screen_v1/numerics/screen_numerics.py'
    c.read(numeric,NUM_SHA,evidence)
    producer=c.ident(fixed['sdk_bridge_native_audit_v1/audit_native.py']);quality_producer=c.ident(fixed['qeq_operator_quality_v1/screen.py'])
    oracle_raw=fixed['sdk_bridge_fixture_v1/fixture-v1/oracle-LOCAL-ONLY.npz'];oracle=c.arrays(oracle_raw)
    release=c.doc(c.read(args.sdk_release,args.sdk_release_sha256,evidence));c.validate_release(release,producer)
    pair=c.doc(fixed['prevalidated_executor_v1/native_audit/matched-native-pair-v1.json'])
    c.exact_fields(pair,dict(status='PASS_MATCHED_PREVALIDATED_NATIVE_SIMULATOR_TWO_H_PAIR',native_simulator_execution_proven=True,
        actual_receipts_and_ACKs_joined=True,observations_per_arm=1,publication_claim=False))
    records={};quality={}
    for arm in ('dense','sparse','sdk'):
        sdk=arm=='sdk';root=Path(args.sdk_runtime_root).resolve() if sdk else c.W/'prevalidated_executor_v1'/(arm+'_runtime_v1')
        custody=release['custody'] if sdk else pair['custody'][arm]
        audit=release['local_raw_audit'] if sdk else pair['local_pipeline'][arm]
        records[arm],receipt,capture=c.capture_metrics(root,custody,audit,sdk,oracle,evidence)
        q=c.doc(c.read(args.sdk_quality,args.sdk_quality_sha256,evidence)) if sdk else c.doc(fixed['qeq_operator_quality_v1/'+arm+'-v1.json'])
        passed=validate_quality(q,arm,receipt,capture,quality_producer,c.ident(oracle_raw))
        captured=c.arrays(c.read(root/'retrieval-v1/retrieved/output/capture.npz',capture,evidence))
        output_key='final_output_history_bits' if sdk else 'final_output_bits'
        product=c.original_inputs(captured[output_key],oracle[('seed' if sdk else 'geometric')+'_old_to_new'])
        c.need(c.ident(product.tobytes())['sha256']==q['output_words_original_sha256'],'Quality product words equal exact captured products')
        quality[arm]=dict(cases=q['cases'],all_cases_pass_screen=passed,primary_gate_unchanged=True,native_solver_stopping_proven=False)
    # These metrics depend only on the supplied q checkpoints, not the operator.
    for arm in ('sparse','sdk'):
        for baseline,row in zip(quality['dense']['cases'],quality[arm]['cases']):
            for key in ('true_projected_relative_residual','charge_max_abs_error','scaled_neutrality','charge_sum','normalization_Pchi_norm','endpoint_joint_pass'):
                c.need(row[key]==baseline[key],'Same fixed-checkpoint metric '+key)
    comparable=all(q['all_cases_pass_screen'] for q in quality.values())
    comparisons=descriptive_comparisons(records,quality)
    c.read(__file__,None,evidence)
    result=dict(status='COMPLETE_RELEASED_THREE_IMPLEMENTATION_DESCRIPTIVE_COMPARISON',records=records,comparisons=comparisons,
      quality=quality,quality_comparable_under_secondary_screen=comparable,quality_qualified_comparison=comparable,
      secondary_screen_failure_suppressed=False,native_release_required_and_verified=True,exact_original_inputs_shared=True,
      geometry=[40,25],rows=3000,observations_per_arm=1,numerical_epoch_identity_proven=False,
      causal_partition_advantage_proven=False,arithmetic_equivalence_claimed=False,full_solver_speedup_proven=False,
      accepted_solve_speedup=False,physical_hardware_execution=False,tuned_SDK_superiority_proven=False,publication_claim=False,
      instrumentation_equivalent=False,SDK_first_history_copy_inside_primary=True,
      interpretation='Descriptive fixed two-use whole implementations. A secondary non-pass is retained beside raw ratios and is not a quality-qualified gain.',
      primary_exclusions=['Initial BOOT reduction','Final DONE broadcast delivery tail','Final SDK history copy','Host prevalidation/transfers','Compilation'],
      source_identities=evidence)
    with output.open('x',encoding='utf8') as f:json.dump(result,f,indent=2,allow_nan=False)
    print(json.dumps(dict(status=result['status'],quality_comparable_under_secondary_screen=comparable,records=records,comparisons=comparisons),indent=2))
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for name in ('sdk-release','sdk-release-sha256','sdk-runtime-root','sdk-quality','sdk-quality-sha256','output'):p.add_argument('--'+name,required=True)
    run(p.parse_args())
