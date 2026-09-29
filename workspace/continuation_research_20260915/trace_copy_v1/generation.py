"""Two capture-helper body replacements on the measured ordinary-only source."""
import argparse,hashlib,importlib.util,json,re,sys
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
WORKSPACE=HERE.parents[1]
PARENT=HERE.parent/'ordinary_specialization_v1'
RESIDENT=WORKSPACE/'continuation_research_20260914/resident_pcg_v1'
PARENT_GENERATOR_SHA='278706e6d18999241ff8c7516b83bc26bf9a7c611291297a090c75e9335a3e2b'
PARENT_KERNEL_SHA='b048ee0a6b15eaf7e29b1f08919945f9de84ecf60618ea6cd2194ce7bdb7f1b7'
PARENT_FRAGMENT_SHA='8491c90caad0d19140d776a5c5f15979c8431d476b5f1c22c8de7fec67e677e6'
PARENT_RECEIPT='994093e645a79982b3e07d2fb36e9e6e8ec95d6b99cfb5fe7e012cfd846b2dd6'
BEFORE=b'''fn pilot_capture_u(base: u16, offset: u16, a: [*]u32, size: u16) void {
    for (@range(u16, size)) |j| { pilot_h_trace[base + offset + j] = a[j]; }
}
fn pilot_capture_f(base: u16, offset: u16, a: [*]f32, size: u16) void {
    for (@range(u16, size)) |j| { pilot_h_trace[base + offset + j] = @bitcast(u32, a[j]); }
}
'''
AFTER=b'''fn pilot_capture_u(base: u16, offset: u16, a: [*]u32, size: u16) void {
    const dst = @get_dsd(mem1d_dsd, .{ .base_address = &pilot_h_trace, .offset = @as(i16, base + offset), .extent = size });
    const src = @get_dsd(mem1d_dsd, .{ .base_address = a, .extent = size });
    @load_to_dsr(pilot_dst, dst);
    @load_to_dsr(pilot_src1, src);
    @mov32(pilot_dst, pilot_src1);
}
fn pilot_capture_f(base: u16, offset: u16, a: [*]f32, size: u16) void {
    const dst = @get_dsd(mem1d_dsd, .{ .base_address = &pilot_h_trace, .offset = @as(i16, base + offset), .extent = size });
    const src = @get_dsd(mem1d_dsd, .{ .base_address = a, .extent = size });
    @load_to_dsr(pilot_dst, dst);
    @load_to_dsr(pilot_src1, src);
    @mov32(pilot_dst, pilot_src1);
}
'''
def need(ok,message):
    if not ok:raise ValueError(message)
def identity(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def parent():
    path=PARENT/'generation.py'
    need(identity(path.read_bytes())['sha256']==PARENT_GENERATOR_SHA,'Exact ordinary generator')
    spec=importlib.util.spec_from_file_location('trace_parent',path)
    g=importlib.util.module_from_spec(spec);spec.loader.exec_module(g);return g
def transform(raw,sha):
    need(identity(raw)['sha256']==sha and raw.count(BEFORE)==1,'Exact single parent capture block')
    new=raw.replace(BEFORE,AFTER,1);need(reverse(new,sha)==raw,'Reversible capture replacement');return new
def reverse(raw,sha=PARENT_KERNEL_SHA):
    need(raw.count(AFTER)==1,'Exactly one bulk-copy block')
    old=raw.replace(AFTER,BEFORE,1)
    need(identity(old)['sha256']==sha,'Restores exact ordinary source');return old
def plan():
    g=parent();p=g.validate_candidate(PARENT/'candidate-v1')
    files=g.source_tree(PARENT/'candidate-v1/source')
    new=dict(files);new['kernel.csl']=transform(files['kernel.csl'],PARENT_KERNEL_SHA)
    fragment=transform((PARENT/'candidate-v1/pilot_math.csl').read_bytes(),PARENT_FRAGMENT_SHA)
    need(new['kernel.csl'].count(fragment.rstrip())==1,'Exact new math fragment embedded once')
    check=g.parent_module().helpers()['capture_audit']
    abi=check.audit_source_abi(new['kernel.csl'].decode(),new['hypersparse_spmv/pe.csl'].decode())
    need(abi==p['source_audits']['actual_source_abi'],'Actual named ABI unchanged')
    receipt=(PARENT/'compile-v2/retrieved/retrieval-manifest.json').read_bytes()
    need(identity(receipt)['sha256']==PARENT_RECEIPT,'Measured source receipt')
    inventory=json.loads(receipt)['files']
    need(all(inventory['pilot/source/'+n]==identity(v) for n,v in files.items()),'Every parent source receipt-bound')
    m=dict(schema='resident-pcg-trace-bulk-copy-source-v1',status='PASS_TRACE_COPY_SOURCE_ONLY_NOT_COMPILED',
        source_files={n:identity(v) for n,v in new.items()},parent_source_files={n:identity(v) for n,v in files.items()},
        parent_kernel=identity(files['kernel.csl']),output_kernel=identity(new['kernel.csl']),
        parent_fragment=identity((PARENT/'candidate-v1/pilot_math.csl').read_bytes()),output_fragment=identity(fragment),
        lineage=dict(ordinary_compile_receipt=identity(receipt),ordinary_source_manifest=identity((PARENT/'candidate-v1/manifest.json').read_bytes())),
        selected_owners=[0,41,519,999],width=40,height=25,assignments=1000,stub_assignments=996,
        supported_modes=[0],mode1_supported=False,changed_files=['kernel.csl'],
        change=dict(helper_bodies=['pilot_capture_u','pilot_capture_f'],calls_unchanged=20,words_per_epoch=105,
                    source_mode='synchronous_mem1d_mov32',dest_dsr=2,src1_dsr=3,no_new_dsr_ids=True),
        assertions={n:True for n in ('reverse_restores_parent','only_kernel_source_changed','all_matrix_and_native_sources_unchanged',
            'capture_call_order_offsets_lengths_unchanged','all_diagnostics_and_arithmetic_preserved','no_async_copy','actual_source_abi_unchanged')},
        actual_source_abi=abi,compiler_invocations=0,runtime_sessions=0,network_connections=0,
        stub_grid_must_never_run=True,linked_fit_proven=False,numerical_correctness_proven=False,
        dynamic_stack_proven=False,timing_values_expected_identical=False)
    extra={'pilot_math.csl':fragment,'provenance/ordinary-retrieval-manifest.json':receipt,
           'provenance/ordinary-source-manifest.json':(PARENT/'candidate-v1/manifest.json').read_bytes()}
    return m,new,extra
def generate(output):
    output=Path(output);need(not output.exists() and not output.is_symlink(),'Fresh output only')
    m,files,extra=plan();writes={'source/'+n:v for n,v in files.items()};writes.update(extra)
    writes['manifest.json']=json.dumps(m,indent=2).encode()
    output.mkdir(parents=True,exist_ok=False)
    for name,raw in writes.items():
        p=output/name;p.parent.mkdir(parents=True,exist_ok=True)
        with p.open('xb') as f:f.write(raw)
    need(parent().source_tree(output)==writes,'Closed re-read full candidate')
    return m
if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,default=HERE/'candidate-v1')
    a=parser.parse_args();m=generate(a.output)
    print(json.dumps({k:m[k] for k in ('status','output_kernel','output_fragment','change')},indent=2))
