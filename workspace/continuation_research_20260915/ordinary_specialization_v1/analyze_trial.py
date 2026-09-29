"""Reverify custody and account for the ordinary-only object's actual changes.

This is raw ET_REL accounting, never a linked-fit or numerical acceptance gate.
The distinct linked audit must pass before full-grid promotion.
"""
import argparse
from collections import Counter
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
WORKSPACE = HERE.parents[1]
RESIDENT = WORKSPACE/'continuation_research_20260914/resident_pcg_v1'

def need(ok, message):
    if not ok: raise ValueError(message)

def load(path, name, digest=None):
    need(not path.is_symlink(), 'Regular helper')
    if digest: need(hashlib.sha256(path.read_bytes()).hexdigest()==digest, 'Pinned helper '+name)
    spec=importlib.util.spec_from_file_location(name,path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module

def allocations(row):
    ranges={(s['canonical_name'],s['section'],s['section_index'],s['section_offset'],
             s['bytes'],s['section_type'],s['section_flags']) for s in row['object_symbols']}
    return Counter((name,section,size,kind,flags) for name,section,index,offset,size,kind,flags in ranges)

def counter_rows(items):
    return [dict(name=k[0],section=k[1],bytes=k[2],section_type=k[3],flags=k[4],count=v)
            for k,v in sorted(items.items())]

def protected(name):
    # Preserve resident diagnostics/state, public wrapper records, ordinary
    # native buffers and collective storage. Other changes are enumerated,
    # not silently deemed acceptable by this raw comparison.
    return (name.startswith('pilot_') or name.startswith('reduce_mod.') or
            name.startswith(('spmv_mod.y_vals_','spmv_mod.y_rows_','spmv_mod.x_north_',
                             'spmv_mod.x_south_')) or name in {
                'native_status','q_column_bits','output_bits','wrapper_status','body_status',
                'q_ready_result','q_ready_time_words','q_ready_clock_status','time_words',
                'transpose_status','transpose_phase_results','transpose_received',
                'row_input_bits','x_tx_buf','y_local_buf','run_config','collective',
                'precheck_result','ready_result','done_result','cumulative_errors'})

def analyze(attempt, output):
    need(not output.exists() and not output.is_symlink(),'Exclusive output')
    launch=load(HERE/'launch_once.py','ordinary_analysis_launch')
    result=json.loads((attempt/'result.json').read_text())
    intended=json.loads((attempt/'intent.json').read_text())['manifest']
    need(result['status']=='PASS_COMPLETE_RETRIEVAL','Complete retrieval')
    proof=launch.verify_return(attempt/'retrieved',intended,result['job'],dict(
        job=result['job'],returncode=result['operation_returncode'],guard_phase='awaiting_results',shutdown_armed=False))
    need(proof['receipt_sha256']==result['receipt_sha256'],'Current receipt reverified')
    launch.source_parent();launch.prior()
    # Bind the measured inspect-only predecessor through the preserved
    # scalar launcher (its prior verifies the exact inspect capture).
    scalar=load(HERE.parent/'resident_memory_v1/launch_once.py','ordinary_inspect_custody',
                'ddad1eb44ece651d85771fb7e899c573e99bff8805b14a4852b95a73992dda9f')
    scalar.source_parent();scalar.prior()
    mem=load(RESIDENT/'memory_probe_v1/object_memory.py','ordinary_raw_memory',
             'ca97bc101df4b9c7626c23bacc2258d0fc21eb94741b17b53e9183ffcbdcbfb9')
    index=mem.manifest_index(mem.read_regular(mem.MANIFEST))
    roots={'original':RESIDENT/'memory_probe_v1/paired-v1/retrieved/objects/pilot',
           'inspect':RESIDENT/'outline_inspect_v1/compile-v1/retrieved/objects/pilot',
           'current':attempt/'retrieved/objects/pilot'}
    sets={k:mem.inspect_set(sorted(v.glob('*.o')),index) for k,v in roots.items()}
    original_pairs=mem.compare(sets['original'],sets['current'])
    pairs=mem.compare(sets['inspect'],sets['current'])
    rows=[]
    for before,now,orig,pair in zip(sets['inspect'],sets['current'],original_pairs,pairs):
        need(before['owner']==now['owner']==orig['owner']==pair['owner'],'Owner order')
        old_alloc,new_alloc=allocations(before),allocations(now)
        removed,added=old_alloc-new_alloc,new_alloc-old_alloc
        changed_protected=[v for v in counter_rows(removed)+counter_rows(added) if protected(v['name'])]
        old_functions={s['canonical_name']:s['bytes'] for s in before['function_symbols']}
        new_functions={s['canonical_name']:s['bytes'] for s in now['function_symbols']}
        rows.append(dict(owner=now['owner'],inspect_raw_bytes=before['raw_allocated_section_bytes'],
            current_raw_bytes=now['raw_allocated_section_bytes'],saving_vs_inspect=-pair['raw_allocated_bytes_delta'],
            saving_vs_original=-orig['raw_allocated_bytes_delta'],categories_before=before['category_bytes'],
            categories_after=now['category_bytes'],removed_or_resized_allocations=counter_rows(removed),
            added_or_resized_allocations=counter_rows(added),protected_allocation_changes=changed_protected,
            missing_function_symbols=sorted(set(old_functions)-set(new_functions)),
            new_function_symbols=sorted(set(new_functions)-set(old_functions)),
            function_symbol_sizes={n:dict(before=old_functions.get(n),after=new_functions.get(n))
                for n in sorted(set(old_functions)|set(new_functions)) if any(
                    word in n for word in ('barrier_done','compute_block','gather_chunk','commit_and_return','begin_carry'))}))
    report=dict(status='PASS_RECEIPT_AND_RAW_OBJECT_ACCOUNTING_ONLY',receipt_sha256=proof['receipt_sha256'],
        verified_return_files=proof['files'],operation=proof['operation'],rows=rows,
        object_sets=sets,pairs_against_inspect=pairs,pairs_against_original=original_pairs,
        protected_allocation_shapes_unchanged=all(not r['protected_allocation_changes'] for r in rows),
        linked_fit_proven=False,full_grid_fit_proven=False,numerical_correctness_proven=False,
        dynamic_stack_proven=False,performance_gain_proven=False,
        limitation='Raw sums are not linked endpoints. Missing function symbols can reflect inlining or elimination; changed allocation lists require source interpretation. Static shape is not a check of runtime contents.')
    output.mkdir(exist_ok=False)
    with (output/'result.json').open('x') as f:json.dump(report,f,indent=2)
    print(json.dumps({k:report[k] for k in ('status','receipt_sha256','verified_return_files','rows','protected_allocation_shapes_unchanged')},indent=2))
    return report

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--attempt',type=Path,default=HERE/'compile-v1')
    parser.add_argument('--output',type=Path,default=HERE/'analysis-v1')
    args=parser.parse_args();analyze(args.attempt,args.output)
