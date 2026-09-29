"""Inspect preserved partial ELF images without relaxing any qualification gate."""
import json,re
import launch_once as launch
import linked_audit as audit
HERE=launch.HERE
RECEIPT='420caed81969a2219c2edf9579257907bf6d4c04ebc5a280a3caca0f48404833'
def main():
    out=HERE/'partial-linked-v2';launch.t.need(not out.exists(),'Fresh local diagnostic')
    attempt=HERE/'compile-v1';root=attempt/'retrieved'
    r=json.loads((attempt/'result.json').read_text());m=json.loads((attempt/'intent.json').read_text())['manifest']
    proof=launch.verify_return(root,m,r['job'],dict(job=r['job'],returncode=r['operation_returncode'],guard_phase='awaiting_results',shutdown_armed=False))
    launch.t.need(proof['receipt_sha256']==RECEIPT and proof['operation']['compile_passed'] is False,'Exact failed compiler capture')
    audit.source_proof(root,m)
    selected=audit.module(launch.RESIDENT/'outline_reduce_v1/linked_diagnostic.py','4bb373b264cf8a674712c4f4b82d56096f375b2fb8dc51f09dc0de113181f013','partial_selected')
    legacy=selected.legacy_module();init,scanner,gate=legacy.helpers()
    scanner.MATRIX=dict(scanner.MATRIX,mat_vals_buf=5520,mat_rows_buf=2760)
    iraw=selected.read(legacy.BASE/'partition_candidate_v1/initializer-manifest.json')
    selected.need(selected.identity(iraw)['sha256']==legacy.MANIFEST_SHA,'Exact initializer manifest')
    owners=init.verify_manifest(json.loads(iraw));receipt=json.loads((root/'retrieval-manifest.json').read_text())
    paths=sorted((root/'pilot/build/bin').glob('*.elf'))
    selected.need({p.relative_to(root).as_posix() for p in paths}=={n for n in receipt['files'] if n.startswith('pilot/build/') and n.endswith('.elf')},'Every partial ELF accounted')
    rows=[];stubs=[]
    for path in paths:
        name=path.relative_to(root).as_posix();data=selected.read(path)
        selected.need(selected.identity(data)==receipt['files'][name],'Exact partial ELF bytes')
        sections,symbols=scanner.parse_symbols(data)
        matrix=[s for s in symbols if init.canonical_matrix_symbol(s['name']) is not None]
        full={init.canonical_matrix_symbol(s['name']) for s in matrix if s['bytes']==init.MATRIX[init.canonical_matrix_symbol(s['name'])][0]*(4 if init.MATRIX[init.canonical_matrix_symbol(s['name'])][1]=='f4' else 2)}
        if full==set(init.MATRIX):
            tile=selected.bind_owner(init.initialized_objects(data),owners)
            memory=gate.inspect_elf(data,name,True)
            loads=[p for p in legacy.loads(data) if p[0]==1 and p[3]<49152]
            selected.need(bool(loads),'Low memory loads')
            endpoint=max(memory['low_memory_end'],max(p[3]+p[6] for p in loads))
            try:selected.named_for_owner(legacy,sections,symbols,tile['owner']);abi_error=None
            except ValueError as exc:abi_error=str(exc)
            rows.append(dict(owner=tile['owner'],file=name,static_end=endpoint,headroom=49152-endpoint,
                named_abi_error=abi_error,qualification_pass=False))
        else:
            stub_symbols=[s for s in symbols if re.fullmatch(r'stub_value_[0-9]+',legacy.canonical(s['name']))]
            selected.need(stub_symbols and all(s['type']==1 and s['bytes'] in (2,4) for s in stub_symbols),'Existing explicit one-word stub backing rule')
            selected.need(all(s['bytes']==(4 if init.MATRIX[init.canonical_matrix_symbol(s['name'])][1]=='f4' else 2) for s in matrix),'No partial large matrix payload in a stub')
            stubs.append(name)
    result=dict(status='PARTIAL_LINKED_IMAGES_DIAGNOSTIC_ONLY',receipt_sha256=RECEIPT,
        stored_images=len(paths),full_images=rows,stub_images=len(stubs),
        compiler_succeeded=False,selected_grid_qualified=False,full_grid_fit_proven=False,
        runtime_executed=False,numerical_correctness_proven=False,
        limitation='Existing qualification gates remain unchanged. Partial ELF endpoints are observations from a failed compile; they do not qualify the selected grid.')
    out.mkdir(exist_ok=False)
    with (out/'result.json').open('x') as f:json.dump(result,f,indent=2,allow_nan=False)
    print(json.dumps(result,indent=2));return result
if __name__=='__main__':main()
