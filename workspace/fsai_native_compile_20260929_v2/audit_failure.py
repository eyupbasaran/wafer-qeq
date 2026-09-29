"""Exact failed-v2 custody and read-only historical ABI30 memory context."""
from datetime import datetime,timezone
import hashlib,importlib.util,json,re,struct,sys,time
from pathlib import Path
from elf_objects import ELF
H=Path(__file__).resolve().parent;R=H.parent;T=H/'compile-v1/retrieval-v1/retrieved'
OLD=R/'fsai_native_compile_20260929_v1';C=OLD/'candidate-v2'
P=R/'continuation_research_20260928/selective_accumulation_v1/candidate-selective-v1'
B=R/'continuation_research_20260928/selective_compile_selective_v1/retrieval-v1/retrieved'
OUT=H/'terminal-audit-v1'
def ident(p):
    b=p.read_bytes();return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def read(p):return json.loads(p.read_bytes())
def save(p,v):
    with p.open('x',encoding='utf8') as f:json.dump(v,f,indent=2);f.write('\n')
def load(name,path,pin):
    assert ident(path)['sha256']==pin
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);sys.modules[name]=m
    spec.loader.exec_module(m);return m
def main():
    start=time.monotonic();OUT.mkdir()
    receipt=read(T/'retrieval-manifest.json')
    digest=ident(T/'retrieval-manifest.json')['sha256']
    assert digest=='3fce860299b600dadab1b18496e41613eef0e7f2e71d7ca2e2ae4f6766be6b0c'
    assert {p.relative_to(T).as_posix() for p in T.rglob('*') if p.is_file()}==set(receipt['files'])|{'retrieval-manifest.json'}
    for name,pin in receipt['files'].items():assert ident(T/name)==pin,name
    assert read(H/'compile-v1/acknowledgement-v1/result.json')['receipt_sha256']==digest
    op=read(T/'operation.json');proc=read(T/'logs/compile.status.json')
    assert op['status']=='FAIL_COMPILE' and op['compile_invocations']==1 and op['runtime_sessions_requested']==0
    assert proc['returncode']==1 and proc['known_terminated'] and not proc['descendants_after_leader_exit']
    assert not proc['timeout'] and proc['termination'] is None and proc['monitor_error'] is None
    assert not list(T.rglob('*.elf')) and not list(T.rglob('*.o')) and not list(T.rglob('*.map'))
    stderr=(T/'logs/compile.stderr').read_text()
    assert 'ran out of PE memory' in stderr and 'message buf is not' not in stderr
    counts={s:stderr.count(s) for s in ('data (section .bss)','task table','data (section .data.hi)')}
    cm=read(C/'manifest.json');assert ident(C/'manifest.json')['sha256']=='97f1dbb049228654399d5101dbadc393f8a1909f076187dfc4185342e4a13dba'
    for name,pin in cm['sources'].items():assert ident(C/'source'/name)==ident(T/'source'/name)==pin
    old=read(OLD/'SHA256_MANIFEST.json');assert ident(OLD/'SHA256_MANIFEST.json')['sha256']=='64f84015f963f33c2bf1a7905eb193fcea57102d451cba4ca110a8ba8cbe7f5e'
    for name,pin in old['files'].items():assert ident(OLD/name)==pin,name
    abi=read(C/'ABI.json');rpc=read(T/'build/bin/out_rpc.json')['rpc_symbols'];by_name={r['name']:r for r in rpc}
    assert len(by_name)==len(rpc)==len({r['id'] for r in rpc})==67
    parent_rpc=read(B/'build/bin/out_rpc.json')['rpc_symbols']
    for row in parent_rpc:
        newer=by_name[row['name']]
        assert {k:v for k,v in row.items() if k!='id'}=={k:v for k,v in newer.items() if k!='id'}
    for name,(kind,extent) in abi['exports'].items():
        row=by_name[name];assert row['kind']=='Var' and row['type']==f'[*]{kind}' and row['sym_name']=='export_'+name
    for name in abi['entries']:assert by_name[name]['kind']=='Func'
    # Recompute all preserved ABI30 ELF static sections. These are NOT v2 ELFs.
    assert ident(B/'memory.json')['sha256']=='e820c420cdbbb60105fd4f65a1fce0ea16c5c71eae4d76e6024d209da69ac74d'
    assert ident(B/'load-headroom.json')['sha256']=='1b104323bb635656e244276d547ef02fac2ff9db39b619bd50f618ecc96dcb76'
    memory=load('e3c_preserved_memory',T/'elf_gate.py','49df3b3eaf1e47b7933bd6ad32165ce3614421e932f6b7c0f27b308e6accfa21')
    pm=read(P/'manifest.json');assert ident(P/'manifest.json')['sha256']=='fbdc3a3cccf67fbbc19196d3992386eb51b8fbad73efb9591d2f80133da93d18'
    replay=memory.inspect_build(B/'build',pm['compiler_params'],fabric_width=12,offset_x=4,offset_y=1)
    assert replay==read(B/'memory.json')
    rows=[]
    for image in replay['images']:
        if not image['file'].startswith('bin/'):continue
        raw=(B/'build'/image['file']).read_bytes();parsed=ELF(raw)
        sections={s['name']:s['bytes'] for s in image['allocated_low_sections']}
        functions=parsed.functions()
        rows.append(dict(file=image['file'],sha256=hashlib.sha256(raw).hexdigest(),
            low_memory_end=image['low_memory_end'],reserve_gate_headroom=48128-image['low_memory_end'],
            sections=sections,functions=functions,largest_functions=sorted(functions,key=lambda x:-x['bytes'])[:8]))
    assert len(rows)==35
    maximum=max(rows,key=lambda x:x['low_memory_end'])
    # Canonical object decoder smoke against actual preserved matrix data, not new factor proof.
    with __import__('numpy').load(P/'matrix-arrays.npz',allow_pickle=False) as z:
        expected={z['mat_vals_buf'][y,x].tobytes() for y in range(7) for x in range(5)}
    object_payloads=[]
    for row in rows:
        elf=ELF((B/'build'/row['file']).read_bytes());payload,obj=elf.object('mat_vals_buf',294*4)
        assert payload in expected;object_payloads.append(payload)
    assert len(set(object_payloads))==35
    try:ELF((B/'build'/rows[0]['file']).read_bytes()).object('mat_vals_buf',294*4+4)
    except ValueError:pass
    else:raise AssertionError('Wrong extent accepted')
    closure=read(H/'closure-v1/summary.json');assert closure['received_jobs']==127 and closure['scientific_processes']==[]
    parent=dict(status='HISTORICAL_ABI30_STATIC_CONTEXT_ONLY',images=rows,all49_memory_replayed=True,
        maximum_image=maximum['file'],max_static_end=maximum['low_memory_end'],
        headroom_below_48128=48128-maximum['low_memory_end'],max_image_sections=maximum['sections'],
        current_factor_declared_array_ceiling=abi['maximum_new_declared_data_bytes'],
        residual_under_conservative_parent_plus_array_sum=48128-maximum['low_memory_end']-abi['maximum_new_declared_data_bytes'],
        residual_scope='Illustrative code/SDK/alignment/stack budget only, NOT new compiled usage, overflow size or a fit bound.',
        new_image_or_owner_overflow_measured=False)
    save(OUT/'historical-memory-context.json',parent)
    save(OUT/'rpc-schema-review.json',dict(status='PASS_COMPILER_GENERATED_RPC_SCHEMA_ONLY',exports=rpc,
        old_exports_retained=len(parent_rpc),new_factor_data_exports=len(abi['exports']),new_factor_functions=len(abi['entries']),
        linked_symbol_or_runtime_placement_proof=False))
    result=dict(status='PASS_CUSTODY_AUDIT_OF_LINK_MEMORY_FAILURE',created_utc=datetime.now(timezone.utc).isoformat(),
        compiler_invocations=1,runtime_sessions=0,compiler_exit_code=1,wall_seconds=proc['wall_seconds'],
        receipt_files=len(receipt['files']),receipt_sha256=digest,retrieved_and_acknowledged=True,
        error_occurrences=counts,error_counts_are_not_distinct_PE_counts=True,
        retained_current_ELF_images=0,retained_current_object_or_map_files=0,
        complete_fit_gate='FAIL_LINK_MEMORY',exact_overflow_bytes=None,failed_owner_attribution=None,
        pointer_type_rejection_absent_and_linker_reached=True,qualified_native_arithmetic=False,
        prior_E3b_frozen_files_verified=len(old['files']),prior_evidence_unchanged=True,
        source_tests_passed=8,new_source_corrections=0,
        final_VM_observation=closure,analysis_wall_seconds=time.monotonic()-start,
        limitations=['Same-author audit, not external independent validation.',
          'No current ELF/map survives: exact overflow and PE attribution are unavailable.',
          'Data/task-table placement errors do not isolate the cause to data; preceding code also consumes SRAM.',
          'Historical ABI30 memory is context only; it cannot substitute for a new linked-image audit.',
          'No automatic simulator or further compiler admission.'])
    save(OUT/'result.json',result)
    print(json.dumps(dict(result=result,historical_context={k:v for k,v in parent.items() if k!='images'}),indent=2))
if __name__=='__main__':main()
