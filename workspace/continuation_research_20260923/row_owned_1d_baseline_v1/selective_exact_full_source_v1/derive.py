"""Local review preview: ordinary Hp and compensated Hq; no candidate/compile/run."""
import argparse
import difflib
import hashlib
import json
from pathlib import Path
import sys
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
PARENT=HERE.parent/'exact_gather_source_v1/review-v1'
PARENT_SHA='2699e0ef1690dfbd5d662e9c82a683b097f062db57ef792437d7d857e89565a2'
KERNEL_SHA='def6240b6af4d9f2a4515593c443ecf0810096a74401f4d4d2ef0702cbf794cc'
MATH_MARKER='// RESIDENT-PCG-MATH-FRAGMENT-BEGIN'
OLD_COMMENT='// Physical transport is full-row Neumaier mode0 for both logical purposes.'
NEW_COMMENT='// Physical transport remains mode0; logical Hp uses naive rows and Hq uses Neumaier rows.'


def need(ok,label):
    if not bool(ok):raise ValueError(label)


def identity(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())


def read(path):
    path=Path(path);need(path.is_file() and not path.is_symlink() and path.stat().st_size<2*1024**2,'Regular source artifact')
    return path.read_bytes()


def replace(text,old,new):
    need(text.count(old)==1,'Exact selective source anchor '+old[:90]);return text.replace(old,new,1)


def function(text,name):
    a=text.index('fn '+name+'(');brace=text.index('{',a);level=1;i=brace+1
    while level:
        if text[i]=='{':level+=1
        elif text[i]=='}':level-=1
        i+=1
    return text[a:i]


NAIVE='''fn complete_rows_naive() void {
    // Forward complete CSR rows, each product and addition separately rounded.
    for (@range(u16, 3)) |r| {
        var sum: f32 = 0.0;
        var k: u16 = @as(u16, csr_rowptr[r]);
        const end: u16 = @as(u16, csr_rowptr[r + 1]);
        while (k < end) : (k += 1) {
            const product: f32 = fp_mul(csr_values[k], global_q[csr_columns[k]]);
            sum = fp_add(sum, product);
            status[10] += 1;
        }
        output_bits[r] = @bitcast(u32, sum);
        status[9] += 1;
    }
}
fn complete_rows() void {
    // Capture at H entry must still agree with the unchanged pilot purpose.
    if (!active or pilot_armed or phase != GATHER or run_config[1] != 0 or
        run_config[0] != pilot_status[3] or operator_lifecycle[0] != run_config[0] or
        operator_logical_mode > 1 or pilot_status[22] != operator_logical_mode or
        pilot_status[21] != operator_logical_mode) { error(); return; }
    if (operator_logical_mode == 0) { complete_rows_naive(); }
    else { complete_rows_neumaier(); }
}'''


def derive():
    raw=read(PARENT/'manifest.json');need(identity(raw)['sha256']==PARENT_SHA,'Pinned exact-gather full-source preview')
    parent=json.loads(raw)
    for n,pin in parent['files'].items():need(identity(read(PARENT/n))==pin,'Exact prior preview '+n)
    old=read(PARENT/'kernel.csl').decode();need(identity(old.encode())['sha256']==KERNEL_SHA,'Exact full kernel identity')
    prior_rows=function(old,'complete_rows')
    compensated=replace(prior_rows,'fn complete_rows() void {','fn complete_rows_neumaier() void {')
    new=replace(old,prior_rows,compensated+'\n\n'+NAIVE)
    new=replace(new,'var active: bool = false;','var active: bool = false;\n// Unexported logical purpose captured once per H; physical run_config mode stays zero.\nvar operator_logical_mode: u32 = 2;')
    new=replace(new,'    if (invalid) { error(); }\n    validate_input_matrix();',
        '    if (invalid) { error(); }\n    operator_logical_mode = pilot_status[22];\n'
        '    if (operator_logical_mode > 1 or pilot_status[21] != operator_logical_mode or\n'
        '        pilot_status[3] != run_config[0]) { error(); }\n    validate_input_matrix();')
    new=replace(new,OLD_COMMENT,NEW_COMMENT)
    new=replace(new,'// Resident ABI5 full P2 solver: one cold session, at most 200 updates and 400 Neumaier H products.',
        '// Selective ABI5 full P2 source preview: naive Hp and Neumaier Hq, at most 200 updates and 400 H products.')
    need(old.split(MATH_MARKER,1)[1].replace(OLD_COMMENT,NEW_COMMENT)==new.split(MATH_MARKER,1)[1],
        'All solver math after fragment marker byte-identical except truthful arithmetic comment')
    marker='// EXACT-COPY-GATHER-PROTOTYPE-BEGIN';end='// EXACT-COPY-GATHER-PROTOTYPE-END'
    need(old.split(marker,1)[1].split(end,1)[0]==new.split(marker,1)[1].split(end,1)[0],'Entire exact-gather engine byte-identical')
    need(function(new,'complete_rows_neumaier').replace('fn complete_rows_neumaier()','fn complete_rows()')==prior_rows,
        'Checkpoint Neumaier body unchanged')
    diff=''.join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),fromfile='all-Neumaier-exact-gather/kernel.csl',tofile='selective-arithmetic-review/kernel.csl')).encode()
    return parent,old.encode(),new.encode(),read(PARENT/'layout.csl'),diff


def preview(output):
    output=Path(output).resolve();need(output.parent==HERE and not output.exists(),'Fresh review preview only')
    parent,old,new,layout,diff=derive()
    tests=read(HERE/'tests-v2/result.json');t=json.loads(tests)
    need(t['passed'] is True and t['returncode']==0 and t['known_terminated'] is True and t['failure'] is None,'Tiny source/arithmetic/dispatch tests passed')
    files=dict([('kernel.csl',new),('layout.csl',layout),('changes.diff',diff)])
    output.mkdir()
    for n,r in files.items():
        with (output/n).open('xb') as f:f.write(r)
    result=dict(status='PASS_LOCAL_SELECTIVE_ARITHMETIC_REVIEW_ONLY',source_parent_review_sha256=PARENT_SHA,
        files={n:identity(v) for n,v in files.items()},changed_source_files=['kernel.csl'],layout_byte_identical=True,
        unchanged_source_inventory=parent['unchanged_source_inventory'],exact_gather_engine_byte_identical=True,
        resident_math_byte_identical_except_one_truthful_comment=True,logical_Hp_mode=0,logical_Hq_mode=1,physical_transport_mode=0,
        Hp_arithmetic='Forward separately rounded full-row naive FP32',Hq_arithmetic='Identical forward full-row Neumaier FP32',
        per_H_mode_snapshot_unexported_bytes=4,source_tests=identity(tests),generator=identity(read(Path(__file__))),
        complete_candidate_frozen=False,compiled_fit_proven=False,sdk_resource_reservations_qualified=False,
        native_execution=False,native_accuracy_qualified=False,performance_claimed=False,
        full_solver_qualified=False,validation_and_timing_boundaries_preserved=True)
    with (output/'manifest.json').open('x') as f:json.dump(result,f,indent=2)
    print(json.dumps(dict(status=result['status'],manifest=identity(read(output/'manifest.json')),source_cases_run=0),indent=2))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);preview(p.parse_args().output)
