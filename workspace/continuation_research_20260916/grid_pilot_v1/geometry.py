"""Explicit geometry and three-matching ownership schedule; no execution."""
from collections import Counter
import hashlib
import json


def need(ok, message):
    if not ok:
        raise ValueError(message)


def geometry(width, height, n=3000):
    need((width, height, n) in ((40, 25, 3000), (50, 30, 3000), (100, 30, 3000)),
         'Reviewed unpadded geometry allowlist')
    p = width * height
    need(n % p == 0 and height <= 32, 'Exact vector cover and gather mask')
    owner_bits = (p - 1).bit_length()
    return dict(width=width, height=height, n=n, owners=p, local_size=n//p,
                row_band=n//height, column_band=n//width, owner_bits=owner_bits,
                kind_bits=16-owner_bits, epoch_bits=16)


def tag(g, epoch, kind, owner):
    need(type(epoch) is int and 0 < epoch < 65536, 'epoch')
    need(type(kind) is int and 0 < kind < 2**g['kind_bits'], 'kind')
    need(type(owner) is int and 0 <= owner < g['owners'], 'owner')
    return (epoch << 16) | (kind << g['owner_bits']) | owner


def schedule(g):
    w, h, count, lanes = (g[k] for k in ('width', 'height', 'owners', 'local_size'))
    dest = [w*(i % h)+i//h for i in range(count)]
    need(sorted(dest) == list(range(count)), 'Bijection')
    seen, cycles = set(), []
    for start in range(count):
        if start in seen:
            continue
        cycle, i = [], start
        while i not in seen:
            seen.add(i); cycle.append(i); i = dest[i]
        need(i == start, 'Closed canonical directed cycle')
        cycles.append(cycle)
    phases = [[], [], []]
    for cycle in cycles:
        if len(cycle) == 1:
            continue
        for j, owner in enumerate(cycle):
            phase = 2 if len(cycle) % 2 and j == len(cycle)-1 else j % 2
            phases[phase].append([owner, dest[owner]])
    sends, receives = {}, {}
    for phase, edges in enumerate(phases):
        used = set()
        for a, b in edges:
            need(a != b and a not in used and b not in used, 'Matching endpoints')
            need(a not in sends and b not in receives and dest[a] == b, 'Unique directed transfer')
            used.update((a,b)); sends[a] = phase; receives[b] = phase
    fixed = [i for i in range(count) if dest[i] == i]
    remote = set(range(count)) - set(fixed)
    need(set(sends) == set(receives) == remote, 'Complete remote cover')
    params = []
    for owner in range(count):
        x, y = owner % w, owner // w
        source, target = h*x+y, dest[owner]
        need(dest[source] == owner, 'Independent source formula')
        for lane in range(lanes):
            need(lanes*source+lane == g['column_band']*x+lanes*y+lane, 'Native input lane')
            need(lanes*owner+lane == lanes*(h*(target%w)+target//w)+lane, 'Destination lane')
        params.append(dict(owner=owner, source_owner=source, destination_owner=target,
            source_x=source%w, source_y=source//w, destination_x=target%w, destination_y=target//w,
            send_phase=sends.get(owner,3), receive_phase=receives.get(owner,3), local_copy=owner in fixed))
        need(owner in fixed or params[-1]['send_phase'] != params[-1]['receive_phase'], 'No concurrent RX/TX')
    return dict(geometry=g, destination=dest, params=params, fixed_points=fixed,
                phases=phases, phase_counts=list(map(len, phases)),
                cycle_histogram=dict(sorted(Counter(map(len, cycles)).items())),
                tag_schema=dict(epoch_bits=16,kind_bits=g['kind_bits'],owner_bits=g['owner_bits']))


def phase_tree(values, low=0, indent='    '):
    if len(set(values)) == 1:
        return indent + 'return ' + str(values[0]) + ';\n'
    half = len(values)//2
    return (indent+f'if (owner < {low+half}) {{\n'+phase_tree(values[:half],low,indent+'    ')
            +indent+'} else {\n'+phase_tree(values[half:],low+half,indent+'    ')+indent+'}\n')


def render_ownership(s):
    g=s['geometry']; w,h,p=g['width'],g['height'],g['owners']
    identity=hashlib.sha256(json.dumps(s,sort_keys=True,separators=(',',':')).encode()).hexdigest()
    fields=['owner','source_owner','destination_owner','source_x','source_y','destination_x','destination_y','send_phase','receive_phase']
    text=f'// Generated layout-time ownership; no runtime owner table. Schedule SHA256 {identity}\n'
    text+=f'const WIDTH: u16 = {w};\nconst HEIGHT: u16 = {h};\nconst Params = struct {{\n'
    text+=''.join(f'    {f}: u16,\n' for f in fields)+'    local_copy: bool,\n};\n'
    text+=f'fn outgoing_phase(owner: u16) u16 {{\n    @comptime_assert(owner < {p});\n'
    text+=phase_tree([v['send_phase'] for v in s['params']])+'}\n'
    text+='''fn get_params(px: u16, py: u16) Params {
    @comptime_assert(px < WIDTH and py < HEIGHT);
    const owner: u16 = WIDTH * py + px;
    const source: u16 = HEIGHT * px + py;
    const target: u16 = WIDTH * (owner % HEIGHT) + owner / HEIGHT;
    return .{
        .owner = owner, .source_owner = source, .destination_owner = target,
        .source_x = source % WIDTH, .source_y = source / WIDTH,
        .destination_x = target % WIDTH, .destination_y = target / WIDTH,
        .send_phase = outgoing_phase(owner), .receive_phase = outgoing_phase(source),
        .local_copy = source == owner,
    };
}
'''
    return text.encode()


def render_protocol(parent, g):
    text=parent.decode(); w,h,p,l=g['width'],g['height'],g['owners'],g['local_size']
    replacements={
        'const OWNER_COUNT: u32 = 1000;':f'const OWNER_COUNT: u32 = {p};',
        'const CHUNK_WORDS: u16 = 3;':f'const CHUNK_WORDS: u16 = {l};',
        'const PERMUTATION_WORDS: u16 = 4;':f'const PERMUTATION_WORDS: u16 = {l+1};',
        'const ROWS_PER_BLOCK: u16 = 120;':f'const ROWS_PER_BLOCK: u16 = {g["row_band"]};',
        'const COLUMN_VALUES: u16 = 75;':f'const COLUMN_VALUES: u16 = {g["column_band"]};',
        'const GATHER_CHUNKS: u16 = 25;':f'const GATHER_CHUNKS: u16 = {h};',
        'const GATHER_SEEN_MASK: u32 = 0x01ffffff;':f'const GATHER_SEEN_MASK: u32 = 0x{(1<<h)-1:08x};',
        'const EAST_WORDS: u16 = 241;':f'const EAST_WORDS: u16 = {2*g["row_band"]+1};',
        'const WEST_WORDS: u16 = 121;':f'const WEST_WORDS: u16 = {g["row_band"]+1};',
        '@assert(kind > 0 and kind <= 63);':f'@assert(kind > 0 and kind < {1<<g["kind_bits"]});',
        '(kind << 10)':f'(kind << {g["owner_bits"]})',
        'ownership.owner < 1000 and ownership.source_owner < 1000 and ownership.destination_owner < 1000':f'ownership.owner < {p} and ownership.source_owner < {p} and ownership.destination_owner < {p}',
        'ownership.source_x < 40 and ownership.source_y < 25':f'ownership.source_x < {w} and ownership.source_y < {h}',
        'ownership.destination_x < 40 and ownership.destination_y < 25':f'ownership.destination_x < {w} and ownership.destination_y < {h}',
        '// representable 16/6/10-bit field layout. Owner1000..1023 is not a physical PE.':f'// Geometry tag fields:16/{g["kind_bits"]}/{g["owner_bits"]}; physical owner count {p}.',
    }
    for before,after in replacements.items():
        need(text.count(before)==1, 'Protocol anchor: '+before)
        text=text.replace(before,after,1)
    return text.encode()
