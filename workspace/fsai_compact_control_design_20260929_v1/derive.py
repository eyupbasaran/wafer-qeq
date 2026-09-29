"""One deterministic, local-only continuation transformation; exclusive outputs."""
from datetime import datetime, timezone
import hashlib, json, re
from pathlib import Path

H = Path(__file__).resolve().parent
R = H.parent
P = R / 'fsai_native_compile_20260929_v1/candidate-v2'
C = H / 'candidate-v1'
PARENT_MANIFEST = '97f1dbb049228654399d5101dbadc393f8a1909f076187dfc4185342e4a13dba'
END = datetime.fromisoformat('2026-09-29T22:48:06+00:00')

def ident(b):
    return dict(bytes=len(b), sha256=hashlib.sha256(b).hexdigest())

def save(p, b):
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open('xb') as f:
        f.write(b if isinstance(b, bytes) else b.encode())

def jsave(p, v):
    save(p, json.dumps(v, indent=2)+'\n')

def functions(s):
    """Closed CSL source function spans (comments removed only for brace scan)."""
    clean = re.sub(r'//[^\n]*', lambda m:' '*len(m[0]), s)
    result = {}
    for m in re.finditer(r'(?m)^(?:noinline )?fn (\w+)\([^\n]*\) \w+ \{', clean):
        depth = 1; i = m.end()
        while depth:
            depth += (clean[i] == '{') - (clean[i] == '}'); i += 1
        assert m[1] not in result
        result[m[1]] = (m.start(), i)
    return result

def transform(source):
    edits = []
    def edit(name, pairs):
        nonlocal source
        a,b = functions(source)[name]
        old = source[a:b]; new = old
        for before,after,count in pairs:
            assert new.count(before) == count, (name,before,new.count(before))
            new = new.replace(before,after)
        edits.append(dict(function=name,before=old,after=new))
        source = source[:a]+new+source[b:]
    edit('fsai_begin_phase', [
        ('fn fsai_begin_phase() void {','fn fsai_begin_phase() u16 {',1),
        ('fsai_phase_join(); return;','return FSAI_JOIN_PHASE;',1),
        ('\n    }\n}', '\n    }\n    return FSAI_DONE;\n}',1)])
    edit('fsai_external_completion', [
        ('fn fsai_external_completion() bool {','fn fsai_external_completion() u16 {',1),
        ('return false;', 'return FSAI_UNHANDLED;',1),
        ('return true;', 'return FSAI_DONE;',2),
        ('fsai_phase_join();\n    return FSAI_DONE;', 'return FSAI_JOIN_PHASE;',1)])
    edit('fsai_barrier_done', [
        ('fn fsai_barrier_done() bool {','fn fsai_barrier_done() u16 {',1),
        ('return false;', 'return FSAI_UNHANDLED;',1),
        ('fsai_finish(); return true;', 'return FSAI_FINISH;',4),
        ('fsai_begin_phase(); return true;', 'return FSAI_BEGIN_PHASE;',2),
        ('fsai_evaluate(); return true;', 'return FSAI_EVALUATE;',1),
        ('fsai_begin_product(5); return true;', 'return FSAI_BEGIN_GT;',1),
        ('return true;', 'return FSAI_DONE;',1)])
    edit('fsai_enter', [
        ('fn fsai_enter(mode: u32, purpose: u32, kind: u32) void {',
         'fn fsai_enter(mode: u32, purpose: u32, kind: u32) u16 {',1),
        ('fsai_error(25); return;', 'fsai_error(25); return FSAI_DONE;',1),
        ('fsai_begin_product(if (kind == 5) @as(u32,5) else @as(u32,4));',
         'return FSAI_BEGIN_PRODUCT;',1)])
    for name,args in [('factor_packet','0,fsai_config[2],fsai_config[1]'),
                      ('factor_setup','1,0,4'),('factor_apply','1,1,4')]:
        edit(name, [(f'fsai_enter({args});',f'if (fsai_dispatch(FSAI_ENTER,{args})) {{ return; }}',1)])
    edit('external_completion', [
        ('    if (fsai_external_completion()) { return true; }',
         '    if (fsai_status[0] == 2) {\n        if (fsai_dispatch(FSAI_MP_DONE,0,0,4)) { return true; }\n    }',1)])
    edit('barrier_done', [
        ('    if (fsai_barrier_done()) { return; }',
         '    if (fsai_status[0] != 0) {\n        if (fsai_dispatch(FSAI_AR_DONE,0,0,4)) { return; }\n    }',1)])
    insert = (H/'dispatch.inc.csl').read_text(encoding='utf8')+'\n'
    anchor = 'fn fsai_error(code: u32) void {'
    assert source.count(anchor) == 1
    source = source.replace(anchor,insert+anchor)
    return source, edits, insert

def main():
    assert datetime.now(timezone.utc) < END and not C.exists()
    raw = (P/'manifest.json').read_bytes()
    assert ident(raw)['sha256'] == PARENT_MANIFEST
    old = json.loads(raw); files = {}
    for rel,pin in old['sources'].items():
        b = (P/'source'/rel).read_bytes(); assert ident(b) == pin; files[rel] = b
    assert len(files) == 80
    kernel,edits,insert = transform(files['kernel.csl'].decode())
    files['kernel.csl'] = kernel.encode()
    for rel,b in files.items(): save(C/'source'/rel,b)
    for n in ('ABI.json','FACTOR_PAYLOAD.json'): save(C/n,(P/n).read_bytes())
    m = dict(old)
    m.update(sources={n:ident(b) for n,b in sorted(files.items())},
             created_utc=datetime.now(timezone.utc).isoformat(),
             revision='E3d-compact-continuations-v1-UNCOMPILED',
             direct_parent_manifest_sha256=PARENT_MANIFEST,
             revision_generator_sha256=ident(Path(__file__).read_bytes())['sha256'],
             dispatcher_sha256=ident((H/'dispatch.inc.csl').read_bytes())['sha256'],
             no_compiler_run=True,no_runtime_session=True,no_numerical_run=True,
             scope='One shared synchronous controller, unchanged ABI31 buffers and numerical bodies')
    jsave(C/'manifest.json',m)
    jsave(H/'TRANSFORMATION.json',dict(edits=edits,insert=insert,
        inverse_is_source_scope_not_compiler_or_runtime_equivalence=True))
    print(json.dumps(dict(status='ONE_LOCAL_UNCOMPILED_CANDIDATE',sources=80,
        changed_sources=['kernel.csl'],manifest_sha256=ident((C/'manifest.json').read_bytes())['sha256'])))

if __name__ == '__main__': main()
