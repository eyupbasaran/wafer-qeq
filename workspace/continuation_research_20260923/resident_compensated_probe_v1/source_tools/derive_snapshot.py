"""Add capture-only ABI4 to frozen resident ABI3; no changed arithmetic or protocol."""
import argparse
import difflib
import json
from pathlib import Path
import derive as d

PARENT=d.HERE/'candidate-v1'
PARENT_SHA='622467f3bc87e408764e30277936c864b8e1413b263e14c155209fff7e0c205c'

def authenticated():
    raw=d.read(PARENT/'manifest.json')
    d.need(d.ident(raw)['sha256']==PARENT_SHA,'Frozen ABI3 manifest')
    m=json.loads(raw)
    paths={p.relative_to(PARENT/'source').as_posix():p for p in (PARENT/'source').rglob('*') if p.is_file()}
    d.need(set(paths)==set(m['sources']) and len(paths)==1009,'Closed source inventory')
    sources={n:d.read(p) for n,p in paths.items()}
    d.need({n:d.ident(raw) for n,raw in sources.items()}==m['sources'],'All ABI3 sources authenticated')
    fragment=d.read(PARENT/'solver_math.csl')
    d.need(d.ident(fragment)==m['solver_math'],'ABI3 fragment identity')
    return m,sources,fragment

def transform(sources,raw):
    old=d.text(raw); f=old; edits=[]
    def edit(a,b):
        nonlocal f
        f=d.replace(f,a,b);edits.append(dict(old=a,new=b))
    edit('ABI version 3.','ABI version 4.')
    edit('var pilot_scalars = @zeros([12]u32);',
         'var pilot_snapshots = @zeros([9]u32); // first Hp[3], pre-checkpoint-P2 q[3], raw checkpoint Hq[3]\n'
         'var pilot_snapshots_ptr: [*]u32 = &pilot_snapshots;\n'
         'var pilot_scalars = @zeros([12]u32);')
    edit('fn pilot_begin_checkpoint(trigger: u32) void {\n',
         'fn pilot_begin_checkpoint(trigger: u32) void {\n'
         '    for (@range(u16, 3)) |j| { pilot_snapshots[3 + j] = @bitcast(u32, pilot_q[j]); }\n')
    edit('        pilot_status[11] += 1;\n',
         '        pilot_status[11] += 1;\n'
         '        if (epoch == 1) {\n'
         '            for (@range(u16, 3)) |j| { pilot_snapshots[j] = @bitcast(u32, y_local_buf[j]); }\n'
         '        }\n')
    edit('        pilot_status[12] += 1;\n',
         '        pilot_status[12] += 1;\n'
         '        for (@range(u16, 3)) |j| { pilot_snapshots[6 + j] = @bitcast(u32, y_local_buf[j]); }\n')
    edit('    for (@range(u16, 12)) |j| { pilot_vectors[j] = PILOT_POISON; }\n',
         '    for (@range(u16, 12)) |j| { pilot_vectors[j] = PILOT_POISON; }\n'
         '    for (@range(u16, 9)) |j| { pilot_snapshots[j] = PILOT_POISON; }\n')
    edit('pilot_status[23] = 3;','pilot_status[23] = 4;')
    edit('    @export_symbol(pilot_vectors_ptr, "pilot_vectors");\n',
         '    @export_symbol(pilot_vectors_ptr, "pilot_vectors");\n'
         '    @export_symbol(pilot_snapshots_ptr, "pilot_snapshots");\n')
    inverse=f
    for e in reversed(edits):inverse=d.replace(inverse,e['new'],e['old'])
    d.need(inverse==old,'Exact invertible capture-only transformation')
    out=dict(sources)
    out['kernel.csl']=d.replace(d.text(sources['kernel.csl']),old,f).encode()
    out['layout.csl']=d.replace(d.text(sources['layout.csl']),
        '    @export_name("pilot_vectors", [*]u32, true);\n',
        '    @export_name("pilot_vectors", [*]u32, true);\n'
        '    @export_name("pilot_snapshots", [*]u32, true);\n').encode()
    return out,f.encode(),edits

def generate(output):
    output=Path(output).resolve()
    d.need(output.parent==d.HERE and not output.exists(),'Fresh direct source output')
    parent,old,fragment=authenticated();new,fragment,edits=transform(old,fragment)
    abi=d.abi(fragment)
    diff=''.join(''.join(difflib.unified_diff(d.text(old[n]).splitlines(True),d.text(new[n]).splitlines(True),
        fromfile='ABI3/source/'+n,tofile='ABI4/source/'+n)) for n in ('kernel.csl','layout.csl'))
    total=sum(v['bytes'] for group in ('arrays','scalar_state') for v in abi[group].values())
    d.need(total==364,'Exactly36 declared capture bytes added')
    m=dict(parent)
    m.update(schema='resident-compensated-L3-three-H-snapshot-source-v1',abi_version=4,abi=abi,
        source_parent_manifest_sha256=PARENT_SHA,source_parent_sources=parent['sources'],
        sources={n:d.ident(b) for n,b in new.items()},solver_math=d.ident(fragment),
        diff=d.ident(diff.encode()),generator=d.ident(d.read(Path(__file__))),snapshot_edits=edits,
        declared_pilot_array_bytes=parent['declared_pilot_array_bytes']+36,
        declared_pilot_total_excluding_pointers_DSD_code_alignment_stack=total,
        captured_snapshot_words=9,capture_arithmetic_added=False,
        snapshot_fields=['first_Hp[3]','q_before_checkpoint_P2[3]','raw_checkpoint_Hq[3]'],
        checkpoint_residual_must_use_actual_Hq=True,
        first_update_and_checkpoint_q_projection_bitwise_replay_available=False,
        missing_replay_state='Initial projected p/r and native division results are not retained',
        previous_versions_preserved=True)
    output.mkdir()
    for name,raw in new.items():
        p=output/'source'/name;p.parent.mkdir(parents=True,exist_ok=True)
        with p.open('xb') as f:f.write(raw)
    for name,raw in {'solver_math.csl':fragment,'changes.diff':diff.encode(),
                     'manifest.json':(json.dumps(m,indent=2,sort_keys=True)+'\n').encode()}.items():
        with (output/name).open('xb') as f:f.write(raw)
    authenticated()
    print(json.dumps(dict(status=m['status'],manifest=d.ident(d.read(output/'manifest.json')),
        declared_pilot_bytes=total,source_cases_run=0,compiler_invoked=False),indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True)
    generate(p.parse_args().output)
