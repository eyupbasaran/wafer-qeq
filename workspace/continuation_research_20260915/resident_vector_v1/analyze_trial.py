"""Local receipt verification and original/inspect/new object accounting."""
import argparse
import importlib.util
import json
from pathlib import Path
import sys
sys.dont_write_bytecode=True
import generation as g

MEMORY=g.RESIDENT/'memory_probe_v1/object_memory.py'
MEMORY_SHA='ca97bc101df4b9c7626c23bacc2258d0fc21eb94741b17b53e9183ffcbdcbfb9'
ORIGINAL=g.RESIDENT/'memory_probe_v1/paired-v1/retrieved/objects/pilot'
INSPECT=g.RESIDENT/'outline_inspect_v1/compile-v1/retrieved/objects/pilot'
SCALAR=g.HERE.parent/'resident_memory_v1/compile-v1/retrieved/objects/pilot'

def load_memory():
    g.need(g.identity(MEMORY.read_bytes())['sha256']==MEMORY_SHA,'Unchanged object accounting helper')
    spec=importlib.util.spec_from_file_location('unchanged_object_memory',MEMORY)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module

def static_objects(row):
    # Deduplicate only exact aliases of the same storage range. Preserve
    # multiplicity when two distinct ranges share a canonical name/size.
    ranges=set((s['canonical_name'],s['section'],s['section_index'],s['section_offset'],
                s['bytes'],s['section_type'],s['section_flags']) for s in row['object_symbols'])
    return sorted((name,section,size,kind,flags) for name,section,index,offset,size,kind,flags in ranges)

def analyze(attempt, output):
    import launch_once as launch
    g.need(not output.exists() and not output.is_symlink(),'Fresh local analysis output')
    result=json.loads((attempt/'result.json').read_text())
    manifest=json.loads((attempt/'intent.json').read_text())['manifest']
    g.need(result['status']=='PASS_COMPLETE_RETRIEVAL','Complete retrieval required')
    complete=dict(job=result['job'],returncode=result['operation_returncode'],guard_phase='awaiting_results',shutdown_armed=False)
    proof=launch.verify_return(attempt/'retrieved',manifest,result['job'],complete)
    g.need(proof['receipt_sha256']==result['receipt_sha256'],'Reverified current receipt')
    # Original paired and inspect-only receipts are reverified by the launcher.
    launch.source_parent();launch.prior()
    # The current predecessor is the scalar trial. Also reverify the earlier
    # inspect receipt through the unchanged scalar launcher's prior verifier.
    prior_path=g.HERE.parent/'resident_memory_v1/launch_once.py'
    g.need(g.identity(prior_path.read_bytes())['sha256']=='ddad1eb44ece651d85771fb7e899c573e99bff8805b14a4852b95a73992dda9f','Pinned scalar verifier')
    prior_spec=importlib.util.spec_from_file_location('scalar_analysis_lineage',prior_path)
    prior_module=importlib.util.module_from_spec(prior_spec);prior_spec.loader.exec_module(prior_module)
    prior_module.prior()
    mem=load_memory(); index=mem.manifest_index(mem.read_regular(mem.MANIFEST))
    original=mem.inspect_set(sorted(ORIGINAL.glob('*.o')),index)
    inspected=mem.inspect_set(sorted(INSPECT.glob('*.o')),index)
    scalar=mem.inspect_set(sorted(SCALAR.glob('*.o')),index)
    current=mem.inspect_set(sorted((attempt/'retrieved/objects/pilot').glob('*.o')),index)
    against_original=mem.compare(original,current);against_inspect=mem.compare(inspected,current)
    against_scalar=mem.compare(scalar,current)
    rows=[]
    for old,before,now,a,b in zip(original,inspected,current,against_original,against_inspect):
        g.need(old['owner']==before['owner']==now['owner']==a['owner']==b['owner'],'Owner order')
        unchanged=static_objects(old)==static_objects(before)==static_objects(now)
        unchanged=unchanged and old['common_symbols']==before['common_symbols']==now['common_symbols']
        unchanged=unchanged and all(old['category_bytes'][k]==before['category_bytes'][k]==now['category_bytes'][k]
                                   for k in ('initialized_data','bss'))
        rows.append(dict(owner=now['owner'],original_raw_bytes=old['raw_allocated_section_bytes'],
            inspect_only_raw_bytes=before['raw_allocated_section_bytes'],current_raw_bytes=now['raw_allocated_section_bytes'],
            saving_vs_original=-a['raw_allocated_bytes_delta'],saving_vs_inspect=-b['raw_allocated_bytes_delta'],
            static_allocation_shape_and_data_bss_totals_unchanged=unchanged,
            categories=now['category_bytes'],text_bytes=sum(s['bytes'] for s in now['allocated_sections'] if s['name']=='.text')))
    report=dict(status='PASS_VERIFIED_RAW_OBJECT_COMPARISON_ONLY',receipt_sha256=proof['receipt_sha256'],
        verified_return_files=proof['files'],operation=proof['operation'],rows=rows,
        original=original,inspect_only=inspected,current=current,
        pairs_against_original=against_original,pairs_against_inspect=against_inspect,
        additional_2048_byte_threshold_all_owners=all(r['saving_vs_inspect']>=2048 for r in rows),
        static_allocation_shape_unchanged_all_owners=all(r['static_allocation_shape_and_data_bss_totals_unchanged'] for r in rows),
        linked_fit_proven=False,full_grid_fit_proven=False,dynamic_stack_proven=False,
        numerical_correctness_proven=False,performance_gain_proven=False,
        limitation='Raw sums are not linked endpoints or exact overflow counts. Static allocation shape is not a check of every initialized byte or runtime state; exact matrix payload and source identity are verified separately.')
    report['scalar_trial']=scalar
    report['pairs_against_scalar']=against_scalar
    for row,previous,pair in zip(rows,scalar,against_scalar):
        g.need(row['owner']==previous['owner']==pair['owner'],'Exact scalar comparison owner')
        row['scalar_trial_raw_bytes']=previous['raw_allocated_section_bytes']
        row['saving_vs_scalar']=-pair['raw_allocated_bytes_delta']
    output.mkdir(exist_ok=False)
    with (output/'result.json').open('x') as f:json.dump(report,f,indent=2)
    print(json.dumps({k:report[k] for k in ('status','receipt_sha256','verified_return_files','rows','additional_2048_byte_threshold_all_owners','static_allocation_shape_unchanged_all_owners')},indent=2))
    return report

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--attempt',type=Path,default=g.HERE/'compile-v1')
    p.add_argument('--output',type=Path,default=g.HERE/'analysis-v1')
    a=p.parse_args();analyze(a.attempt,a.output)
