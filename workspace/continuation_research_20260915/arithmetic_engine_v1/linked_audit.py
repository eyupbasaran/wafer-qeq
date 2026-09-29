"""Exact trace-source lineage plus the unchanged selected linked-image gate."""
import argparse, hashlib, importlib.util, json
from pathlib import Path
HERE=Path(__file__).resolve().parent

def module(path,sha,name):
    if path.is_symlink() or hashlib.sha256(path.read_bytes()).hexdigest()!=sha:
        raise ValueError('Pinned helper '+name)
    spec=importlib.util.spec_from_file_location(name,path)
    value=importlib.util.module_from_spec(spec); spec.loader.exec_module(value); return value

def source_proof(root,package):
    r=module(HERE/'remote_once.py','20512eebb616d8a650b2130b2ddf651e070168b883bf05c27689ec199735156f','engine_reviewed_source')
    o=module(HERE.parent/'ordinary_specialization_v1/linked_audit.py','bc5cb6ef209067f485dbc76fdaab1d21aa6c2441b8cf9be2a377def7b86f3c06','engine_parent_lineage')
    generation=r.validate_source(package,root)
    source=root/'pilot/source'; records=o.read_tree(source)
    o.need(records==generation['source_files'],'Actual closed trace source tree')
    kernel=o.read(source/'kernel.csl')
    restored=kernel.replace(r.AFTER,r.BEFORE,1)
    parent=generation['parent_source_files']
    # This is an explicitly reconstructed parent view, not a claimed inventory
    # of the new source tree. The independent parent contract checks its lineage.
    lineage=o.source_contract(parent,lambda name:restored if name=='kernel.csl' else o.read(source/name),'selected')
    abi=o.module(o.ABI_PATH,o.ABI_SHA,'engine_actual_abi').audit_source_abi(
        kernel.decode(),o.read(source/o.NATIVE).decode())
    return dict(kernel=generation['output_kernel'],exact_shared_engine_reverse=True,
        reconstructed_parent_lineage=lineage,actual_engine_source_abi=abi,
        selected_owners=[0,41,519,999],stub_grid_must_never_run=True,
        compiled_numerical_equivalence_proven=False)

def inspect(retrieved,receipt):
    root=Path(retrieved)
    package=json.loads((root/'package-manifest.json').read_text())
    proof=source_proof(root,package)
    selected=module(HERE.parents[1]/'continuation_research_20260914/resident_pcg_v1/outline_reduce_v1/linked_diagnostic.py',
        '4bb373b264cf8a674712c4f4b82d56096f375b2fb8dc51f09dc0de113181f013','engine_selected_static')
    result=selected.inspect_retrieval(root,receipt)
    result.update(engine_source_lineage=proof,engine_adapter_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--retrieved',type=Path,required=True)
    p.add_argument('--receipt-sha256',required=True)
    p.add_argument('--output',type=Path,required=True)
    args=p.parse_args()
    if args.output.exists() or args.output.resolve().parent!=HERE:raise ValueError('Exclusive local output')
    args.output.mkdir(exist_ok=False)
    try: result=inspect(args.retrieved,args.receipt_sha256)
    except Exception as exc:result=dict(status='FAIL_ENGINE_SELECTED_LINKED_AUDIT',error=repr(exc),
        full_grid_fit_proven=False,numerical_correctness_proven=False,runtime_executed=False)
    with (args.output/'result.json').open('x') as f:json.dump(result,f,indent=2,allow_nan=False)
    print(json.dumps({k:v for k,v in result.items() if k in ('status','error','representative_max_static_end')}))
    raise SystemExit(0 if result['status'].startswith('PASS_') else 2)
