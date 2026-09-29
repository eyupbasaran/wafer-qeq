"""Strict-policy source preview: validate immutable CSR once during timed startup."""
import argparse
import difflib
import hashlib
import json
from pathlib import Path
import sys
sys.dont_write_bytecode=True

HERE=Path(__file__).resolve().parent
PARENT=HERE.parent/'selective_exact_full_source_v1/candidate-v1'
PARENT_SHA='72ead088882f2602e2f4789c180e7e223da579d4639140004ad10a080d616a34'
KERNEL_SHA='110300884b0e1361c1386eff0e32cacf69ee72f9d54f24b94bf743c660adb626'
STARTUP_OLD='    pilot_clock_at(0);\n    pilot_reduce(100, 0.0);'
STARTUP_NEW='    pilot_clock_at(0);\n    validate_csr_once();\n    pilot_reduce(100, 0.0);'
CSR_ANCHOR='    if (csr_rowptr[0] != 0 or csr_rowptr[3] > @as(u32, CAP))'
ROWS=3000
NNZ=1259670


def need(ok,label):
    if not bool(ok):raise ValueError(label)


def identity(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())


def read(path):
    path=Path(path)
    need(path.is_file() and not path.is_symlink() and path.stat().st_size<=4*1024**2,'Bounded regular source')
    return path.read_bytes()


def replace(text,old,new):
    need(text.count(old)==1,'Exact unique source anchor '+old[:80])
    return text.replace(old,new,1)


def function(text,name):
    start=text.index('fn '+name+'(');cursor=text.index('{',start)+1;depth=1
    while depth:
        if text[cursor]=='{':depth+=1
        elif text[cursor]=='}':depth-=1
        cursor+=1
    return text[start:cursor]


def split_validation(text):
    old=function(text,'validate_input_matrix')
    need(old.count(CSR_ANCHOR)==1 and old.endswith('\n}'),'Exact validation split')
    cut=old.index(CSR_ANCHOR)
    dynamic=old[:cut]+'}'
    csr=old[cut:-2]
    need(csr.count('error();')==4 and 'pilot_' not in csr,'Four unchanged CSR failure sites')
    startup='fn validate_csr_once() void {\n'+csr.replace('error();','pilot_error();')+'\n}'
    return old,dynamic,csr,startup


def transform(raw):
    need(identity(raw)['sha256']==KERNEL_SHA,'Exact strict selective/exact parent kernel')
    text=raw.decode();old,dynamic,csr,startup=split_validation(text)
    combined=dynamic+'\n\n'+startup
    changed=replace(replace(text,old,combined),STARTUP_OLD,STARTUP_NEW)
    reversed_text=replace(replace(changed,STARTUP_NEW,STARTUP_OLD),combined,old)
    need(reversed_text.encode()==raw,'Only validator split and one timed startup call changed')
    need(function(changed,'start_operator')==function(text,'start_operator'),'All per-H entry/state checks unchanged')
    need(function(changed,'pilot_barrier_done')==function(text,'pilot_barrier_done'),'Startup census and solver gates unchanged')
    return changed.encode()


def work_counts(h_calls):
    need(type(h_calls) is int and 0<=h_calls<=400,'H-call count within fixed bound')
    return dict(H_calls=h_calls,old_active_entry_iterations=h_calls*NNZ,new_active_entry_iterations=NNZ,
        active_entry_iterations_removed=(h_calls-1)*NNZ,old_row_boundary_iterations=h_calls*ROWS,
        new_row_boundary_iterations=ROWS,row_boundary_iterations_removed=(h_calls-1)*ROWS,
        caveat='Source-loop counts for a valid completed startup; no instruction, cycle or completion prediction. An early exit with zero H now pays the startup check.')


def derive():
    parent_raw=read(PARENT/'manifest.json');need(identity(parent_raw)['sha256']==PARENT_SHA,'Frozen strict candidate manifest')
    parent=json.loads(parent_raw)
    need(parent['schema']=='row-owned1d-resident-P2-selective-exact-full-source-v1'
         and parent['online_relative_residual']==5e-7 and parent['offline_relative_residual']==1e-6
         and parent['offline_charge_max']==1e-6 and parent['neutrality']==2**-24
         and parent['matrix_h2d_operations']==0 and parent['external_starts_max']==1,'Unchanged strict policy and immutable cold-solve contract')
    need(len(parent['sources'])==1004,'Complete parent source inventory')
    for name,pin in parent['sources'].items():need(identity(read(PARENT/'source'/name))==pin,'Frozen parent source '+name)
    raw=read(PARENT/'source/kernel.csl');layout=read(PARENT/'source/layout.csl');kernel=transform(raw)
    diff=''.join(difflib.unified_diff(raw.decode().splitlines(True),kernel.decode().splitlines(True),
        fromfile='strict72ead/kernel.csl',tofile='CSR-startup-only/kernel.csl')).encode()
    return parent,raw,kernel,layout,diff


def preview(output):
    output=Path(output).resolve()
    need(output.parent==HERE and output.name=='review-v1' and not output.exists(),'Exclusive source preview only')
    parent,old,kernel,layout,diff=derive()
    test_raw=read(HERE/'tests-v1/result.json');test=json.loads(test_raw)
    need(test['passed'] is True and test['known_terminated'] is True and test['returncode']==0
         and test['failure'] is None,'Bounded source tests passed')
    files={'kernel.csl':kernel,'layout.csl':layout,'changes.diff':diff}
    record=dict(schema='row-owned1d-strict-selective-exact-CSR-startup-source-preview-v1',
        status='PASS_LOCAL_CSR_STARTUP_VALIDATION_SOURCE_PREVIEW_ONLY',parent_candidate_manifest_sha256=PARENT_SHA,
        parent_kernel=identity(old),files={n:identity(v) for n,v in files.items()},changed_source_files=['kernel.csl'],
        unchanged_source_inventory={n:p for n,p in parent['sources'].items() if n!='kernel.csl'},
        source_reversal_proves_only_two_transformations=True,layout_byte_identical=True,
        validation_policy='Immutable CSR structure/coefficient checks once per timed cold startup; no repeat CSR corruption scan per H',
        dynamic_per_H_checks_byte_identical=True,replicated_vector_scan_byte_identical=True,
        row_arithmetic_and_gather_byte_identical=True,solver_recurrence_and_success_counters_byte_identical=True,
        startup_errors_enter_existing_phase100_census=True,startup_validation_in_fullsolver_timestamp_interval=True,
        matrix_h2d_operations=0,matrix_alias_writes_permitted=False,external_starts_max=1,
        online_relative_residual=5e-7,offline_relative_residual=1e-6,offline_charge_max=1e-6,neutrality=2**-24,
        initial_search_residual_checkpoint_projection_passes=2,period=16,maximum_completed_updates=200,maximum_H_calls=400,
        declared_new_arrays=0,declared_new_flags=0,declared_payload_increment_bytes=0,
        work_formula=dict(active_entry_iterations_removed='(H-1)*1259670',row_boundary_iterations_removed='(H-1)*3000',
            domain='Valid completed startup, H in0..400; negative at H0 means added startup work'),
        timing='CSR validation remains outside READY-to-DONE; one startup check is inside root solver start-to-terminal interval',
        generator=identity(read(Path(__file__))),test_source=identity(read(HERE/'test_source.py')),source_tests=identity(test_raw),
        complete_candidate_frozen=False,controls_generated=False,compiler_invocations=0,runtime_sessions=0,
        numerical_runs=0,network_connections=0,compiled_fit_proven=False,native_execution=False,
        full_solver_qualified=False,performance_claimed=False,novelty_claimed=False)
    output.mkdir()
    for name,value in files.items():
        with (output/name).open('xb') as stream:stream.write(value)
    with (output/'manifest.json').open('x',encoding='utf8') as stream:json.dump(record,stream,indent=2)
    need(read(PARENT/'source/kernel.csl')==old,'Frozen parent preserved')
    print(json.dumps(dict(status=record['status'],manifest=identity(read(output/'manifest.json')),kernel=identity(kernel),
        compiler_invocations=0,runtime_sessions=0),indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',required=True,type=Path)
    preview(parser.parse_args().output)
