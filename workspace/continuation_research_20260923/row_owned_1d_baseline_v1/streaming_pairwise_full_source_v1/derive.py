"""Source-only ten-FP32 streaming implementation of the existing padded pair tree."""
import argparse
import difflib
import hashlib
import json
from pathlib import Path
import sys
sys.dont_write_bytecode=True

HERE=Path(__file__).resolve().parent
PARENT=HERE.parent/'pairwise_exact_full_source_v1/review-v1'
PARENT_SHA='2b4315a876c61632ec2136fded588a2bd27fe4b8cf59a6d66b32d24fd1aec48b'
KERNEL_SHA='7a89d0a2d3bab763322a1c47af3c282cb571d5abf3959e2eb44591bc6d81bd59'
OLD_STORAGE='// Exactly 2048 new payload bytes; not exported or used by gather.\nvar pairwise_scratch = @zeros([512]f32);'
NEW_STORAGE='// Ten subtree levels, 40 payload bytes; not exported or used by gather.\nvar pairwise_stack = @zeros([10]f32);'


def need(ok,label):
    if not bool(ok):raise ValueError(label)


def identity(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())


def read(path):
    path=Path(path);need(path.is_file() and not path.is_symlink() and path.stat().st_size<=4*1024**2,'Regular bounded source')
    return path.read_bytes()


def replace(text,old,new):
    need(text.count(old)==1,'Exact unique source anchor '+old[:90]);return text.replace(old,new,1)


def function(text,name):
    start=text.index('fn '+name+'(');i=text.index('{',start)+1;depth=1
    while depth:
        if text[i]=='{':depth+=1
        elif text[i]=='}':depth-=1
        i+=1
    return text[start:i]


STREAMING='''fn complete_rows_pairwise() void {
    // Binary carries combine the earlier left subtree with the incoming right subtree.
    // Feed every positive-zero padded leaf, preserving the existing adjacent tree.
    for (@range(u16, 3)) |r| {
        const begin: u16 = @as(u16, csr_rowptr[r]);
        const end: u16 = @as(u16, csr_rowptr[r + 1]);
        if (begin > end or end > CAP) { error(); return; }
        const terms: u16 = end - begin;
        if (terms > 512) { error(); return; }
        var leaves: u16 = 1;
        var root_level: u16 = 0;
        while (leaves < terms) { leaves *= 2; root_level += 1; }
        if (root_level >= 10) { error(); return; }
        for (@range(u16, 10)) |j| { pairwise_stack[j] = 0.0; }
        var j: u16 = 0;
        while (j < leaves) : (j += 1) {
            var carry: f32 = 0.0;
            if (j < terms) {
                const k: u16 = begin + j;
                carry = fp_mul(csr_values[k], global_q[csr_columns[k]]);
                status[10] += 1;
            }
            var occupied: u16 = j;
            var level: u16 = 0;
            while ((occupied & 1) != 0) {
                if (level >= 9) { error(); return; }
                carry = fp_add(pairwise_stack[level], carry);
                occupied = occupied / 2;
                level += 1;
            }
            if (level >= 10) { error(); return; }
            pairwise_stack[level] = carry;
        }
        output_bits[r] = @bitcast(u32, pairwise_stack[root_level]);
        status[9] += 1;
    }
}'''


def transform(raw):
    need(identity(raw)['sha256']==KERNEL_SHA,'Exact prior pairwise source preview')
    text=raw.decode();old_function=function(text,'complete_rows_pairwise')
    changed=replace(replace(text,old_function,STREAMING),OLD_STORAGE,NEW_STORAGE)
    restored=replace(replace(changed,NEW_STORAGE,OLD_STORAGE),STREAMING,old_function)
    need(restored.encode()==raw,'Only Hq function and scratch declaration/comment changed')
    return changed.encode()


def derive():
    manifest=read(PARENT/'manifest.json');need(identity(manifest)['sha256']==PARENT_SHA,'Exact pairwise preview manifest')
    parent=json.loads(manifest)
    need(parent['parent_candidate_manifest_sha256']=='72ead088882f2602e2f4789c180e7e223da579d4639140004ad10a080d616a34'
         and parent['online_relative_residual']==1e-6 and parent['offline_relative_residual']==1e-6
         and parent['offline_charge_max']==1e-6 and parent['neutrality']==2**-24,'Same already explicit pairwise stopping policy')
    raw=read(PARENT/'kernel.csl');layout=read(PARENT/'layout.csl')
    need(identity(raw)==parent['files']['kernel.csl'] and identity(layout)==parent['files']['layout.csl'],'Authenticated source pair')
    need(len(parent['unchanged_source_inventory'])==1003,'Same matrix/layout/SDK inventory')
    kernel=transform(raw)
    diff=''.join(difflib.unified_diff(raw.decode().splitlines(True),kernel.decode().splitlines(True),
        fromfile='512-word-pairwise/kernel.csl',tofile='10-word-streaming-pairwise/kernel.csl')).encode()
    return parent,raw,kernel,layout,diff


def preview(output):
    output=Path(output).resolve()
    need(output.parent==HERE and output.name=='review-v1' and not output.exists(),'Exclusive source review only')
    parent,old,kernel,layout,diff=derive();captures={}
    for name in ('model-tests-v1','source-tests-v1'):
        raw=read(HERE/name/'result.json');test=json.loads(raw)
        need(test['passed'] is True and test['known_terminated'] is True and test['returncode']==0 and test['failure'] is None,'Bounded '+name+' passed')
        captures[name]=identity(raw)
    files={'kernel.csl':kernel,'layout.csl':layout,'changes.diff':diff}
    result=dict(schema='streaming-pairwise-Hq-exact-tree-source-preview-v1',status='PASS_LOCAL_STREAMING_PAIRWISE_SOURCE_PREVIEW_ONLY',
        parent_review_manifest_sha256=PARENT_SHA,parent_kernel=identity(old),files={n:identity(v) for n,v in files.items()},
        unchanged_source_inventory=parent['unchanged_source_inventory'],changed_source_files=['kernel.csl'],
        only_Hq_function_and_scratch_changed=True,Hp_gather_recurrence_modes_and_gates_byte_identical=True,
        online_relative_residual=1e-6,offline_relative_residual=1e-6,offline_charge_max=1e-6,neutrality=2**-24,
        maximum_row_terms=512,stack_f32_elements=10,declared_Hq_payload_bytes=40,
        parent_scratch_payload_bytes=2048,declared_payload_reduction_bytes=2008,
        arithmetic='Same separately rounded products, padded positive-zero leaves and oriented adjacent FP32 tree; different scheduling of independent nodes',
        exact_host_association_tests='All lengths0..512 symbolic distinct-leaf topology and adversarial FP32 words; preserved tiny row/block fixtures',
        local_checks_reordered_on_invalid_data=True,invalid_intermediate_error_sequence_equivalence_claimed=False,
        source_tests=captures,generator=identity(read(Path(__file__))),model=identity(read(HERE/'model.py')),
        compiler_invocations=0,runtime_sessions=0,numerical_solver_runs=0,network_connections=0,
        complete_candidate_frozen=False,compiled_fit_proven=False,code_growth_bytes=None,
        native_execution=False,native_accuracy_qualified=False,performance_claimed=False,novelty_claimed=False)
    output.mkdir()
    for name,value in files.items():
        with (output/name).open('xb') as stream:stream.write(value)
    with (output/'manifest.json').open('x',encoding='utf8') as stream:json.dump(result,stream,indent=2)
    need(read(PARENT/'kernel.csl')==old,'Original pairwise preview preserved')
    print(json.dumps(dict(status=result['status'],manifest=identity(read(output/'manifest.json')),
        kernel=identity(kernel),declared_Hq_payload_bytes=40,source_cases_run=0),indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',required=True,type=Path)
    preview(parser.parse_args().output)
