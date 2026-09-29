"""Local-only frozen ABI30 + additive ABI31 factor qualification source builder."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
PARENT=ROOT/'continuation_research_20260928/selective_accumulation_v1/candidate-selective-v1'
DESIGN=ROOT/'fsai_native_transport_design_20260929_v1'
FACTOR=ROOT/'fsai_cho_feasibility_20260929_v1/evidence-v1/r0/fixed-cold/frame-0/factor.npz'
OUT=HERE/'candidate-v1'
EXPORTS={
    'fsai_status':('u32',24),'fsai_config':('u32',4),'fsai_input':('u32',3),
    'fsai_middle':('u32',3),'fsai_w':('u32',3),'fsai_y':('u32',3),
    'fsai_cache':('u32',105),'fsai_tx':('u32',5),'fsai_rx':('u32',5),
    'fsai_seen':('u32',2),'fsai_expected':('u32',4),'fsai_roles':('u16',21),
    'fsai_counts':('u16',21),'fsai_phase_log':('u16',252),'fsai_witness':('u32',18),
    'fsai_g_bits':('u32',None),'fsai_g_cols':('u16',None),'fsai_g_ptr':('u16',4),
    'fsai_gt_bits':('u32',None),'fsai_gt_cols':('u16',None),'fsai_gt_ptr':('u16',4)}
ENTRIES=('factor_packet','factor_setup','factor_apply')

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def ident(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def save(path,raw):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('xb') as f:f.write(raw if isinstance(raw,bytes) else raw.encode())
def jsonsave(path,value):save(path,json.dumps(value,indent=2)+'\n')
def once(text,old,new,count=1):
    assert text.count(old)==count, old[:90]
    return text.replace(old,new,count)
def array(kind,values):
    return f'[{len(values)}]{kind}'+'{'+','.join(str(int(x)) for x in values)+'}'

def main():
    assert datetime.now(timezone.utc)<datetime.fromisoformat('2026-09-29T21:42:57+00:00')
    raw=(PARENT/'manifest.json').read_bytes()
    assert ident(raw)['sha256']=='fbdc3a3cccf67fbbc19196d3992386eb51b8fbad73efb9591d2f80133da93d18'
    parent=json.loads(raw); original={p.relative_to(PARENT/'source').as_posix():p.read_bytes()
        for p in (PARENT/'source').rglob('*') if p.is_file()}
    assert {k:ident(v) for k,v in original.items()}==parent['sources'] and len(original)==44
    bindings=json.loads((DESIGN/'SHA256_MANIFEST.json').read_bytes())
    for rel,pin in bindings['files'].items(): assert ident((DESIGN/rel).read_bytes())==pin,rel
    schedules=json.loads((DESIGN/'SCHEDULES.json').read_bytes())['variants']['endpoint']
    assert len(schedules['G_phases'])==21
    assert sha(FACTOR)=='701ada4f4c3cf123571f13a696011c707656cef849e2a960f420eeb7e907db6a'
    assert FACTOR.stat().st_size<2*1024*1024
    with np.load(FACTOR,allow_pickle=False) as z:
        data=z['G_data'].copy(); cols=z['G_indices'].copy(); ptr=z['G_indptr'].copy()
        assert np.array_equal(z['permutation'],np.arange(105)) and np.array_equal(z['inverse'],np.arange(105))
    assert data.dtype==np.float32 and data.size==1284 and np.isfinite(data).all()
    assert len(ptr)==106 and int(ptr[-1])==len(data)
    grows=[]; trows=[[] for _ in range(105)]
    bits=data.view(np.uint32)
    for row in range(105):
        entries=[(int(cols[k]),int(bits[k])) for k in range(int(ptr[row]),int(ptr[row+1]))]
        assert entries and [x[0] for x in entries]==sorted(set(x[0] for x in entries))
        assert all(0<=c<=row for c,b in entries)
        grows.append(entries)
        for col,bit in entries:trows[col].append((row,bit))
    assert sum(map(len,trows))==1284
    candidate=dict(original); factor_payload=[]; layout_rows=[]
    for owner in range(35):
        fields={}; expected=[]
        for kind,rows in (('g',grows),('gt',trows)):
            local=rows[owner*3:owner*3+3]; indices=[]; values=[]; pointers=[0]
            demands={owner}
            for row in local:
                for col,bit in row:indices.append(col);values.append(bit);demands.add(col//3)
                pointers.append(len(indices))
            fields[kind+'_bits']=values;fields[kind+'_cols']=indices;fields[kind+'_ptr']=pointers
            mask=sum(1<<source for source in demands)
            expected.extend([mask&0xffffffff,mask>>32])
        text='// Exact stored CHO factor bits and canonical local CSR; no factor construction.\n'
        text+=f'const G_NNZ: u16 = {len(fields["g_bits"])};\nconst GT_NNZ: u16 = {len(fields["gt_bits"])};\n'
        for name,values in fields.items():text+='const '+name+' = '+array('u32' if name.endswith('bits') else 'u16',values)+';\n'
        candidate[f'factor/pe_{owner:04d}.csl']=text.encode()
        factor_payload.append(dict(owner=owner,**fields,expected_masks=expected,
            exact_CSR_bytes=6*(len(fields['g_bits'])+len(fields['gt_bits']))+16))
        roles=schedules['per_owner_G_role_peer_u16'][owner]
        layout_rows.append('    '+('if (owner == '+str(owner)+') { ' if owner<34 else '')+
            'return .{ .roles = '+array('u16',roles)+', .counts = '+array('u16',schedules['phase_expected_pairs_u16'])+
            ', .expected = '+array('u32',expected)+' };'+(' }' if owner<34 else ''))
    layout_module='''// Layout-time ONLY. Pass one owner row; never import in PE runtime code.
const Params = struct { roles: [21]u16, counts: [21]u16, expected: [4]u32, };
fn get_params(px: u16, py: u16) Params {
    @comptime_assert(px < 5 and py < 7);
    const owner: u16 = 5*py+px;
'''+ '\n'.join(layout_rows)+'\n}\n'
    candidate['factor_schedule_layout.csl']=layout_module.encode()
    kernel=original['kernel.csl'].decode().replace('\r\n','\n')
    insert=(HERE/'factor_engine.inc.csl').read_text(encoding='utf-8')
    kernel=once(kernel,'// ROW-TRANSPOSE-FUNCTIONS-BEGIN',
        '// FSAI-QUALIFICATION-BEGIN\n'+insert+'\n// FSAI-QUALIFICATION-END\n\n// ROW-TRANSPOSE-FUNCTIONS-BEGIN')
    kernel=once(kernel,'fn external_completion() bool {','fn external_completion() bool {\n    if (fsai_external_completion()) { return true; }')
    kernel=once(kernel,'fn barrier_done() void {','fn barrier_done() void {\n    if (fsai_barrier_done()) { return; }')
    kernel=once(kernel,'fn before_root_broadcast() void {','fn before_root_broadcast() void {\n    if (fsai_status[0] == 1 or fsai_status[0] == 3 or fsai_status[0] == 4) { return; }')
    kernel=once(kernel,'fn start() void {','fn start() void {\n    if (fsai_status[0] != 0) { record_wrapper_error(); return; }')
    kernel=once(kernel,'pilot_status[23] = 30','pilot_status[23] = 31')
    kernel=once(kernel,'qfp_root(1, 30)','qfp_root(1, 31)')
    kernel=once(kernel,'bridge_status[14] = 30','bridge_status[14] = 31')
    kernel=once(kernel,'ABI30 common-scaffold CHO105 accumulation-policy candidate.',
        'ABI31 additive factor qualification; original Jacobi solver retained, NOT FSAI-PCG.')
    for name,(kind,count) in EXPORTS.items():kernel+=f'\nvar export_{name}: [*]{kind} = &{name};\n'
    kernel+='\ncomptime {\n'+''.join(f'    @export_symbol(export_{name}, "{name}");\n' for name in EXPORTS)
    kernel+=''.join(f'    @export_symbol({name});\n' for name in ENTRIES)+'}\n'
    candidate['kernel.csl']=kernel.encode()
    layout=original['layout.csl'].decode().replace('\r\n','\n')
    layout=once(layout,'const owners = @import_module("ownership_layout.csl");',
        'const owners = @import_module("ownership_layout.csl");\nconst factors = @import_module("factor_schedule_layout.csl");')
    for owner in range(35):
        anchor=f'.initialization_module = "matrix/pe_{owner:04d}.csl",'
        layout=once(layout,anchor,anchor+f'\n            .factor_initialization_module = "factor/pe_{owner:04d}.csl",\n            .factor_schedule = factors.get_params(pcol_id, prow_id),')
    exports=''.join(f'    @export_name("{name}", [*]{kind}, true);\n' for name,(kind,count) in EXPORTS.items())
    exports+=''.join(f'    @export_name("{name}", fn()void);\n' for name in ENTRIES)
    layout=once(layout,'    @export_name("start", fn()void);','    @export_name("start", fn()void);\n'+exports)
    candidate['layout.csl']=layout.encode()
    assert candidate['hypersparse_spmv/pe.csl']==original['hypersparse_spmv/pe.csl']
    assert candidate['third_party/cerebras_allreduce/pe.csl']==original['third_party/cerebras_allreduce/pe.csl']
    assert len(candidate)==80 and sum(map(len,candidate.values()))<2*1024*1024
    OUT.mkdir()
    for name,value in candidate.items():save(OUT/'source'/name,value)
    jsonsave(OUT/'FACTOR_PAYLOAD.json',dict(factor_sha256=sha(FACTOR),owners=factor_payload))
    jsonsave(OUT/'ABI.json',dict(ABI=31,entries=list(ENTRIES),exports=EXPORTS,
        product_cap=4,full_solver_factor_integration=False,old_H_and_Jacobi_solver_retained=True,
        source_only_no_compile_or_runtime=True,extra_declared_data_over_E3a=28,
        maximum_new_declared_data_bytes=max(r['exact_CSR_bytes'] for r in factor_payload)+1332,
        arithmetic='Canonical CSR +0, explicit separate f32 multiply/add; normal/zero only, subnormal/nonfinite fail',
        compatibility='No factor-construction/solver run; native numerical compatibility awaits separate Q2'))
    manifest=dict(schema='fsai-cho-qualification-source-v1',abi=31,arm='sdk',policy_id=1,
        compiler_params=parent['compiler_params'],parent_manifest_sha256=ident(raw)['sha256'],
        sources={k:ident(v) for k,v in sorted(candidate.items())},factor_sha256=sha(FACTOR),
        schedule_sha256=sha(DESIGN/'SCHEDULES.json'),generator_sha256=sha(Path(__file__)),
        engine_sha256=sha(HERE/'factor_engine.inc.csl'),created_utc=datetime.now(timezone.utc).isoformat(),
        no_numerical_run=True,no_compiler_run=True,no_runtime_session=True)
    jsonsave(OUT/'manifest.json',manifest)
    print(json.dumps(dict(status='SOURCE_ONLY_ABI31_PREPARED',source_files=len(candidate),
        unchanged_parent_files=sum(candidate[k]==v for k,v in original.items()),
        maximum_new_declared_data_bytes=max(r['exact_CSR_bytes'] for r in factor_payload)+1332)))

if __name__=='__main__':main()
