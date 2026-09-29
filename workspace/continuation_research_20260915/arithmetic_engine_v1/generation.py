"""One shared checked scalar engine; exact measured ordinary parent only."""
import argparse,hashlib,importlib.util,json,re,sys,textwrap
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
PARENT=HERE.parent/'ordinary_specialization_v1'
PARENT_KERNEL_SHA='b048ee0a6b15eaf7e29b1f08919945f9de84ecf60618ea6cd2194ce7bdb7f1b7'
PARENT_FRAGMENT_SHA='8491c90caad0d19140d776a5c5f15979c8431d476b5f1c22c8de7fec67e677e6'
PARENT_RECEIPT='994093e645a79982b3e07d2fb36e9e6e8ec95d6b99cfb5fe7e012cfd846b2dd6'
AFTER=b'''noinline fn pilot_binary(op: u16, a: f32, b: f32) f32 {
    if (op == 0) {
        pilot_aa[0] = a; pilot_ab[0] = b;
        @load_to_dsr(pilot_dst, pilot_cd);
        @load_to_dsr(pilot_src0, pilot_ad);
        @load_to_dsr(pilot_src1, pilot_bd);
        @fadds(pilot_dst, pilot_src0, pilot_src1);
    } else if (op == 1) {
        var aa: f32 = a;
        pilot_ab[0] = b;
        @load_to_dsr(pilot_dst, pilot_cd);
        @load_to_dsr(pilot_src1, pilot_bd);
        @fmuls(pilot_dst, aa, pilot_src1);
    } else if (op == 2) {
        if (pilot_divs >= 19 or !pilot_regular(a) or !pilot_regular(b) or b == 0.0) {
            pilot_error(); return 0.0;
        }
        pilot_aa[0] = a; pilot_ab[0] = b;
        pilot_ac[0] = pilot_aa[0] / pilot_ab[0];
    } else { pilot_error(); return 0.0; }
    const out: f32 = pilot_inspect(pilot_ac[0]);
    if (op == 2) {
        pilot_scalars[24 + pilot_divs] = @bitcast(u32, out);
        pilot_status[9] |= @as(u32, 1) << pilot_divs;
        pilot_divs += 1;
    }
    return out;
}
fn pilot_add(a: f32, b: f32) f32 { return pilot_binary(0, a, b); }
fn pilot_sub(a: f32, b: f32) f32 { return pilot_add(a, pilot_neg(b)); }
fn pilot_mul(a: f32, b: f32) f32 { return pilot_binary(1, a, b); }
fn pilot_div(a: f32, b: f32) f32 { return pilot_binary(2, a, b); }
'''

def need(ok,message):
    if not ok:raise ValueError(message)
def identity(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def parent():
    path=PARENT/'generation.py'
    need(identity(path.read_bytes())['sha256']=='278706e6d18999241ff8c7516b83bc26bf9a7c611291297a090c75e9335a3e2b','Pinned ordinary generator')
    spec=importlib.util.spec_from_file_location('engine_ordinary_parent',path)
    g=importlib.util.module_from_spec(spec);spec.loader.exec_module(g);return g
def parent_block():
    raw=(PARENT/'candidate-v1/source/kernel.csl').read_bytes()
    need(identity(raw)['sha256']==PARENT_KERNEL_SHA,'Exact measured ordinary kernel')
    start=raw.index(b'fn pilot_add(');end=raw.index(b'fn pilot_sqrt(')
    return raw[start:end]
BEFORE=parent_block()
def transform(raw,sha):
    need(identity(raw)['sha256']==sha and raw.count(BEFORE)==1,'Pinned one-block parent')
    value=raw.replace(BEFORE,AFTER,1)
    need(reverse(value,sha)==raw,'Exact reversible shared-engine transformation')
    semantic_proof(BEFORE,AFTER)
    return value
def reverse(raw,sha=PARENT_KERNEL_SHA):
    need(raw.count(AFTER)==1,'Exactly one reviewed shared engine')
    value=raw.replace(AFTER,BEFORE,1)
    need(identity(value)['sha256']==sha,'Exact measured parent restored');return value
def block(text,anchor,start=0):
    begin=text.index('{',text.index(anchor,start));depth=1;end=begin+1
    while depth:
        if text[end]=='{':depth+=1
        elif text[end]=='}':depth-=1
        end+=1
    return text[begin+1:end-1],end
def norm(text):return re.sub(r'\s+','',text)
def semantic_proof(before,after):
    old,new=before.decode(),after.decode()
    engine,_=block(new,'fn pilot_binary(')
    for code,name in ((0,'pilot_add'),(1,'pilot_mul')):
        original,_=block(old,'fn '+name+'(')
        body,_=block(engine,'if (op == '+str(code)+')')
        prefix=original.rsplit('return pilot_inspect(pilot_ac[0]);',1)
        need(len(prefix)==2 and not prefix[1].strip(),'Exact checked arithmetic return')
        need(norm(prefix[0])==norm(body),'Same '+name+' scratch writes, DSR loads and arithmetic order')
    division,_=block(old,'fn pilot_div(')
    prefix,tail=division.split('const out: f32 = pilot_inspect(pilot_ac[0]);',1)
    body,end=block(engine,'if (op == 2)')
    need(norm(prefix)==norm(body),'Same division guard and arithmetic, including early return')
    logging,_=block(engine,'if (op == 2)',end)
    need(norm(tail)==norm(logging+'return out;'),'Same division capture/counter order')
    need(engine.count('pilot_inspect(pilot_ac[0])')==1,'One shared post-operation inspect')
    for code,name in ((0,'pilot_add'),(1,'pilot_mul'),(2,'pilot_div')):
        wrapper,_=block(new,'fn '+name+'(')
        need(norm(wrapper)==norm('return pilot_binary('+str(code)+', a, b);'),'Literal private opcode '+name)
    need(norm(block(old,'fn pilot_sub(')[0])==norm(block(new,'fn pilot_sub(')[0]),'Subtraction/negation order unchanged')
    need(new.count('pilot_binary(')==4 and '@fadds(' in new and '@fmuls(' in new,'Only three literal callers')
    need('@fmac' not in new and '.async' not in new,'No fused or asynchronous arithmetic')
    return dict(copied_operation_bodies=True,shared_single_inspect=True,division_early_return_and_logging_unchanged=True,
        only_literal_opcodes=[0,1,2],no_fused_arithmetic=True,no_async_operations=True,
        compiled_numerical_equivalence_proven=False,dynamic_call_stack_proven=False)
def plan():
    g=parent();p=g.validate_candidate(PARENT/'candidate-v1')
    files=g.source_tree(PARENT/'candidate-v1/source');new=dict(files)
    new['kernel.csl']=transform(files['kernel.csl'],PARENT_KERNEL_SHA)
    fragment=transform((PARENT/'candidate-v1/pilot_math.csl').read_bytes(),PARENT_FRAGMENT_SHA)
    need(new['kernel.csl'].count(fragment.rstrip())==1,'One complete math fragment')
    abi=g.parent_module().helpers()['capture_audit'].audit_source_abi(new['kernel.csl'].decode(),new['hypersparse_spmv/pe.csl'].decode())
    need(abi==p['source_audits']['actual_source_abi'],'Exact named ABI preserved')
    receipt=(PARENT/'compile-v2/retrieved/retrieval-manifest.json').read_bytes()
    need(identity(receipt)['sha256']==PARENT_RECEIPT,'Measured ordinary receipt')
    inventory=json.loads(receipt)['files']
    need(all(inventory['pilot/source/'+n]==identity(v) for n,v in files.items()),'All parent source bytes receipt-bound')
    m=dict(schema='resident-pcg-shared-arithmetic-source-v1',status='PASS_SHARED_ARITHMETIC_SOURCE_ONLY_NOT_COMPILED',
        source_files={n:identity(v) for n,v in new.items()},parent_source_files={n:identity(v) for n,v in files.items()},
        parent_kernel=identity(files['kernel.csl']),output_kernel=identity(new['kernel.csl']),
        parent_fragment=identity((PARENT/'candidate-v1/pilot_math.csl').read_bytes()),output_fragment=identity(fragment),
        lineage=dict(ordinary_compile_receipt=identity(receipt)),
        selected_owners=[0,41,519,999],width=40,height=25,assignments=1000,stub_assignments=996,
        supported_modes=[0],mode1_supported=False,changed_files=['kernel.csl'],
        assertions={n:True for n in ('reverse_restores_parent','only_kernel_source_changed','all_matrix_and_native_sources_unchanged',
            'all_diagnostics_and_arithmetic_preserved','no_async_arithmetic','actual_source_abi_unchanged')},
        semantic_proof=semantic_proof(BEFORE,AFTER),actual_source_abi=abi,
        compiler_invocations=0,runtime_sessions=0,network_connections=0,stub_grid_must_never_run=True,
        linked_fit_proven=False,numerical_correctness_proven=False,dynamic_stack_proven=False)
    extra={'pilot_math.csl':fragment,'provenance/ordinary-retrieval-manifest.json':receipt}
    return m,new,extra
def generate(output):
    output=Path(output);need(not output.exists() and not output.is_symlink(),'Fresh output')
    m,files,extra=plan();writes={'source/'+n:v for n,v in files.items()};writes.update(extra)
    writes['manifest.json']=json.dumps(m,indent=2).encode();output.mkdir(parents=True,exist_ok=False)
    for name,raw in writes.items():
        p=output/name;p.parent.mkdir(parents=True,exist_ok=True)
        with p.open('xb') as f:f.write(raw)
    need(parent().source_tree(output)==writes,'Closed exact reread');return m
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,default=HERE/'candidate-v1')
    m=generate(p.parse_args().output)
    print(json.dumps({k:m[k] for k in ('status','output_kernel','output_fragment','semantic_proof')},indent=2))
