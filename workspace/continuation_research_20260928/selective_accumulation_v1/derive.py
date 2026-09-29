"""LOCAL ONLY: derive two ABI30 policies from one exact CHO105 source scaffold."""
import copy
import difflib
import hashlib
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
PARENT=HERE.parent/'cho105_resident_v1/candidate-v1'
PARENT_SHA='d095a8dd1df476c61d4da4fa2caca6befa1e618f02f287020b8d4bd803bb455e'
NATIVE='hypersparse_spmv/pe.csl'
STATUS_FIELDS=['policy','latched_epoch','logical_purpose','actual_selector','ordinary_native_entries',
               'accurate_native_entries','first_H_selector','errors']


def need(ok,label):
    if not bool(ok):raise ValueError(label)


def identity(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())


def replace(text,old,new,count=1):
    options=[(old,new)]
    if '\n' in old:options.append((old.replace('\n','\r\n'),new.replace('\n','\r\n')))
    matches=[(a,b) for a,b in options if text.count(a)==count]
    need(len(matches)==1,'Unique exact replacement anchor '+old[:80])
    a,b=matches[0];return text.replace(a,b,count)


def authenticated_parent():
    raw=(PARENT/'manifest.json').read_bytes();need(identity(raw)['sha256']==PARENT_SHA,'Exact ABI29 parent')
    m=json.loads(raw);actual={}
    for p in (PARENT/'source').rglob('*'):
        need(not p.is_symlink(),'No source links')
        if p.is_file():actual[p.relative_to(PARENT/'source').as_posix()]=p.read_bytes()
    need(len(actual)==44 and {k:identity(v) for k,v in actual.items()}==m['sources'],'Closed44 parent sources')
    artifacts={}
    for name,pin in m['artifacts'].items():
        path=PARENT/name;need(path.is_file() and not path.is_symlink(),'Regular immutable artifact')
        artifacts[name]=path.read_bytes();need(identity(artifacts[name])==pin,'Exact artifact '+name)
    return raw,m,actual,artifacts


LATCH='''// SELECTIVE-ACCUMULATION-LATCH: called before the existing READY agreement.
fn accumulation_error() void {
    if ((arith_status.*)[7] < 65535) { (arith_status.*)[7] += 1; }
}
fn latch_accumulation(epoch: u32, logical_purpose: u32) bool {
    const previous_complete: bool = if (epoch == 1)
        (arith_status.*)[1] == 0 and (native_status.*)[18] == 0
        else (native_status.*)[18] == 1;
    if (accumulation_policy > 1 or logical_purpose > 1 or epoch == 0 or epoch > 400 or
        accumulation_pending or epoch != (arith_status.*)[1] + 1 or !previous_complete) {
        accumulation_error(); return false;
    }
    use_compensated = accumulation_policy == 0 or logical_purpose == 1;
    (arith_status.*)[0] = accumulation_policy;
    (arith_status.*)[1] = epoch;
    (arith_status.*)[2] = logical_purpose;
    (arith_status.*)[3] = if (use_compensated) @as(u32, 1) else @as(u32, 0);
    accumulation_pending = true;
    return true;
}

'''

ENTRY='''    // A late selector fault is recorded, then the ordinary transport drains.
    // There is no new one-PE early return or precision-dependent traffic path.
    const selector: u32 = if (use_compensated) @as(u32, 1) else @as(u32, 0);
    if (!accumulation_pending or mode != 0 or (arith_status.*)[1] != epoch or
        (arith_status.*)[2] > 1 or (arith_status.*)[3] != selector or
        ((arith_status.*)[2] == 1 and !use_compensated)) {
        accumulation_error(); hq_error();
        use_compensated = true; (arith_status.*)[3] = 1;
    }
    accumulation_pending = false;
    if (use_compensated) { (arith_status.*)[5] += 1; }
    else { (arith_status.*)[4] += 1; }
    if (epoch == 1) {
        (arith_status.*)[6] = if (use_compensated) @as(u32, 1) else @as(u32, 0);
    }
    h_mode = 0; // The arithmetic selector never selects ordered-Kahan transport.
'''


def derive_sources(parent):
    out=dict(parent)
    kernel=parent['kernel.csl'].decode()
    kernel=replace(kernel,'param spmvParams;','param spmvParams;\nparam accumulation_policy: u32;')
    kernel=replace(kernel,'uncompiled ABI29 CHO105 regression candidate.','ABI30 common-scaffold CHO105 accumulation-policy candidate.')
    kernel=replace(kernel,'var native_status = @zeros([24]u32);',
        'var native_status = @zeros([24]u32);\n// policy,epoch,purpose,selector,ordinary entries,accurate entries,first selector,errors\nvar arith_status = @zeros([8]u32);\nvar arith_status_ptr: [*]u32 = &arith_status;')
    kernel=replace(kernel,'     .native_status = &native_status,',
        '     .native_status = &native_status,\n     .accumulation_policy = accumulation_policy,\n     .arith_status = &arith_status,')
    kernel=replace(kernel,'    body_status[2] += 1; bridge_status[9] += 1; bridge_stamp(5);',
        '''    body_status[2] += 1; bridge_status[9] += 1; bridge_stamp(5);
    const expected_selector: u32 = if (accumulation_policy == 0 or pilot_status[22] == 1)
        @as(u32, 1) else @as(u32, 0);
    if (arith_status[0] != accumulation_policy or arith_status[1] != epoch_config[0] or
        arith_status[2] != pilot_status[22] or arith_status[3] != expected_selector or
        arith_status[7] != 0) { record_wrapper_error(); }''')
    kernel=replace(kernel,'    epoch_config[0] = run_config[0]; epoch_config[1] = 0;\n    active = true; bridge_begin_epoch();',
        '''    epoch_config[0] = run_config[0]; epoch_config[1] = 0;
    // Any invalid latch joins the existing READY error consensus; no early return.
    if (!spmv_mod.latch_accumulation(epoch_config[0], pilot_status[22])) { record_wrapper_error(); }
    active = true; bridge_begin_epoch();''')
    for old,new in [('pilot_status[23] = 29;','pilot_status[23] = 30;'),('qfp_root(1, 29);','qfp_root(1, 30);'),
                    ('bridge_status[14] = 29;','bridge_status[14] = 30;')]:kernel=replace(kernel,old,new)
    kernel=replace(kernel,'    @comptime_assert(@is_arch("wse3"));',
        '    @comptime_assert(@is_arch("wse3"));\n    @comptime_assert(accumulation_policy <= 1);')
    kernel=replace(kernel,'    @export_symbol(native_status_ptr, "native_status");',
        '    @export_symbol(native_status_ptr, "native_status");\n    @export_symbol(arith_status_ptr, "arith_status");')
    layout=parent['layout.csl'].decode()
    layout=replace(layout,'param nrows: u32;   // total number of matrix rows',
        'param accumulation_policy: u32; // 0 all-compensated,1 ordinary Hp / accurate Hq\nparam nrows: u32;   // total number of matrix rows')
    layout=replace(layout,'            .ownership = owners.get_params(pcol_id, prow_id),',
        '            .ownership = owners.get_params(pcol_id, prow_id),\n            .accumulation_policy = accumulation_policy,',35)
    layout=replace(layout,'    @export_name("native_status", [*]u32, true);',
        '    @export_name("native_status", [*]u32, true);\n    @export_name("arith_status", [*]u32, true);')
    native=parent[NATIVE].decode()
    native=replace(native,'param native_status: *[24]u32;',
        '''param native_status: *[24]u32;
param accumulation_policy: u32;
param arith_status: *[8]u32;
var use_compensated: bool = true;
var accumulation_pending: bool = false;
comptime { @comptime_assert(accumulation_policy <= 1); }''')
    native=replace(native,'var h_mode: u32 = 0; // 0 ordinary SDK association, 1 canonical Kahan',
        'var h_mode: u32 = 0; // physical0 parallel transport; precision uses a separate selector')
    for direction in ('north','south'):
        old=f'''            const product: f32 = x_val * (mat_vals_buf.*)[local_col_loc + j];
            compensated_add(&(y_vals_buf.*)[y_idx], &y_corr_{direction}_buf[y_idx], product);'''
        new=f'''            if (use_compensated) {{
                const product: f32 = x_val * (mat_vals_buf.*)[local_col_loc + j];
                compensated_add(&(y_vals_buf.*)[y_idx], &y_corr_{direction}_buf[y_idx], product);
            }} else {{
                (y_vals_buf.*)[y_idx] += x_val * (mat_vals_buf.*)[local_col_loc + j];
            }}'''
        native=replace(native,old,new)
    native=replace(native,'''    for (@range(u16, local_out_vec_sz)) |i| {
        (y_local_buf.*)[i] = (y_local_buf.*)[i] + y_owner_correction[i];
    }''','''    if (use_compensated) {
        for (@range(u16, local_out_vec_sz)) |i| {
            (y_local_buf.*)[i] = (y_local_buf.*)[i] + y_owner_correction[i];
        }
    }''')
    old='''        // Merge sN,cN,sS,cS only after both compute trains have completed.
        var merged_sum: f32 = 0.0;
        var merged_correction: f32 = 0.0;
        compensated_add(&merged_sum, &merged_correction, y_vals_north_buf[north_idx]);
        compensated_add(&merged_sum, &merged_correction, y_corr_north_buf[north_idx]);
        compensated_add(&merged_sum, &merged_correction, y_vals_south_buf[south_idx]);
        compensated_add(&merged_sum, &merged_correction, y_corr_south_buf[south_idx]);
        curr_val = merged_sum + merged_correction; // One rounded transmitted/local partial.'''
    new='''        if (use_compensated) {
            // Merge sN,cN,sS,cS only after both compute trains have completed.
            var merged_sum: f32 = 0.0;
            var merged_correction: f32 = 0.0;
            compensated_add(&merged_sum, &merged_correction, y_vals_north_buf[north_idx]);
            compensated_add(&merged_sum, &merged_correction, y_corr_north_buf[north_idx]);
            compensated_add(&merged_sum, &merged_correction, y_vals_south_buf[south_idx]);
            compensated_add(&merged_sum, &merged_correction, y_corr_south_buf[south_idx]);
            curr_val = merged_sum + merged_correction; // One rounded transmitted/local partial.
        } else {
            curr_val = y_vals_north_buf[north_idx] + y_vals_south_buf[south_idx];
        }'''
    native=replace(native,old,new)
    native=replace(native,'            compensated_add(&(y_local_buf.*)[owner_index], &y_owner_correction[owner_index], curr_val);',
        '''            if (use_compensated) {
                compensated_add(&(y_local_buf.*)[owner_index], &y_owner_correction[owner_index], curr_val);
            } else {
                (y_local_buf.*)[owner_index] += curr_val;
            }''')
    for indent in ('            ','        '):
        old=indent+'''compensated_add(&(y_local_buf.*)[(y_rows_buf.*)[i] - y_local_low],
                            &y_owner_correction[(y_rows_buf.*)[i] - y_local_low], (y_vals_buf.*)[i]);'''
        new=indent+'''if (use_compensated) {
'''+indent+'''    compensated_add(&(y_local_buf.*)[(y_rows_buf.*)[i] - y_local_low],
                                &y_owner_correction[(y_rows_buf.*)[i] - y_local_low], (y_vals_buf.*)[i]);
'''+indent+'''} else {
'''+indent+'''    (y_local_buf.*)[(y_rows_buf.*)[i] - y_local_low] += (y_vals_buf.*)[i];
'''+indent+'''}'''
        native=replace(native,old,new)
    native=replace(native,'fn reset_hq(epoch: u32) void {',LATCH+'fn reset_hq(epoch: u32) void {')
    native=replace(native,'    h_mode = mode;',ENTRY.rstrip('\n'))
    out['kernel.csl']=kernel.encode();out['layout.csl']=layout.encode();out[NATIVE]=native.encode()
    need({k for k in parent if parent[k]!=out[k]}=={'kernel.csl','layout.csl',NATIVE},'Only3 common files changed')
    return out


def write_json(path,value):
    with path.open('x',encoding='utf8',newline='\n') as f:json.dump(value,f,indent=2,sort_keys=True,allow_nan=False);f.write('\n')


def main():
    raw,parent,before,artifacts=authenticated_parent();common=derive_sources(before)
    names={0:'candidate-allcomp-v1',1:'candidate-selective-v1'}
    need(all(not (HERE/n).exists() for n in names.values()),'Both prospective arm directories fresh')
    diff=''.join(''.join(difflib.unified_diff(before[n].decode().splitlines(True),common[n].decode().splitlines(True),
                  fromfile='ABI29/'+n,tofile='ABI30-common/'+n)) for n in ('kernel.csl','layout.csl',NATIVE))
    results={}
    for policy,name in names.items():
        folder=HERE/name;folder.mkdir()
        for relative,content in common.items():
            path=folder/'source'/relative;path.parent.mkdir(parents=True,exist_ok=True)
            with path.open('xb') as f:f.write(content)
        for relative,content in artifacts.items():
            with (folder/relative).open('xb') as f:f.write(content)
        with (folder/'common-changes.diff').open('xb') as f:f.write(diff.encode())
        manifest=copy.deepcopy(parent)
        manifest.update(schema='cho105-sdk-resident-accumulation-policy-source-v1',abi=30,
            policy_id=policy,policy_name='all-compensated' if policy==0 else 'ordinary-Hp-accurate-Hq',
            parent_manifest=identity(raw),source_files_identical_between_policies=True,
            policy_selected_only_by_compiler_parameter=True,source_changes=['kernel.csl','layout.csl',NATIVE],
            sources={n:identity(v) for n,v in common.items()},generator=identity(Path(__file__).read_bytes()),
            common_diff=identity(diff.encode()),arithmetic_status=dict(name='arith_status',extent=8,kind='u4',fields=STATUS_FIELDS),
            initial_arithmetic_status='all zeros',physical_h_mode=0,selector_ordinary=0,selector_compensated=1,
            selector_latched_before_READY=True,invalid_latch_joins_existing_READY_error_consensus=True,
            correction_reset_unchanged=True,method_mathematics_unchanged=True,compiled_fit=False,runtime_qualified=False,
            compiled_arithmetic_qualified=False,publication_claim=False,
            requires=['independent exact common-source and policy review','fresh all35 actual initialized-ELF admission for each compiled policy',
                      'prospective ABI30 raw-wire/policy/endpoint auditor','one separately admitted cold runtime and complete custody per policy'])
        manifest['compiler_params']['accumulation_policy']=policy
        write_json(folder/'manifest.json',manifest)
        results[name]=dict(policy=policy,manifest=identity((folder/'manifest.json').read_bytes()),sources=44)
    need(authenticated_parent()[2]==before,'Parent sources unchanged')
    write_json(HERE/'generation-v1.json',dict(status='PASS_LOCAL_ABI30_COMMON_SOURCE_GENERATION',arms=results,
        source_sets_identical=True,compiler_or_solver_or_runtime_executed=False))
    print(json.dumps(results))


if __name__=='__main__':main()
