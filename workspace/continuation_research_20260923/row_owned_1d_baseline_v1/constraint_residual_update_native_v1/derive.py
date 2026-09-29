"""ABI6 source preview: known residual-update CG, scalar reductions kept separate."""
import ast,difflib,hashlib,json
from pathlib import Path
HERE=Path(__file__).resolve().parent
BASE=HERE.parent
PARENT=BASE/'strict_full_progress_source_v1/candidate-v1'
PARENT_MANIFEST='2ede9d492115489fcdb305f2d231a308eccaf02d67f3a30dae22aa93824a7681'
PARENT_KERNEL='e9cf7f2e6b7104b3036c8a712f63cd06435ab08c698c9cc9f41b4d97756ae63f'
HOST=BASE/'constraint_residual_update_host_v1'
HOST_PINS={'derive.py':'a556ce010de5b479c795ebd5d0c7c90873c1aaa45dd1978718dfddf0c302f22c',
    'adapter.py':'e0a440159affbb2d552ba1dbed1e1ea598ebb078cd40aa288afb745628ec1093',
    'PROTOCOL.md':'e14a224abc570cf65ea4f388d4157c3580469398936ec7c89ba91f3d537407a6'}

def need(ok,label):
    if not ok:raise ValueError(label)
def identity(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def once(text,old,new):need(text.count(old)==1,'Exact source anchor '+old[:100]);return text.replace(old,new,1)
def block(text,start,end):return text[text.index(start):text.index(end,text.index(start))]

DIRECTION='''fn pilot_update_direction() void {
    // Pending rho was reduced from the original r*z before residual recentering.
    const rho: f32 = pilot_live[3];
    if (rho <= 0.0) { pilot_finish(3); return; }
    if (pilot_restart) {
        for (@range(u16, 3)) |j| { pilot_p[j] = pilot_z[j]; }
    } else {
        const beta: f32 = pilot_div(rho, pilot_live[2]);
        pilot_scalars[11] = @bitcast(u32, beta);
        for (@range(u16, 3)) |j| { pilot_p[j] = pilot_add(pilot_z[j], pilot_mul(beta, pilot_p[j])); }
    }
    pilot_live[2] = rho; pilot_scalars[2] = @bitcast(u32, rho);
    // Retain the common arithmetic/error census before entering the H engine.
    pilot_reduce(30, 0.0);
}
'''

PRECONDITION='''    if (s == 4) {
        const c: f32 = pilot_div(total, pilot_live[1]);
        pilot_scalars[9] = @bitcast(u32, c);
        for (@range(u16, 3)) |j| {
            pilot_z[j] = pilot_sub(pilot_z[j], pilot_mul(@bitcast(f32, pilot_input_bits[3 + j]), c));
        }
        // Preserve y-B*c and original r*z association; do not use B*(r-c).
        const local_rho: f32 = pilot_dot(&pilot_r, &pilot_z);
        for (@range(u16, 3)) |j| { pilot_r[j] = pilot_sub(pilot_r[j], c); }
        pilot_reduce(5, local_rho); return true;
    }
    if (s == 5) {
        // Zero may lead to a valid checkpoint; continuation requires positivity.
        if (total < 0.0) { pilot_finish(3); return true; }
        pilot_live[3] = total;
        // Separate scalar SUM, including initial/restart calls whose rr is unused.
        pilot_reduce(13, pilot_dot(&pilot_r, &pilot_r)); return true;
    }
'''

UPDATE='''    if (s == 8) {
        pilot_scalars[8] = @bitcast(u32, total);
        pilot_scalars[9] = @bitcast(u32, total);
        if (total <= 0.0) { pilot_finish(3); return true; }
        // Raw p^T Hp; no Hp projection or duplicate projected curvature SUM.
        const alpha: f32 = pilot_div(pilot_live[2], total);
        pilot_live[3] = alpha; pilot_scalars[10] = @bitcast(u32, alpha);
        for (@range(u16, 3)) |j| {
            pilot_q[j] = pilot_add(pilot_q[j], pilot_mul(alpha, pilot_p[j]));
            pilot_r[j] = pilot_sub(pilot_r[j], pilot_mul(alpha, pilot_v[j]));
        }
        pilot_status[5] += 1;
        qfp_root(4, @as(u16, pilot_status[5]));
        // Pay precondition/recenter before the recursive residual trigger.
        pilot_begin_precondition(false); return true;
    }
    if (s == 13) {
        if (total < 0.0 or pilot_status[5] > PILOT_MAX_UPDATES) { pilot_finish(3); return true; }
        if (pilot_restart) { pilot_update_direction(); return true; }
        const eta: f32 = pilot_div(pilot_sqrt(total), pilot_live[0]);
        pilot_scalars[3] = @bitcast(u32, eta);
        var trigger: u32 = 0;
        if (pilot_status[5] % 16 == 0) { trigger |= 1; }
        if (eta <= PILOT_ONLINE_TOL) { trigger |= 2; }
        if (pilot_status[5] == PILOT_MAX_UPDATES) { trigger |= 4; }
        if (trigger != 0) { pilot_begin_checkpoint(trigger); }
        else { pilot_update_direction(); }
        return true;
    }
'''

def source():
    manifest=(PARENT/'manifest.json').read_bytes();need(identity(manifest)['sha256']==PARENT_MANIFEST,'Frozen strict source manifest')
    raw=(PARENT/'source/kernel.csl').read_bytes();need(identity(raw)['sha256']==PARENT_KERNEL,'Frozen strict kernel')
    for name,pin in HOST_PINS.items():need(identity((HOST/name).read_bytes())['sha256']==pin,'Fixed known-method host formulation '+name)
    old=raw.decode();new=old
    new=once(new,'// Selective ABI5 full P2 source preview: naive Hp and Neumaier Hq, at most 200 updates and 400 H products.',
        '// ABI6 known residual-update CG: naive Hp, Neumaier Hq, P2 checkpoints, at most 200 updates and 400 H products.')
    new=once(new,'var pilot_live = @zeros([4]f32); // den,d,rho,alpha',
        'var pilot_live = @zeros([4]f32); // den,d,current rho,alpha then pending rho')
    new=once(new,'fn pilot_b_times_r() void {',DIRECTION+'fn pilot_b_times_r() void {')
    new=once(new,block(old,'    if (s == 4) {','    if (s == 30) {'),PRECONDITION)
    new=once(new,block(old,'    if (s == 8) {','    if (s == 20 or s == 21) {'),UPDATE)
    new=once(new,'pilot_status[23] = 5;','pilot_status[23] = 6;')
    new=once(new,'qfp_root(1, 5);','qfp_root(1, 6);')
    # The H engine, arithmetic primitives, checkpoint, terminal and collective ABI stay exact.
    need(block(old,'const IDLE:', '// One external start;')==block(new,'const IDLE:', '// One external start;'),'Unchanged complete H/gather engine')
    for start,end in [('noinline fn pilot_reduce(', 'fn pilot_update_direction('),
        ('fn pilot_begin_checkpoint(', 'fn pilot_before_root_broadcast()'),
        ('    if (s == 20 or s == 21) {','fn pilot_start()')]:
        if start.startswith('noinline'):
            need(block(old,start,'fn pilot_b_times_r()')==block(new,start,end),'Unchanged pilot SUM/terminal operations')
        else:need(block(old,start,end)==block(new,start,end),'Unchanged source region '+start)
    return new.encode()

def preview():
    target=HERE/'review-v1';need(not target.exists(),'Exclusive source preview')
    raw=source();target.mkdir();(target/'source').mkdir()
    with (target/'source/kernel.csl').open('xb') as f:f.write(raw)
    support=['layout.csl','third_party/cerebras_allreduce/pe.csl','third_party/cerebras_allreduce/layout.csl']
    for name in support:
        p=target/'source'/name;p.parent.mkdir(parents=True,exist_ok=True)
        with p.open('xb') as f:f.write((PARENT/'source'/name).read_bytes())
    diff=''.join(difflib.unified_diff((PARENT/'source/kernel.csl').read_text().splitlines(True),raw.decode().splitlines(True),fromfile='strict-ABI5/kernel.csl',tofile='residual-update-ABI6/kernel.csl'))
    with (target/'changes.diff').open('x',encoding='utf8') as f:f.write(diff)
    result=dict(schema='row-owned1d-residual-update-ABI6-source-preview-v1',status='SOURCE_PREVIEW_ONLY',
        parent_manifest_sha256=PARENT_MANIFEST,parent_kernel_sha256=PARENT_KERNEL,kernel=identity(raw),
        abi_version=6,additional_declared_vector_bytes=0,H_engine_and_matrix_sources_unchanged=True,
        full_candidate_generated=False,compiler_invocations=0,runtime_sessions=0,native_correctness_proven=False,
        checkpoint_policy='P2,period16,online5e-7,offline1e-6,neutrality2^-24',
        reduction_abi='Separate scalar value+census+error SUM, exactly3 lanes',
        normal_ledger=dict(H='K+C',pilot_SUM='5*K+12*C+5',divisions_min='4*K+5*C+2',divisions_max='4*K+6*C+2',sqrt='1+K+C'))
    with (target/'manifest.json').open('x') as f:json.dump(result,f,indent=2)
    print(json.dumps(result,indent=2))
if __name__=='__main__':preview()
