"""Compact candidate custody/storage/ordinary audit; no network or execution."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import time

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
sys.path.append(str(BASE))
import runtime_once as transport
import static_init_once as custody
from numerical_oracle import load_oracle
import audit as capture_audit

PROJECT = BASE/'partition_candidate_v1'
INPUT_SHA = '9e4e6fe842575d665a076c1224c48be7384d39d6e978bddf968ad860f76b0da1'
INITIALIZER_SHA = 'fcc696afa724f19dcbfde95ddbb837c80ac807be5b427212f459a016cb632f1d'
PERMUTATION_SHA = capture_audit.PERMUTATION_SHA
INPUT_GATE_SHA = 'cbfd42e20f41087afb4fe5a107e91746df9549dda5f2c5c0fc0a4b628e579725'
INITIALIZER_INSPECTOR_SHA = '6449883002fa1cc65fe4020e84e04b8c7ed9fee22a6371fd48c8ebd72c859dd4'
MEMORY_INSPECTOR_SHA = '49df3b3eaf1e47b7933bd6ad32165ce3614421e932f6b7c0f27b308e6accfa21'
ORACLE_MANIFEST_SHA = '6d00cff4c20eb3e34ec98b2761109c84d32b2d921eb279fcc9c567334fb652f3'
BASELINE_AUDIT_SHA = '9da80782b0e1bb4ce60c50f3d0a6da2c87f3bb6e2832d84285f6e37824271b1a'
PARAMS = dict(nrows=3000,ncols=3000,pcols=40,prows=25,max_local_nnz=1380,
              max_local_nnz_cols=75,max_local_nnz_rows=120,local_vec_sz=3,
              local_out_vec_sz=3,y_pad_start_row_idx=120)


def need(ok, message):
    if not bool(ok): raise ValueError(message)


def ident(path):
    need(path.is_file() and not path.is_symlink(), 'Regular evidence file: '+str(path))
    raw=path.read_bytes()
    return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())


def read(path): return json.loads(path.read_text(encoding='utf8'))


def write(path, value):
    with path.open('x',encoding='utf8') as f: json.dump(value,f,indent=2,allow_nan=False)


def module(name, path, expected_sha):
    need(ident(path)['sha256']==expected_sha,'Pinned inspector: '+name)
    spec=importlib.util.spec_from_file_location(name,path)
    result=importlib.util.module_from_spec(spec);sys.modules[name]=result;spec.loader.exec_module(result)
    return result


def authenticate(attempt, compile_only):
    result=read(attempt/'result.json');intent=read(attempt/'intent.json');root=attempt/'retrieved'
    need(result['status']=='PASS_COMPLETE_RETRIEVAL' and result['returncode']==0
         and result['operation_returncode']==0,'Complete successful retrieval')
    complete=dict(job=result['job'],returncode=0,guard_phase='awaiting_results',shutdown_armed=False)
    verified=(custody if compile_only else transport).verify_return(root,intent['manifest'],result['job'],complete)
    need(verified['receipt_sha256']==result['receipt_sha256'],'Exact returned receipt')
    package=intent['manifest'];op=verified['operation']
    need(package['input_arrays_sha256']==INPUT_SHA and package['matrix_source']=='compiled-initializers',
         'Exact candidate matrix input')
    if compile_only:
        need(attempt.name=='permutation-compile-v1' and package['params']==PARAMS
             and package['runtime_sessions']==0 and package['scientific_entrypoints']==0
             and package['permutation_seed']==0 and package['permutation_archive_sha256']==PERMUTATION_SHA,
             'Exact candidate compile-only operation')
        need(op['status']=='PASS_COMPILED_PERMUTED_OPERATOR' and op['compile_invocations']==1
             and op['runtime_sessions_requested']==0 and op['scientific_entrypoints']==0,
             'Successful compiler-only operation')
        name='compile'
        need(not (root/'logs/runtime.status.json').exists(),'No runtime in compile receipt')
    else:
        need(op['status']=='PASS_PERMUTED_ORDINARY_RUNTIME_PROTOCOL_ONLY' and op['compile_invocations']==0
             and op['runtime_sessions_requested']==1,'Successful single candidate runtime')
        name='runtime'
    process=read(root/f'logs/{name}.status.json')
    need(process['status']=='PASS_COMMAND' and process['known_terminated'] is True and process['returncode']==0
         and process['timeout'] is False and process['monitor_error'] is None and process['termination'] is None,
         'Successful known-terminated process')
    return root,intent,verified


def semantic_source(root):
    need(ident(BASE/'permutation_storage_v1/input_gate.py')['sha256']==INPUT_GATE_SHA
         and ident(BASE/'permutation_storage_v1/elf_initializers.py')['sha256']==INITIALIZER_INSPECTOR_SHA,
         'Pinned independent candidate input/source helpers')
    from permutation_storage_v1.input_gate import qualify_candidate
    proof=qualify_candidate(PROJECT)
    need(proof==read(root/'provenance/candidate-semantic-gate.json'),'Replay independent exact source/input/permutation proof')
    need(ident(root/'initializer-manifest.json')['sha256']==INITIALIZER_SHA
         and ident(root/'permutation.npz')['sha256']==PERMUTATION_SHA,'Exact candidate manifest/permutation')
    manifest=read(root/'initializer-manifest.json')
    need(proof['source_files']==manifest['sources'],'Authoritative candidate source inventory')
    actual={p.relative_to(root/'source').as_posix():ident(p) for p in (root/'source').rglob('*') if p.is_file()}
    need(actual==proof['source_files'],'Complete returned source matches independently regenerated candidate')
    return proof


def replay_build(root):
    memory_module=module('permutation_memory_gate',root/'elf_gate.py',MEMORY_INSPECTOR_SHA)
    init_module=module('permutation_initializer_gate',root/'elf_initializers.py',INITIALIZER_INSPECTOR_SHA)
    memory=memory_module.inspect_build(root/'build',PARAMS,fabric_width=47,offset_x=4,offset_y=1)
    initializers=init_module.inspect_build(root/'build',read(root/'initializer-manifest.json'))
    need(memory==read(root/'memory.json') and memory['stored_compute_images']==1000,'Complete actual linked-memory replay')
    need(initializers==read(root/'initialized-memory.json') and initializers['compute_images']==1000
         and initializers['logical_elements_checked']==3108000 and initializers['matrix_bytes_checked']==8976000
         and initializers['runtime_placement_verified'] is False,'Complete exact initialized-storage replay')
    return memory,initializers


def bind_original_oracle(directory, fixture):
    need(ident(directory/'manifest.json')['sha256']==ORACLE_MANIFEST_SHA,'Unchanged original numerical oracle')
    oracle,meta=load_oracle(directory)
    p=capture_audit.load_permutation()
    capture_audit.verify_vector_binding(fixture,oracle,p)
    need(meta['ordinary_rule']==dict(depth=117,numerator=117,denominator=16777099)
         and meta['minimum_product_quantum_exponent']>=-126
         and meta['strict_enlarged_absolute_sum_below_max_finite'] is True,'Unchanged numerical assumptions')
    return oracle


def prelaunch(attempt,oracle_directory,output):
    root,intent,verified=authenticate(attempt,True)
    source=semantic_source(root)
    memory,initializers=replay_build(root)
    fixture=capture_audit.driver_module.load_fixture(PROJECT/'input-v1')
    bind_original_oracle(oracle_directory,fixture)
    for name,value in (('source-replay.json',source),('memory-replay.json',memory),('initialized-memory-replay.json',initializers)):
        write(output/name,value)
    receipt=read(root/'retrieval-manifest.json')
    return dict(status='PASS_PERMUTED_ORDINARY_PRELAUNCH_AUDIT',compile_receipt_sha256=verified['receipt_sha256'],
        input_arrays_sha256=INPUT_SHA,permutation_sha256=PERMUTATION_SHA,initializer_manifest_sha256=INITIALIZER_SHA,
        initialized_memory_sha256=ident(root/'initialized-memory.json')['sha256'],
        numerical_preflight_sha256=ORACLE_MANIFEST_SHA,source_ancestry_verified=True,
        source_inspector=ident(Path(__file__)),initializer_inspector=ident(root/'elf_initializers.py'),
        driver=ident(HERE/'driver.py'),capture_audit=ident(HERE/'audit.py'),
        protocol_checker=ident(HERE/'protocol_validation.py'),qualification_gate=ident(HERE/'GATE.md'),
        build_files={name:entry for name,entry in receipt['files'].items() if name.startswith('build/')},
        evidence={name:ident(output/name) for name in ('source-replay.json','memory-replay.json','initialized-memory-replay.json')},
        planned_calls=[dict(epoch=1,mode=0,input='chi')],kahan_calls=0,
        compute_images=1000,logical_elements_checked=3108000,matrix_bytes_checked=8976000,
        max_low_memory_end=memory['max_low_memory_end'],numerical_outputs_checked=False,
        ordinary_rule='Original exact gamma117 after old_to_new output gather',runtime_placement_verified=False,
        full_solver_fit_proven=False,full_solver_executed=False)


def final(attempt,compile_attempt,oracle_directory,output):
    need(compile_attempt is not None,'--compile-attempt required')
    compiled,_,compile_verified=authenticate(compile_attempt,True)
    root,intent,verified=authenticate(attempt,False)
    package=intent['manifest'];proof_path=root/'provenance/prelaunch-audit.json';proof=read(proof_path)
    need(proof['status']=='PASS_PERMUTED_ORDINARY_PRELAUNCH_AUDIT'
         and ident(proof_path)['sha256']==package['prelaunch_audit_sha256'],'Frozen prospective gate')
    need(proof['compile_receipt_sha256']==package['compile_receipt_sha256']==compile_verified['receipt_sha256']
         ==ident(root/'provenance/compile-retrieval-manifest.json')['sha256'],'Exact successful candidate compiler receipt')
    need(package['qualification_scope']=='permuted-ordinary-chi-known-answer-v1'
         and proof['planned_calls']==[dict(epoch=1,mode=0,input='chi')] and proof['kahan_calls']==0,
         'Only one matched ordinary chi call')
    need(proof['source_ancestry_verified'] is True and proof['source_inspector']==ident(Path(__file__)),
         'Prospective source auditor unchanged')
    source=semantic_source(compiled)
    need(source['initializer_manifest']['sha256']==proof['initializer_manifest_sha256']==INITIALIZER_SHA,
         'Same independently qualified candidate source')
    write(output/'source-replay.json',source)
    need(proof['input_arrays_sha256']==INPUT_SHA and proof['permutation_sha256']==PERMUTATION_SHA
         ==ident(root/'permutation.npz')['sha256'],'Exact candidate relabeling')
    need(proof['numerical_preflight_sha256']==ORACLE_MANIFEST_SHA==package['local_preflight_sha256']
         ==intent['local_numerical_preflight']['sha256'],'Unchanged prelaunch original oracle')
    receipt=read(compiled/'retrieval-manifest.json')
    expected={name:entry for name,entry in receipt['files'].items() if name.startswith('build/')}
    need(expected==proof['build_files']=={name:entry for name,entry in package['files'].items() if name.startswith('build/')},
         'Complete original candidate build inventory')
    for name,entry in expected.items():need(ident(root/name)==entry,'Unchanged compiled bytes: '+name)
    for name in ('elf_initializers.py','initializer-manifest.json','elf_gate.py','process_support.py','permutation.npz'):
        need(package['files'][name]==receipt['files'][name],'Compile-bound support: '+name)
    for remote,local,key in (('simulator_driver.py',HERE/'driver.py','driver'),
                            ('protocol_validation.py',HERE/'protocol_validation.py','protocol_checker'),
                            ('qualification-gate.md',HERE/'GATE.md','qualification_gate')):
        need(package['files'][remote]==ident(local)==proof[key],'Exact prospective runtime source: '+remote)
    need(ident(HERE/'audit.py')==proof['capture_audit'],'Prospective capture auditor unchanged')
    need(ident(root/'provenance/compile-memory.json')==receipt['files']['memory.json'], 'Original compiled memory evidence')
    need(ident(root/'provenance/initialized-memory.json')['sha256']==proof['initialized_memory_sha256']
         and proof['initializer_inspector']==ident(root/'elf_initializers.py'),'Original compiled initializer evidence')
    memory_inspector=module('candidate_final_memory',root/'elf_gate.py',MEMORY_INSPECTOR_SHA)
    memory=read(root/'provenance/compile-memory.json')
    need(memory==read(root/'prelaunch-memory.json'),'Prelaunch memory replay')
    need(memory_inspector.recheck(root/'build',memory,PARAMS)==read(root/'postruntime-memory.json'),
         'Unchanged images and accounted runtime auxiliaries')
    init_inspector=module('candidate_final_initializers',root/'elf_initializers.py',INITIALIZER_INSPECTOR_SHA)
    initializers=init_inspector.inspect_build(root/'build',read(root/'initializer-manifest.json'))
    need(initializers==read(root/'provenance/initialized-memory.json')==read(root/'prelaunch-initialized-memory.json'),
         'Every stored candidate initializer unchanged')
    fixture=capture_audit.driver_module.load_fixture(root/'fixture')
    oracle=bind_original_oracle(oracle_directory,fixture)
    calls=capture_audit.audit_capture(root/'output',fixture,oracle)
    need(len(calls)==1 and calls[0]['mode']==0 and calls[0]['input']=='chi','One accepted ordinary result')
    baseline_path=BASE/'ordinary_known_answer_v1/final-audit-v1/result.json'
    need(ident(baseline_path)['sha256']==BASELINE_AUDIT_SHA,'Authenticated identity numerical baseline')
    baseline=read(baseline_path)
    need(baseline['status']=='PASS_FULL3000_SINGLE_ORDINARY_CHI_KNOWN_ANSWER'
         and baseline['calls'][0]['numerical']['accepted'] is True
         and baseline['calls'][0]['instrumented_cycles']==276282,'Accepted matched identity baseline')
    cycles=calls[0]['instrumented_cycles']
    return dict(status='PASS_FULL3000_PERMUTED_SINGLE_ORDINARY_CHI_KNOWN_ANSWER',calls=calls,
        compile_receipt_sha256=compile_verified['receipt_sha256'],runtime_receipt_sha256=verified['receipt_sha256'],
        prelaunch_audit_sha256=ident(proof_path)['sha256'],input_arrays_sha256=INPUT_SHA,permutation_sha256=PERMUTATION_SHA,
        original_oracle_manifest_sha256=ORACLE_MANIFEST_SHA,ordinary_rule='Unchanged exact gamma117 after inverse row permutation',
        comparison=dict(identity_cycles=276282,candidate_cycles=cycles,identity_over_candidate=276282/cycles,
                        candidate_minus_identity_cycles=cycles-276282,identity_audit_sha256=BASELINE_AUDIT_SHA,
                        scope='Single matched READY-to-DONE instrumented wrapper observations; variability not measured'),
        matrix_source='compiled-initializers',matrix_h2d_operations=0,kahan_calls=0,
        complete_device_matrix_persistence_verified=False,arbitrary_input_correctness_proven=False,
        repeated_calls_qualified=False,kahan_qualified=False,full_solver_executed=False,physical_hardware_executed=False)


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--mode',choices=('prelaunch','final'),required=True)
    parser.add_argument('--attempt',type=Path,required=True);parser.add_argument('--compile-attempt',type=Path)
    parser.add_argument('--oracle',type=Path,required=True);parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();args.output.mkdir(exist_ok=False);started=time.perf_counter()
    result=dict(status='FAIL_PERMUTED_ORDINARY_'+args.mode.upper()+'_AUDIT')
    try:
        result=prelaunch(args.attempt,args.oracle,args.output) if args.mode=='prelaunch' else final(args.attempt,args.compile_attempt,args.oracle,args.output)
    except BaseException as error:result['error']=repr(error)
    result['audit_wall_seconds']=time.perf_counter()-started;write(args.output/'result.json',result)
    print(json.dumps({key:result.get(key) for key in ('status','error','audit_wall_seconds','max_low_memory_end')},indent=2))
    return 0 if result['status'].startswith('PASS_') else 2


if __name__=='__main__':raise SystemExit(main())
