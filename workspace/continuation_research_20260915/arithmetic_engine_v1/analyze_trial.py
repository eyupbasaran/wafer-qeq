"""Receipt-bound raw-object comparisons; no linked-fit or performance claim."""
import argparse, json
from pathlib import Path
import importlib.util

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('trace_accounting_parent', HERE.parent/'ordinary_specialization_v1/analyze_trial.py')
import hashlib
if hashlib.sha256(Path(spec.origin).read_bytes()).hexdigest() != '00d73a1164dd27ca82f761686c8a9d010d900c445570c1fc870c6b60b85cab9c':
    raise ValueError('Pinned raw-accounting parent')
a = importlib.util.module_from_spec(spec); spec.loader.exec_module(a)

def compare_sets(sets, mem):
    a.need(set(sets) == {'original','inspect','ordinary','current'}, 'Four explicit variants')
    comparisons = {name: mem.compare(sets[name], sets['current']) for name in ('original','inspect','ordinary')}
    indexed = {name: {r['owner']:r for r in rows} for name,rows in sets.items()}
    for name, rows in indexed.items():
        a.need(set(rows) == {0,41,519,999} and len(sets[name]) == 4, 'Exact four-owner coverage '+name)
    rows = []
    for owner in (0,41,519,999):
        before, now = indexed['ordinary'][owner], indexed['current'][owner]
        removed = a.allocations(before) - a.allocations(now)
        added = a.allocations(now) - a.allocations(before)
        changes = a.counter_rows(removed) + a.counter_rows(added)
        rows.append(dict(owner=owner,
            raw_bytes={name:indexed[name][owner]['raw_allocated_section_bytes'] for name in indexed},
            savings={name:indexed[name][owner]['raw_allocated_section_bytes']-now['raw_allocated_section_bytes'] for name in comparisons},
            categories_before=before['category_bytes'], categories_after=now['category_bytes'],
            removed_or_resized_allocations=a.counter_rows(removed),
            added_or_resized_allocations=a.counter_rows(added),
            protected_allocation_changes=[r for r in changes if a.protected(r['name'])]))
    return rows, comparisons

def analyze(attempt, output):
    a.need(not output.exists() and not output.is_symlink(), 'Exclusive new output')
    launch = a.load(HERE/'launch_once.py','trace_accounting_launch',
        'cd1263d781a42b346909d96996ac3ee3bad23d7536796b9820d69ad013e9c3d1')
    r = json.loads((attempt/'result.json').read_text())
    intended = json.loads((attempt/'intent.json').read_text())['manifest']
    a.need(r['status']=='PASS_COMPLETE_RETRIEVAL','Complete retrieved capture')
    proof = launch.verify_return(attempt/'retrieved',intended,r['job'],dict(job=r['job'],
        returncode=r['operation_returncode'],guard_phase='awaiting_results',shutdown_armed=False))
    a.need(proof['receipt_sha256']==r['receipt_sha256'],'Current receipt reverified')
    launch.source_parent(); launch.prior()
    source_proof = launch.remote.validate_source(intended,attempt/'retrieved')
    scalar = a.load(HERE.parent/'resident_memory_v1/launch_once.py','trace_original_inspect_custody',
        'ddad1eb44ece651d85771fb7e899c573e99bff8805b14a4852b95a73992dda9f')
    scalar.source_parent(); scalar.prior()
    mem = a.load(a.RESIDENT/'memory_probe_v1/object_memory.py','trace_raw_memory',
        'ca97bc101df4b9c7626c23bacc2258d0fc21eb94741b17b53e9183ffcbdcbfb9')
    index = mem.manifest_index(mem.read_regular(mem.MANIFEST))
    roots = dict(original=a.RESIDENT/'memory_probe_v1/paired-v1/retrieved/objects/pilot',
        inspect=a.RESIDENT/'outline_inspect_v1/compile-v1/retrieved/objects/pilot',
        ordinary=HERE.parent/'ordinary_specialization_v1/compile-v2/retrieved/objects/pilot',
        current=attempt/'retrieved/objects/pilot')
    sets = {name:mem.inspect_set(sorted(root.glob('*.o')),index) for name,root in roots.items()}
    rows, comparisons = compare_sets(sets,mem)
    report = dict(status='PASS_RECEIPT_AND_RAW_OBJECT_ACCOUNTING_ONLY',receipt_sha256=proof['receipt_sha256'],
        verified_return_files=proof['files'],operation=proof['operation'],rows=rows,
        object_sets=sets,comparisons=comparisons,source_kernel=source_proof['output_kernel'],
        protected_allocation_shapes_unchanged=all(not r['protected_allocation_changes'] for r in rows),
        passes_raw_continuation_threshold=all(r['savings']['ordinary']>=2048 for r in rows),
        linked_fit_proven=False,full_grid_fit_proven=False,numerical_correctness_proven=False,
        dynamic_stack_proven=False,performance_gain_proven=False,
        limitation='Raw allocated sums are not linked endpoints. Shape equality is not runtime-content verification. Compiler wall time is not device performance.')
    output.mkdir(exist_ok=False)
    with (output/'result.json').open('x') as f: json.dump(report,f,indent=2,allow_nan=False)
    print(json.dumps({k:report[k] for k in ('status','receipt_sha256','rows','protected_allocation_shapes_unchanged','passes_raw_continuation_threshold')},indent=2))
    return report

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--attempt',type=Path,default=HERE/'compile-v1')
    p.add_argument('--output',type=Path,default=HERE/'analysis-v1')
    args=p.parse_args(); analyze(args.attempt,args.output)
