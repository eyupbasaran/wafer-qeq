"""Preserve pre-ABI budgetv1 and add subsequently agreed compact diagnostics."""
from pathlib import Path
import hashlib
import json

HERE=Path(__file__).resolve().parent
source=HERE/'budget-v1/result.json'
wire=source.read_bytes();before=hashlib.sha256(wire).hexdigest()
result=json.loads(wire)
for case in result['cases']:
    F=case['phases']
    additions={'compact_phase_counters_4u32_per_phase':16*F,
               'config_result_and_final_collective':24,
               'spmv_entry_counts':12,
               'separate_one_epoch_owned_input_pair':24}
    delta=sum(additions.values())
    case['additional_ledger_at_peak'].update(additions)
    case['maximum_enumerated_data_bytes']+=delta
    case['remaining_for_code_libraries_stack_and_unenumerated_runtime']-=delta
    case['maximum_without_redundant_halo_bitmap']+=delta
    case['data_alone_excludes']=case['maximum_enumerated_data_bytes']>49152
    case['classification']='DATA_ALONE_REJECT' if case['data_alone_excludes'] else 'UNCOMPILED_BUDGET_ONLY'
    assert case['maximum_enumerated_data_bytes']==case['baseline_at_new_peak']+sum(case['additional_ledger_at_peak'].values())
result['status']='PASS_OFFLINE_FINAL_ABI_BUDGET_EXTENSION'
result['parent_budget_sha256']=before
result['extension_script_sha256']=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
result['limitations'].append('Thisv2addsthefinalagreedphasecounters/collectiveresults/counts/separateownedinputoverv1; genericcompiledscratchandhiddenruntime stillrequireELF/sourceinventory.')
assert hashlib.sha256(source.read_bytes()).hexdigest()==before
out=HERE/'budget-v2';out.mkdir(exist_ok=False)
with (out/'result.json').open('x',encoding='utf8') as f:json.dump(result,f,indent=2)
print(json.dumps({'status':result['status'],'cases':len(result['cases']),
    'uniform_cold_data_bytes':{c['name']:c['maximum_enumerated_data_bytes'] for c in result['cases'] if c['allocation']=='uniform_global_capacities' and not c['history']}},indent=2))
