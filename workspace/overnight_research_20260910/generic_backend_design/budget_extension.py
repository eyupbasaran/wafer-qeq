"""Add explicit bitcut receive/phase state to frozen full-water memory budgets."""
from pathlib import Path
import hashlib
import json

HERE=Path(__file__).resolve().parent
WORKSPACE=HERE.parents[1]
BASE=WORKSPACE/'water3000_memory_feasibility_20260909/v1'
COUNTS=BASE/'counts-v1/counts.json'
MODEL=BASE/'model-v1/memory-model.json'
FROZEN={'counts':'3261b9aafa9ebde226944be935770d947f9e7a12bedf150470b9ee19064760f1',
        'model':'7d934455919c82e045d9c62e82509feeb313ecff6fc042bb127f3c20a8b70517'}


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def a16(n):return 4*((n+1)//2)


def added(incoming,deliveries,phases):
    return {'recv_group_owner_packed':a16(incoming),
        'recv_group_start_packed':a16(incoming+1),
        'recv_group_seen_bitmap':4*((incoming+31)//32),
        'send_phase_ptr':4*(phases+1),
        'recv_phase_batches':4*phases,
        'explicit_new_config_status_32u32':128,
        'four_one_epoch_paired_local_outputs':96,
        'send_entry_repacking_delta':4*deliveries-2*a16(deliveries)}


def main():
    out=HERE/'budget-v1';out.mkdir(exist_ok=False)
    before={'counts':sha(COUNTS),'model':sha(MODEL)}
    if before!=FROZEN:raise ValueError('Frozen baseline changed')
    counts=json.loads(COUNTS.read_bytes());model=json.loads(MODEL.read_bytes())
    byname={r['name']:r for r in model['records']};results=[]
    for record in counts['records']:
        if record['rows_per_owner']!=3:continue
        P=record['owner_count'];F=2*(P-1).bit_length();per=record['per_owner']
        maxima={k:max(p[k] for p in per) for k in ('total_nnz','halo_inputs','source_peers','outbound_peers','outbound_deliveries')}
        for allocation in ('owner_specialized','uniform_global_capacities'):
            for history in (False,True):
                baseline=next(c for c in byname[record['name']]['halo_contract_cases'] if c['communication']=='peer_major' and c['allocation']==allocation and c['history']==history)
                owners=[]
                for p,b in zip(per,baseline['owners']):
                    source=maxima if allocation=='uniform_global_capacities' else p
                    ledger=added(source['source_peers'],source['outbound_deliveries'],F)
                    total=b['data_bytes']+sum(ledger.values())
                    bitmap=4*((source['halo_inputs']+31)//32)
                    owners.append({'owner':p['owner'],'baseline':b['data_bytes'],'added':ledger,'total':total,
                                   'without_redundant_halo_bitmap':total-bitmap})
                peak=max(owners,key=lambda p:p['total']);lean=max(owners,key=lambda p:p['without_redundant_halo_bitmap'])
                results.append({'name':record['name'],'allocation':allocation,'history':history,'phases':F,
                    'global_capacities':maxima,'maximum_enumerated_data_bytes':peak['total'],'peak_owner':peak['owner'],
                    'baseline_at_new_peak':peak['baseline'],'additional_ledger_at_peak':peak['added'],
                    'remaining_for_code_libraries_stack_and_unenumerated_runtime':49152-peak['total'],
                    'maximum_without_redundant_halo_bitmap':lean['without_redundant_halo_bitmap'],
                    'peak_owner_without_halo_bitmap':lean['owner'],
                    'data_alone_excludes':peak['total']>49152,
                    'classification':'UNCOMPILED_BUDGET_ONLY' if peak['total']<=49152 else 'DATA_ALONE_REJECT'})
    after={'counts':sha(COUNTS),'model':sha(MODEL)}
    if before!=after:raise ValueError('Baseline changed during calculation')
    result={'status':'PASS_OFFLINE_BUDGET_EXTENSION','inputs_before':before,'inputs_after':after,
        'script_sha256':sha(Path(__file__)),'cases':results,
        'limitations':['Full-water3000 source counts; not the pending192-row induced diagnostic.',
            'Baseline retains complete proposedPCG/vector/preconditioner state; standaloneSpMV mayallocate less butmustinventoryitsactualarrays.',
            '128Bconfig/statusand96Boneepochdiagnosticoutputs are conservative additions with noaliascredit.',
            'Removinghalo bitmaprequirescompleteinterval/sourcegroupvalidation invariants; retainasoptionaldiagnostic.',
            'No static code/runtime fit, trajectory, convergence, performance or device execution is certified.']}
    with (out/'result.json').open('x',encoding='utf8') as f:json.dump(result,f,indent=2)
    print(json.dumps([{k:c[k] for k in ('name','allocation','history','maximum_enumerated_data_bytes','remaining_for_code_libraries_stack_and_unenumerated_runtime')} for c in results],indent=2))


if __name__=='__main__':main()
