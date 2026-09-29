"""Reversible source derivation for a separately declared static-plan contract."""
import argparse,difflib,hashlib,json
from pathlib import Path
HERE=Path(__file__).resolve().parent
PARENT=HERE.parent/'operator_source_v1/natural_arithmetic_preview_v1/candidate-v1'
PINS={'dense':'4a88750646916e07756b5fc5cee586e79716b808fb0f21a849ff20730504abc1',
      'sparse':'a79d5b76cf7522c59eb7943e49d2c600e97a00a7a06aa4fdf87c8af85d222ba0'}
def need(ok,message):
    if not ok:raise ValueError(message)
def ident(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def function(source,name):
    start=source.index('fn '+name+'(');at=source.index('{',start);depth=1;end=at+1
    while depth:depth+=(source[end]=='{')-(source[end]=='}');end+=1
    return source[start:end]
def write(path,raw):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('xb') as f:f.write(raw)
RANGE_HELPERS='''fn range_available(start: u16, count: u16) bool {
    if (count == 0 or start >= VECTOR_SIZE) { return false; }
    if (count > VECTOR_SIZE - start) { return false; }
    var at: u16 = start; var remaining: u16 = count;
    while (remaining != 0) {
        const offset: u16 = at % 32; const room: u16 = 32 - offset;
        const take: u16 = if (remaining < room) remaining else room;
        const mask: u32 = if (take == 32) @as(u32, 0xffffffff) else ((@as(u32, 1) << @as(u32, take)) - 1) << @as(u32, offset);
        if ((valid_bits[at / 32] & mask) != 0) { return false; }
        at += take; remaining -= take;
    }
    return true;
}
fn mark_range(start: u16, count: u16) void {
    var at: u16 = start; var remaining: u16 = count;
    while (remaining != 0) {
        const offset: u16 = at % 32; const room: u16 = 32 - offset;
        const take: u16 = if (remaining < room) remaining else room;
        const mask: u32 = if (take == 32) @as(u32, 0xffffffff) else ((@as(u32, 1) << @as(u32, take)) - 1) << @as(u32, offset);
        valid_bits[at / 32] |= mask;
        at += take; remaining -= take;
    }
}
'''
CHEAP_MATRIX='''fn validate_matrix() void {
    // Full immutable CSR proof is required by the host all-owner admission.
    if (owner_tag[0] != @as(u32, OWNER) or csr_rowptr[0] != 0 or csr_rowptr[3] > @as(u32, CAP)) { error(); }
}'''
CHEAP_TRANSPORT='''fn transport_setup() void {
    // Full immutable plan proof is required by the host all-owner admission.
    if (rank_prefix[0] != 0 or rank_prefix[25] != VECTOR_SIZE or
        descriptor_offsets[0] != 0 or descriptor_offsets[53] > descriptor_capacity) { error(); }
}'''
STORE_BEFORE='''        if (is_store) {
            var j: u16 = 0;
            while (j < count) : (j += 1) {
                const slot: u16 = dest + j;
                if (slot >= VECTOR_SIZE or (valid_bits[slot / 32] & bit(slot)) != 0) { error(); return copied; }
                if (!regular(@bitcast(f32, source[source_base + src + j]))) { error(); return copied; }
            }
        }'''
STORE_AFTER='''        if (is_store) {
            var j: u16 = 0; while (j < count) : (j += 1) {
                const slot: u16 = dest + j; valid_bits[slot / 32] |= bit(slot); status[28] += 1;
            }
        }'''
NEW_BEFORE='''        if (is_store) {
            if (destination_base != 0 or destination_words != VECTOR_SIZE or !range_available(dest, count)) { error(); return copied; }
        }'''
NEW_AFTER='''        if (is_store) {
            mark_range(dest, count); status[28] += @as(u32, count);
        }'''
def transform(original,arm):
    source=original; changes=[]
    def replace(old,new):
        nonlocal source
        need(source.count(old)==1,'Unique transformation anchor');source=source.replace(old,new,1)
        changes.append(dict(old=old,new=new))
    replace(function(source,'validate_matrix'),CHEAP_MATRIX)
    if arm=='sparse':
        replace(function(source,'transport_setup'),CHEAP_TRANSPORT)
        group=function(source,'copy_group')
        need(group.count(STORE_BEFORE)==1 and group.count(STORE_AFTER)==1,'Exact old per-word loops')
        new=group.replace(STORE_BEFORE,NEW_BEFORE,1).replace(STORE_AFTER,NEW_AFTER,1)
        replace(group,RANGE_HELPERS+new)
    restored=source
    for change in reversed(changes):
        need(restored.count(change['new'])==1,'Unique inverse anchor')
        restored=restored.replace(change['new'],change['old'],1)
    need(restored==original,'Exact reversible diff')
    for name in ('fp_add','fp_mul','fp_sub','checked','regular','complete_rows','transport_finish','transport_reset','start'):
        need(function(source,name)==function(original,name),'Unchanged numerical/dynamic function '+name)
    return source,changes
def main(output):
    out=Path(output).resolve();need(out.parent==HERE and not out.exists(),'Fresh direct candidate');out.mkdir()
    rows=[]
    for arm in ('dense','sparse'):
        base=PARENT/arm;raw=(base/'manifest.json').read_bytes();need(ident(raw)['sha256']==PINS[arm],'Frozen parent '+arm)
        manifest=json.loads(raw);target=out/arm
        for name,pin in list(manifest['sources'].items()):
            original=(base/'source'/name).read_bytes();need(ident(original)==pin,'Every parent source '+name)
            generated=original
            if name=='kernel.csl':
                text,changes=transform(original.decode(),arm);generated=text.encode()
                write(target/'transformation.json',(json.dumps(changes,indent=2)+'\n').encode())
                diff=''.join(difflib.unified_diff(original.decode().splitlines(True),text.splitlines(True),fromfile='checked/kernel.csl',tofile='prevalidated/kernel.csl'))
                write(target/'kernel.diff',diff.encode())
            write(target/'source'/name,generated);manifest['sources'][name]=ident(generated)
        manifest['parent_manifest']=ident(raw)
        manifest['execution_policy']='prevalidated-immutable-static-plan-range-validity-v1'
        manifest['fault_model']='Authenticated immutable metadata; arbitrary post-admission static-memory corruption excluded; dynamic output acceptance unchanged'
        manifest['policy_plan']=ident((HERE/'PLAN.md').read_bytes())
        manifest['native_qualified']=False
        write(target/'manifest.json',(json.dumps(manifest,indent=2,sort_keys=True)+'\n').encode())
        rows.append(dict(arm=arm,manifest=ident((target/'manifest.json').read_bytes()),kernel=manifest['sources']['kernel.csl']))
    result=dict(status='SOURCE_ONLY_PREVALIDATED_EXECUTOR_PAIR',variants=rows,compiled=False,native_qualified=False,
        numerical_acceptance_relaxed=False,debug_fault_model_unchanged=False,speed_claimed=False,derive_source=ident(Path(__file__).read_bytes()))
    write(out/'result.json',(json.dumps(result,indent=2)+'\n').encode());print(json.dumps(result,indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);main(p.parse_args().output)
