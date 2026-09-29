"""Local matched ordinary control from the frozen compensated source tree.

Only pe.csl changes relative to the paired compensated candidate. No compiler,
SDK, simulator, subprocess or network calls. All generated outputs exclusive.
"""
import argparse
import difflib
import hashlib
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
COMP=ROOT/'continuation_research_20260923/compensated_spmv_candidate_v1/candidate-v1'
COMP_SHA='e6007810ac7954271b0271b48158315fbec6bda843fadb954386849a8e76f5f7'
ORIGINAL=ROOT/'continuation_research_20260912/full3000_operator_v1/partition_candidate_v1'
ORIGINAL_SHA='fcc696afa724f19dcbfde95ddbb837c80ac807be5b427212f459a016cb632f1d'
PE='hypersparse_spmv/pe.csl'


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
    first='// COMPENSATED-ORDINARY-BEGIN: scalar operations only; no manual arithmetic DSRs.\n'
    last='// COMPENSATED-ORDINARY-END\n\n'
    need(text.count(first)==text.count(last)==1,'Unique compensation helper block')
    begin=text.index(first);end=text.index(last,begin)+len(last)
    block=text[begin:end]
    for token in ('var y_corr_north_buf = @zeros([max_local_nnz_rows]f32);',
                  'var y_corr_south_buf = @zeros([max_local_nnz_rows]f32);',
                  'var y_owner_correction = @zeros([local_out_vec_sz]f32);',
                  'fn compensated_abs(', 'fn compensated_add('):need(block.count(token)==1,'Expected helper component')
    replace(block,'','remove compensation arrays and scalar helpers')
    for direction in ('north','south'):
        replace('            compensated_add(&(y_vals_buf.*)[y_idx], &y_corr_'+direction+'_buf[y_idx], product);',
                '            (y_vals_buf.*)[y_idx] += product;',direction+' ordinary sum retaining explicit product')
    replace('''        // Merge sN,cN,sS,cS only after both compute trains have completed.
        var merged_sum: f32 = 0.0;
        var merged_correction: f32 = 0.0;
        compensated_add(&merged_sum, &merged_correction, y_vals_north_buf[north_idx]);
        compensated_add(&merged_sum, &merged_correction, y_corr_north_buf[north_idx]);
        compensated_add(&merged_sum, &merged_correction, y_vals_south_buf[south_idx]);
        compensated_add(&merged_sum, &merged_correction, y_corr_south_buf[south_idx]);
        curr_val = merged_sum + merged_correction; // One rounded transmitted/local partial.''',
        '''        curr_val = y_vals_north_buf[north_idx] + y_vals_south_buf[south_idx];''',
        'ordinary north plus south partial merge')
    replace('''            const owner_index: u16 = curr_row - y_local_low;
            compensated_add(&(y_local_buf.*)[owner_index], &y_owner_correction[owner_index], curr_val);''',
        '''            (y_local_buf.*)[curr_row - y_local_low] += curr_val;''','ordinary local-owner addition')
    for direction in ('west','east'):
        begin=text.index('fn reduce_local_'+direction+'()');end=text.index('\n}\n',begin)+3
        block=text[begin:end]
        old='''compensated_add(&(y_local_buf.*)[(y_rows_buf.*)[i] - y_local_low],
                            &y_owner_correction[(y_rows_buf.*)[i] - y_local_low], (y_vals_buf.*)[i]);'''
        need(block.count(old)==1,'Unique '+direction+' owner arithmetic')
        replace(block,block.replace(old,'(y_local_buf.*)[(y_rows_buf.*)[i] - y_local_low] += (y_vals_buf.*)[i];'),
            direction+' ordinary owner addition in same callback')
    replace('''    for (@range(u16, local_out_vec_sz)) |i| {
        (y_local_buf.*)[i] = (y_local_buf.*)[i] + y_owner_correction[i];
    }
''','','remove owner correction finish; preserve duplicate guard and timestamp')
    replace('''        y_owner_correction[i] = 0.0;
''','','remove owner correction reset only')
    replace('''    for (@range(u16, max_local_nnz_rows)) |row| {
        y_corr_north_buf[row] = 0.0;
        y_corr_south_buf[row] = 0.0;
    }
''','','remove directional correction resets only')
    for token in ('compensated_add(', 'compensated_abs(', 'y_corr_north_buf', 'y_corr_south_buf', 'y_owner_correction'):
        need(token not in text,'No orphan compensation reference '+token)
    need(text.count('const product: f32 = x_val * (mat_vals_buf.*)[local_col_loc + j];')==2,'Two explicit FP32 products retained')
    return text,records


def read_tree(root,manifest_name,sha):
    raw=(root/manifest_name).read_bytes();need(identity(raw)['sha256']==sha,'Pinned manifest '+str(root))
    manifest=json.loads(raw);need(len(manifest['sources'])==1009,'Closed source count')
    actual={p.relative_to(root/'source').as_posix() for p in (root/'source').rglob('*') if p.is_file()}
    need(actual==set(manifest['sources']),'Exact source inventory')
    sources={}
    for name,pin in manifest['sources'].items():
        path=root/'source'/name;need(not path.is_symlink(),'No symlink source')
        sources[name]=path.read_bytes();need(identity(sources[name])==pin,'Authenticated source '+name)
    return manifest,sources


def authenticated_sources():
    comp,sources=read_tree(COMP,'manifest.json',COMP_SHA)
    original,raw=read_tree(ORIGINAL,'initializer-manifest.json',ORIGINAL_SHA)
    need(comp['original_sources']==original['sources'],'Preserved original source inventory')
    need(comp['original_manifest_sha256']==ORIGINAL_SHA,'Preserved original manifest pin')
    need({name for name in sources if sources[name]!=raw[name]}=={PE,'kernel.csl'},'Frozen compensated original delta')
    return comp,sources,original,raw


def unified(before,after,label_before,label_after):
    return ''.join(''.join(difflib.unified_diff(before[name].decode().splitlines(True),after[name].decode().splitlines(True),
        fromfile=label_before+'/source/'+name,tofile=label_after+'/source/'+name)) for name in sorted(before) if before[name]!=after[name])


def write(path,raw):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('xb') as handle:handle.write(raw)


def derive(output):
    output=Path(output).resolve();need(output.is_relative_to(HERE) and output!=HERE and not output.exists(),'Fresh owned derivation')
    comp,sources,original,old=authenticated_sources();transformed,patches=transform_native(sources[PE].decode('utf8'))
    candidate=dict(sources);candidate[PE]=transformed.encode('utf8')
    paired_changed={name for name in sources if candidate[name]!=sources[name]}
    original_changed={name for name in old if candidate[name]!=old[name]}
    need(paired_changed=={PE} and original_changed=={PE,'kernel.csl'},'Exact paired/original file deltas')
    matrices=[n for n in old if n.startswith('matrix/')]
    need(len(matrices)==1000 and all(candidate[n]==sources[n]==old[n] for n in matrices),'All matrix initializers unchanged')
    need(candidate['kernel.csl']==sources['kernel.csl'],'Matched wrapper bit-identical')
    output.mkdir(exist_ok=False)
    for name,raw in candidate.items():write(output/'source'/name,raw)
    original_diff=unified(old,candidate,'original','ordinary-candidate')
    paired_diff=unified(sources,candidate,'compensated-candidate','ordinary-candidate')
    write(output/'changes.diff',original_diff.encode());write(output/'matched-changes.diff',paired_diff.encode())
    after_comp,after,after_original,after_old=authenticated_sources()
    need(after==sources and after_old==old and after_comp==comp and after_original==original,'Preserved parent source trees')
    report=dict(status='PASS_LOCAL_MATCHED_ORDINARY_SOURCE_DERIVATION_ONLY',
        original_root=str(ORIGINAL),original_manifest_sha256=ORIGINAL_SHA,original_sources=comp['original_sources'],
        matched_compensated_root=str(COMP),matched_compensated_manifest_sha256=COMP_SHA,matched_compensated_sources=comp['sources'],
        sources={name:identity(raw) for name,raw in candidate.items()},source_patch={PE:patches},
        diff=identity(original_diff.encode()),matched_compensated_diff=identity(paired_diff.encode()),
        generator=identity(Path(__file__).read_bytes()),
        modified_files=sorted(original_changed),unchanged_file_count=1007,
        matched_compensated_modified_files=sorted(paired_changed),matched_compensated_unchanged_file_count=1008,
        all1000_matrix_initializers_byte_identical=True,layout_ownership_protocol_and_third_party_byte_identical=True,
        kernel_only_admission_guard_changed=True,kernel_byte_identical_to_compensated=True,
        ordinary_train_routing_and_transfer_formats_unchanged=True,common_duplicate_completion_guard_preserved=True,
        common_timestamps_status_and_readback_preserved=True,explicit_fp32_product_temporaries_preserved=True,
        geometry=comp['geometry'],extra_declared_data=dict(north_correction_bytes=0,south_correction_bytes=0,owner_correction_bytes=0,total_bytes=0),
        removed_declared_compensation_bytes_per_PE=972,added_code_and_stack_bytes_unknown=True,linked_fit_proven=False,
        scope='Matched first epoch1/mode0 ordinary product in fresh runtime only; no repeated-call or solver qualification.',
        serial_carry_public_entry_disabled=True,compiler_invoked=False,native_execution=False,numerical_accuracy_proven=False,performance_claimed=False,
        arithmetic_caveat='Explicit source products do not certify optimizer fusion/reassociation; compare emitted implementations.')
    write(output/'manifest.json',(json.dumps(report,indent=2,sort_keys=True,allow_nan=False)+'\n').encode())
    print(json.dumps({k:report[k] for k in ('status','modified_files','matched_compensated_modified_files','matched_compensated_unchanged_file_count','removed_declared_compensation_bytes_per_PE')},indent=2))
    return report


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);derive(p.parse_args().output)
