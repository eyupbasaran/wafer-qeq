"""Exclusive local generation of Candidate A; no SDK, compiler or network.

Only the ordinary north/south value storage representation changes. All other
CSL files are copied byte-for-byte from authenticated full3000 source-v1.
"""
import argparse
import difflib
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE.parent / 'source-v1'
PE = 'hypersparse_spmv/pe.csl'
PINS = {
    'kernel.csl': (26495, 'ba57c02b649a5e644fd5075454645c7f8247527fa2881dc26f65b684b428c726'),
    'layout.csl': (7176, '8cf4eb8eea04c077f1b66a6daf5807774b40740c696f32dcfb4143c886cc8470'),
    PE: (94433, 'cbf2b533632adb12297bc4a4d8605739a7d58a0d01ab3df458971df4d93e717b'),
    'hypersparse_spmv/layout.csl': (4835, 'b3f53a98479e28ef8a256e9fc6e6b793b174aa7e3905501726ca5353a06599df'),
    'third_party/cerebras_allreduce/layout.csl': (2059, 'c8cfc8e1ac6dbdffd35fb59d8b615f007ba7988a8e8958bb9dbe44957a0af6d3'),
    'third_party/cerebras_allreduce/pe.csl': (39984, '9d1d28edb72e757ecfe07d5bd18514bf729186bf5faac994b391d6c5346b8fa3'),
    'ownership_layout.csl': (129922, 'b0a8051517219ccf4fc5719fd6249f6140a491ac4b727de768ad2eedcc9b268c'),
    'protocol.csl': (2761, '4b058b8b384e6523a01085ada6b6f07e6d4e203b3455b5b903a9961464759fc9'),
}
BASE_MANIFEST_SHA = 'f13861cb1578fcb19322fead0e2838eb28b9f3b9ac93f761f423aa1497343cad'
PACKET_DECL = 'var hq_packet = @zeros([241]u32); // tag, sum[120], correction[120]\n'
OLD_STORAGE = '''var y_vals_north_buf = @zeros([max_local_nnz_rows]f32);       // 4B
var y_rows_north_buf = @zeros([max_local_nnz_rows]u16);       // 2B
var y_vals_south_buf = @zeros([max_local_nnz_rows]f32);       // 4B
var y_rows_south_buf = @zeros([max_local_nnz_rows]u16);       // 2B'''
NEW_STORAGE = '''// MEMORY-OVERLAY-A-BEGIN
// Modes are exclusive until physical completion. Keep one aligned backing
// array: ordinary north[0..119], south[120..239]; Kahan packet[0..240].
var hq_packet = @zeros([241]u32); // tag, sum[120], correction[120]
const y_vals_north_buf = @ptrcast([*]f32, &hq_packet[0]);
const y_vals_south_buf = @ptrcast([*]f32, &hq_packet[120]);
comptime {
    @comptime_assert(max_local_nnz_rows == 120);
    @comptime_assert(2 * max_local_nnz_rows + 1 == 241);
}
// MEMORY-OVERLAY-A-END
var y_rows_north_buf = @zeros([max_local_nnz_rows]u16);       // 2B
var y_rows_south_buf = @zeros([max_local_nnz_rows]u16);       // 2B'''


def need(ok, label):
    if not ok:
        raise ValueError(label)


def identity(raw):
    return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def originals():
    manifest = (BASE/'source-manifest.json').read_bytes()
    need(identity(manifest)['sha256'] == BASE_MANIFEST_SHA, 'Frozen source manifest identity')
    result = {}
    for name, (size, digest) in PINS.items():
        raw = (BASE/name).read_bytes()
        need(identity(raw) == dict(bytes=size, sha256=digest), 'Frozen source identity: '+name)
        result[name] = raw
    need({p.relative_to(BASE).as_posix() for p in BASE.rglob('*') if p.is_file()}
         == set(PINS) | {'source-manifest.json'}, 'Closed frozen source inventory')
    return result


def transform(raw):
    need(identity(raw) == dict(bytes=PINS[PE][0], sha256=PINS[PE][1]), 'Exact baseline PE required')
    text = raw.decode('utf8')
    changes = []

    def replace(old, new, count, label):
        nonlocal text
        need(text.count(old) == count, f'Exact occurrence count for {label}')
        text = text.replace(old, new)
        changes.append(dict(label=label, occurrences=count, old=old, new=new))

    # Move the existing packet backing before its ordinary aliases; never copy it.
    replace(PACKET_DECL, '', 1, 'move packet backing')
    replace(OLD_STORAGE, NEW_STORAGE, 1, 'one arena and two disjoint scalar views')
    # DSDs carry raw 32-bit words. Direct arena tensor bases avoid an untested
    # unknown-length-pointer tensor-access form. f32 offset increments remain
    # four bytes per element, identical to u32-backed mov32 payloads.
    replace('.tensor_access = |i|{max_local_nnz_rows} -> y_vals_north_buf[i],',
            '.tensor_access = |i|{max_local_nnz_rows} -> hq_packet[i],', 1, 'west buffer1 DSD arena base')
    replace('.tensor_access = |i|{max_local_nnz_rows} -> y_vals_south_buf[i],',
            '.tensor_access = |i|{max_local_nnz_rows} -> hq_packet[120 + i],', 1, 'east buffer1 DSD arena base')
    # Same scalar operations/bounds; only pointer representation is adapted.
    replace('y_vals_buf: *[max_local_nnz_rows]f32', 'y_vals_buf: [*]f32', 4, 'two compute arguments and two reduction aliases')
    replace('(y_vals_buf.*)[', 'y_vals_buf[', 4, 'indexed many-pointer access')
    replace('&y_vals_north_buf', 'y_vals_north_buf', 4, 'north argument/alias without pointer-to-pointer')
    replace('&y_vals_south_buf', 'y_vals_south_buf', 4, 'south argument/alias without pointer-to-pointer')
    replace('= &y_vals_west_buf;', '= @ptrcast([*]f32, &y_vals_west_buf);', 2, 'west fixed backing to many-pointer view')
    replace('= &y_vals_east_buf;', '= @ptrcast([*]f32, &y_vals_east_buf);', 2, 'east fixed backing to many-pointer view')
    return text.encode('utf8'), changes


def generate_to(output):
    output = Path(output).resolve()
    need(output.parent == HERE and output != HERE, 'Output must be one fresh direct child of memory_overlay_v1')
    before = originals()
    changed, changes = transform(before[PE])
    payload = dict(before)
    payload[PE] = changed
    output.mkdir(exist_ok=False)
    for name, raw in payload.items():
        path = output/name
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open('xb') as f:
            f.write(raw)
    need(originals() == before, 'Frozen source changed during candidate generation')
    report = dict(
        status='GENERATED_UNCOMPILED_MEMORY_OVERLAY_A',
        producer=identity(Path(__file__).read_bytes()),
        inputs={name: identity(raw) for name, raw in before.items()},
        outputs={name: identity(raw) for name, raw in payload.items()},
        transformed_file=PE, transformations=changes,
        arena=dict(symbol='hq_packet', dtype='u32', words=241, bytes=964,
                   ordinary_north_words=[0, 119], ordinary_south_words=[120, 239],
                   ordinary_reserved_word=240, kahan_carry_words=[0, 240], kahan_return_words=[0, 120]),
        declared_storage_before_bytes=1924, declared_storage_after_bytes=964,
        raw_backing_reduction_bytes=960, measured_linked_reduction_bytes=None,
        compiled=False, simulator_executed=False, full_solver_executed=False,
        claims_boundary='Storage candidate and structural tests only; compilation, linked memory and numerical qualification pending.')
    with (output/'source-manifest.json').open('x', encoding='utf8', newline='\n') as f:
        json.dump(report, f, indent=2, allow_nan=False)
        f.write('\n')
    diff = ''.join(difflib.unified_diff(before[PE].decode('utf8').splitlines(keepends=True),
                                      changed.decode('utf8').splitlines(keepends=True),
                                      fromfile='baseline/'+PE, tofile='candidate/'+PE))
    with (output/'overlay.diff').open('x', encoding='utf8', newline='\n') as f:
        f.write(diff)
    return report


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--output', type=Path, required=True)
    args = p.parse_args()
    report = generate_to(args.output)
    print(json.dumps({name: report[name] for name in ('status', 'outputs', 'raw_backing_reduction_bytes',
                                                    'measured_linked_reduction_bytes', 'compiled')}, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
