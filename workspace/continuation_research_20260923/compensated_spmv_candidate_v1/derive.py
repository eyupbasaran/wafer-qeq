"""Deterministically derive a fresh ordinary-only compensated source tree.

Local source generation only. No compiler, SDK, runtime, subprocess or network.
All original files are authenticated and remain unchanged. Generated files and
the full unified diff are exclusive outputs in this versioned directory.
"""
import argparse
import difflib
import hashlib
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
BASE=ROOT/'continuation_research_20260912/full3000_operator_v1/partition_candidate_v1'
BASE_MANIFEST_SHA='fcc696afa724f19dcbfde95ddbb837c80ac807be5b427212f459a016cb632f1d'
MODIFIED={'kernel.csl','hypersparse_spmv/pe.csl'}

HELPER='''// COMPENSATED-ORDINARY-BEGIN: scalar operations only; no manual arithmetic DSRs.
// North and south own distinct corrections until compute_done starts reduction.
var y_corr_north_buf = @zeros([max_local_nnz_rows]f32);
var y_corr_south_buf = @zeros([max_local_nnz_rows]f32);
var y_owner_correction = @zeros([local_out_vec_sz]f32);

fn compensated_abs(value: f32) f32 {
    return @bitcast(f32, @bitcast(u32, value) & 0x7fffffff);
}

fn compensated_add(sum: *f32, correction: *f32, value: f32) void {
    const old_sum: f32 = sum.*;
    const updated: f32 = old_sum + value;
    var increment: f32 = 0.0;
    if (compensated_abs(old_sum) >= compensated_abs(value)) {
        const difference: f32 = old_sum - updated;
        increment = difference + value;
    } else {
        const difference: f32 = value - updated;
        increment = difference + old_sum;
    }
    correction.* = correction.* + increment;
    sum.* = updated;
}
// COMPENSATED-ORDINARY-END

'''


def need(ok,label):
    if not bool(ok):raise ValueError(label)


def identity(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())


def edit(text,old,new,label,records):
    need(text.count(old)==1,'Exact unique edit anchor: '+label)
    records.append(dict(label=label,before=identity(old.encode()),after=identity(new.encode())))
    return text.replace(old,new,1)


def transform_native(text):
    records=[]
    def replace(old,new,label):
        nonlocal text
        text=edit(text,old,new,label,records)
    replace('var h_mode: u32 = 0; // 0 ordinary SDK association, 1 canonical Kahan',
            'const h_mode: u32 = 0; // First-call compensated ordinary specialization; serial Hq unreachable.',
            'ordinary-only compile-time mode')
    replace('// buffers for east and west trains\n',HELPER+'// buffers for east and west trains\n',
            'directional and owner corrections plus scalar Neumaier helper')
    ordinary='''            (y_vals_buf.*)[y_idx] += x_val * (mat_vals_buf.*)[local_col_loc + j];'''
    # The two identical arithmetic statements are isolated by function ranges.
    for direction,next_marker in (('north','// perform local compute using buffer for input x-vec (south)'),
                                   ('south','// if something to do after reduction is finished')):
        start=text.index('fn compute_'+direction+'_fn(');end=text.index(next_marker,start)
        body=text[start:end];need(body.count(ordinary)==1,'One '+direction+' accumulation site')
        replacement='''            const product: f32 = x_val * (mat_vals_buf.*)[local_col_loc + j];
            compensated_add(&(y_vals_buf.*)[y_idx], &y_corr_DIRECTION_buf[y_idx], product);'''.replace('DIRECTION',direction)
        changed=body.replace(ordinary,replacement)
        replace(body,changed,direction+' separately rounded product and compensated accumulation')
    replace('''        curr_val = y_vals_north_buf[north_idx] + y_vals_south_buf[south_idx];''',
'''        // Merge sN,cN,sS,cS only after both compute trains have completed.
        var merged_sum: f32 = 0.0;
        var merged_correction: f32 = 0.0;
        compensated_add(&merged_sum, &merged_correction, y_vals_north_buf[north_idx]);
        compensated_add(&merged_sum, &merged_correction, y_corr_north_buf[north_idx]);
        compensated_add(&merged_sum, &merged_correction, y_vals_south_buf[south_idx]);
        compensated_add(&merged_sum, &merged_correction, y_corr_south_buf[south_idx]);
        curr_val = merged_sum + merged_correction; // One rounded transmitted/local partial.''',
        'compensated directional merge and one FP32 partial')
    replace('''            (y_local_buf.*)[curr_row - y_local_low] += curr_val;''',
'''            const owner_index: u16 = curr_row - y_local_low;
            compensated_add(&(y_local_buf.*)[owner_index], &y_owner_correction[owner_index], curr_val);''',
        'local partial enters compensated owner sum')
    for direction in ('west','east'):
        start=text.index('fn reduce_local_'+direction+'()')
        end=text.index('\n}\n',start)+3
        body=text[start:end]
        statement='(y_local_buf.*)[(y_rows_buf.*)[i] - y_local_low] += (y_vals_buf.*)[i];'
        need(body.count(statement)==1,'One owner '+direction+' addition')
        new=body.replace(statement,
            'compensated_add(&(y_local_buf.*)[(y_rows_buf.*)[i] - y_local_low],\n'
            '                            &y_owner_correction[(y_rows_buf.*)[i] - y_local_low], (y_vals_buf.*)[i]);')
        replace(body,new,direction+' received partial enters compensated owner sum')
    replace('''fn post_processing() void {
    // reduce is done. record the time.''',
'''fn post_processing() void {
    // Both horizontal trains are complete. Finalize once before the end timestamp.
    if ((native_status.*)[18] != 0) { hq_error(); return; }
    for (@range(u16, local_out_vec_sz)) |i| {
        (y_local_buf.*)[i] = (y_local_buf.*)[i] + y_owner_correction[i];
    }
    // reduce is done. record the time.''',
        'owner correction finalized once before end timestamp and output export')
    replace('''        (y_local_buf.*)[i] = 0.0;
    }
    i = 0;
    while (i < (local_nnz_rows.*)[0])''',
'''        (y_local_buf.*)[i] = 0.0;
        y_owner_correction[i] = 0.0;
    }
    for (@range(u16, max_local_nnz_rows)) |row| {
        y_corr_north_buf[row] = 0.0;
        y_corr_south_buf[row] = 0.0;
    }
    i = 0;
    while (i < (local_nnz_rows.*)[0])''',
        'per-call correction reset before train activation')
    start=text.index('fn begin_carry() void {');end=text.index('\nfn compute_block()',start)
    replace(text[start:end],'''fn begin_carry() void {
    // Fail-closed compatibility symbol; this specialization never sends serial Hq.
    hq_error();
}
''','disable public serial carry entry')
    replace('''    if (mode > 1 or epoch == 0 or epoch > 65535 or''',
            '''    if (mode != 0 or epoch != 1 or''','first-call mode0 admission')
    replace('''    h_mode = mode;
''','', 'remove runtime mode assignment')
    return text,records


def transform_kernel(text):
    records=[]
    old='''    if (run_config[0] == 0 or run_config[0] > 4 or
        run_config[0] != last_completed_epoch + 1) { bad += 1; }
    const expected_mode: u32 = if (run_config[0] == 2 or run_config[0] == 3) @as(u32, 1) else @as(u32, 0);
    if (run_config[1] != expected_mode) { bad += 1; }'''
    new='''    // This candidate admits one ordinary product in a fresh runtime only.
    if (run_config[0] != 1 or last_completed_epoch != 0 or
        run_config[1] != 0) { bad += 1; }'''
    return edit(text,old,new,'strict first-call wrapper admission; protocol otherwise unchanged',records),records


def authenticated_sources():
    raw=(BASE/'initializer-manifest.json').read_bytes()
    need(identity(raw)['sha256']==BASE_MANIFEST_SHA,'Exact original initializer manifest')
    manifest=json.loads(raw);need(len(manifest['sources'])==1009,'Original closed source inventory')
    actual={p.relative_to(BASE/'source').as_posix() for p in (BASE/'source').rglob('*') if p.is_file()}
    need(actual==set(manifest['sources']),'No unexpected or missing original source files')
    sources={}
    for name,pin in manifest['sources'].items():
        path=BASE/'source'/name;need(not path.is_symlink(),'No symlink original source')
        sources[name]=path.read_bytes();need(identity(sources[name])==pin,'Authenticated original source '+name)
    return manifest,sources


def write_json(path,value):
    with path.open('x',encoding='utf8',newline='\n') as f:json.dump(value,f,indent=2,sort_keys=True,allow_nan=False);f.write('\n')


def derive(output):
    output=Path(output).resolve()
    need(output.is_relative_to(HERE) and output!=HERE and not output.exists(),'Fresh owned derivation path')
    original,sources=authenticated_sources()
    changed={};patches={}
    for name,transform in (('hypersparse_spmv/pe.csl',transform_native),('kernel.csl',transform_kernel)):
        text,records=transform(sources[name].decode('utf8'));changed[name]=text.encode('utf8');patches[name]=records
    output.mkdir(exist_ok=False)
    candidate={name:changed.get(name,raw) for name,raw in sources.items()}
    for name,raw in candidate.items():
        path=output/'source'/name;path.parent.mkdir(parents=True,exist_ok=True)
        with path.open('xb') as f:f.write(raw)
    diff=''.join(''.join(difflib.unified_diff(sources[name].decode().splitlines(True),candidate[name].decode().splitlines(True),
                  fromfile='original/source/'+name,tofile='candidate/source/'+name)) for name in sorted(MODIFIED))
    with (output/'changes.diff').open('x',encoding='utf8',newline='\n') as f:f.write(diff)
    _,after=authenticated_sources();need(after==sources,'All original source bytes remain unchanged')
    altered={name for name in sources if sources[name]!=candidate[name]};need(altered==MODIFIED,'Only two permitted files changed')
    initializer_names={name for name in sources if name.startswith('matrix/')}
    need(len(initializer_names)==1000 and all(candidate[name]==sources[name] for name in initializer_names),'All1000 matrix initializers unchanged')
    report=dict(status='PASS_LOCAL_COMPENSATED_ORDINARY_SOURCE_DERIVATION_ONLY',
        original_root=str(BASE),original_manifest_sha256=BASE_MANIFEST_SHA,
        original_sources={name:identity(raw) for name,raw in sources.items()},sources={name:identity(raw) for name,raw in candidate.items()},
        source_patch=patches,diff=identity(diff.encode()),generator=identity(Path(__file__).read_bytes()),
        modified_files=sorted(altered),unchanged_file_count=len(sources)-len(altered),
        all1000_matrix_initializers_byte_identical=True,layout_ownership_protocol_and_third_party_byte_identical=True,
        kernel_only_admission_guard_changed=True,ordinary_train_routing_and_transfer_formats_unchanged=True,
        geometry=dict(width=40,height=25,n=3000,max_local_nnz_rows=120,local_out_vec_sz=3),
        extra_declared_data=dict(north_correction_bytes=480,south_correction_bytes=480,owner_correction_bytes=12,total_bytes=972),
        added_code_and_stack_bytes_unknown=True,linked_fit_proven=False,
        scope='First epoch1/mode0 product in fresh runtime only; no repeated-call or solver qualification.',
        scalar_microprobe_is_not_new_compiler_context_proof=True,serial_carry_public_entry_disabled=True,
        compiler_invoked=False,native_execution=False,numerical_accuracy_proven=False,performance_claimed=False)
    write_json(output/'manifest.json',report)
    print(json.dumps({key:report[key] for key in ('status','modified_files','unchanged_file_count','extra_declared_data','scope')},indent=2))
    return report


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,required=True)
    derive(parser.parse_args().output)
