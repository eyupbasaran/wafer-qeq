"""Coordinate-only, pinned 40x25 ownership to layout-time CSL constants.

No matrix, NumPy, SDK, compiler, subprocess or network dependency. The only real
input is the pinned structural ownership JSON. Outputs are exclusive and must
never be treated as compiler/native qualification.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path

WIDTH, HEIGHT, WORDS = 40, 25, 3
OWNERS = WIDTH * HEIGHT
OWNERSHIP_BYTES = 62739
OWNERSHIP_SHA256 = '84d468d6dc0ca298ea7a91ef85a335599b6e397c1b2fc25d3a6c7b29a555abfc'
STATUS = 'PASS_COMPTIME_TRANSPORT_CODEGEN_UNCOMPILED'
VALIDATION_STATUS = 'PASS_FIXED_40X25_OWNERSHIP_INDEPENDENT_CHECKS'


def require(condition, message):
    if not condition:
        raise ValueError(message)


def integer(value, low, high, label):
    require(type(value) is int and low <= value < high, label)
    return value


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def no_duplicate_keys(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, 'Duplicate JSON key: ' + key)
        result[key] = value
    return result


def load_pinned(path):
    path = Path(path)
    require(path.is_file() and not path.is_symlink(), 'Regular ownership input')
    require(path.stat().st_size == OWNERSHIP_BYTES, 'Pinned ownership byte count')
    raw = path.read_bytes()
    require(len(raw) == OWNERSHIP_BYTES and digest(raw) == OWNERSHIP_SHA256,
            'Pinned ownership byte identity')
    value = json.loads(raw, object_pairs_hook=no_duplicate_keys)
    return value, raw


def destination(owner):
    # Physical target coordinates are (floor(owner/25), owner%25).
    return WIDTH * (owner % HEIGHT) + owner // HEIGHT


def validate(value):
    """Check supplied arrays/cycles/edges independently; never import producer."""
    keys = {'width', 'height', 'words_per_owner', 'destination', 'cycles',
            'phases', 'fixed_points', 'tag', 'schedule_metrics'}
    require(type(value) is dict and set(value) == keys, 'Exact ownership schema')
    for key, expected in [('width', WIDTH), ('height', HEIGHT), ('words_per_owner', WORDS)]:
        require(type(value[key]) is int and value[key] == expected, 'Fixed ' + key)
    dest = value['destination']
    require(type(dest) is list and len(dest) == OWNERS, '1000 destinations')
    for owner, target in enumerate(dest):
        integer(target, 0, OWNERS, 'Destination integer range')
        require(target == destination(owner), 'Destination coordinate formula')
    require(len(set(dest)) == OWNERS, 'Destination bijection')
    fixed = [owner for owner in range(OWNERS) if dest[owner] == owner]
    require(value['fixed_points'] == fixed == [0, 333, 666, 999], 'Exact fixed points')
    require(all(type(x) is int for x in value['fixed_points']), 'Fixed integer types')

    cycles = value['cycles']
    require(type(cycles) is list and cycles, 'Cycle list')
    seen, cycle_starts, expected_phase = set(), [], {}
    for cycle in cycles:
        require(type(cycle) is list and cycle, 'Nonempty cycle')
        for owner in cycle:
            integer(owner, 0, OWNERS, 'Cycle owner integer range')
            require(owner not in seen, 'Unique owner in cycle decomposition')
            seen.add(owner)
        require(cycle[0] == min(cycle), 'Canonical minimum cycle start')
        cycle_starts.append(cycle[0])
        for i, owner in enumerate(cycle):
            require(dest[owner] == cycle[(i + 1) % len(cycle)], 'Directed cycle closure')
            if len(cycle) > 1:
                expected_phase[owner] = (2 if len(cycle) % 2 and i == len(cycle) - 1 else i % 2)
    require(seen == set(range(OWNERS)), 'Complete cycle coverage')
    require(cycle_starts == sorted(cycle_starts), 'Canonical cycle order')
    histogram = {str(k): v for k, v in sorted(Counter(map(len, cycles)).items())}
    require(histogram == {'1': 4, '3': 2, '9': 2, '18': 54}, 'Fixed cycle histogram')

    phases = value['phases']
    require(type(phases) is list and len(phases) == 3, 'Exactly three phases')
    outgoing, incoming = {}, {}
    for phase, edges in enumerate(phases):
        require(type(edges) is list, 'Phase edge list')
        endpoints = set()
        for edge in edges:
            require(type(edge) is list and len(edge) == 2, 'Directed pair')
            source, target = edge
            integer(source, 0, OWNERS, 'Phase source integer range')
            integer(target, 0, OWNERS, 'Phase target integer range')
            require(source != target and dest[source] == target, 'Correct remote edge')
            require(source not in endpoints and target not in endpoints, 'Matching endpoint conflict')
            endpoints.update((source, target))
            require(source not in outgoing and target not in incoming, 'Exactly one send and receive')
            require(expected_phase[source] == phase, 'Fixed canonical edge color')
            outgoing[source], incoming[target] = phase, phase
    remote = set(range(OWNERS)) - set(fixed)
    require(set(outgoing) == set(incoming) == remote, 'Complete remote edge coverage')
    for owner in remote:
        require(outgoing[owner] != incoming[owner], 'No simultaneous send and receive')
    require(type(value['tag']) is dict and value['tag'] ==
            {'epoch_bits': 16, 'kind_bits': 6, 'owner_bits': 10}, '16/6/10 tag fields')
    require(all(type(x) is int for x in value['tag'].values()), 'Tag integer types')
    metrics = dict(cycle_length_histogram=histogram, phase_packets=list(map(len, phases)),
                   remote_packets=len(remote), application_words_per_packet=WORDS + 1,
                   application_words=len(remote) * (WORDS + 1), fixed_point_count=len(fixed))
    require(value['schedule_metrics'] == metrics, 'Exact schedule metrics')
    require(type(value['schedule_metrics']) is dict and
            all(type(value['schedule_metrics'][k]) is int for k in
                ('remote_packets', 'application_words_per_packet', 'application_words', 'fixed_point_count')),
            'Metric integer types')
    require(all(type(x) is int for x in value['schedule_metrics']['phase_packets']), 'Phase metric integers')
    require(all(type(x) is int for x in value['schedule_metrics']['cycle_length_histogram'].values()),
            'Histogram metric integers')

    params = []
    for owner in range(OWNERS):
        x, y = owner % WIDTH, owner // WIDTH
        source = HEIGHT * x + y
        target = dest[owner]
        require(dest[source] == owner, 'Inverse ownership formula')
        for lane in range(WORDS):
            require(WORDS * owner + lane == WORDS * (HEIGHT * (target % WIDTH) + target // WIDTH) + lane,
                    'Every lane preserved at native input destination')
            require(WORDS * source + lane == 75 * x + WORDS * y + lane,
                    'Every expected incoming global lane')
        params.append(dict(owner=owner, source_owner=source, destination_owner=target,
                           source_x=source % WIDTH, source_y=source // WIDTH,
                           destination_x=target % WIDTH, destination_y=target // WIDTH,
                           send_phase=outgoing.get(owner, 3), receive_phase=incoming.get(owner, 3),
                           local_copy=owner in fixed))
    return params, dict(status=VALIDATION_STATUS, owners=OWNERS, lane_mappings_checked=2*OWNERS*WORDS,
                        phase_role_checks=OWNERS*3, phase_packets=[496, 496, 4],
                        fixed_points=fixed, remote_packets=996, application_words=3984,
                        no_matrix_inputs=True, no_compiler_or_native_execution=True)


def phase_tree(values, low=0, indent='    '):
    """Balanced literal branch tree: no table or mutable storage in CSL."""
    if len(set(values)) == 1:
        return indent + 'return ' + str(values[0]) + ';\n'
    middle = len(values) // 2
    cut = low + middle
    return (indent + f'if (owner < {cut}) {{\n' + phase_tree(values[:middle], low, indent + '    ')
            + indent + '} else {\n' + phase_tree(values[middle:], cut, indent + '    ') + indent + '}\n')


def render_layout(params):
    prefix = '''// GENERATED: layout-time only. DO NOT import this module in PE kernel code.
// get_params is evaluated by layout with compile-time px/py, then its small
// returned struct is passed to a PE param. No 1000-owner runtime table exists.
// Source identity: OWNERSHIP_SHA
const WIDTH: u16 = 40;
const HEIGHT: u16 = 25;
const PHASES: u16 = 3;
const NO_PHASE: u16 = 3;

const Params = struct {
    owner: u16,
    source_owner: u16,
    destination_owner: u16,
    source_x: u16,
    source_y: u16,
    destination_x: u16,
    destination_y: u16,
    send_phase: u16,
    receive_phase: u16,
    local_copy: bool,
};

fn outgoing_phase(owner: u16) u16 {
    @comptime_assert(owner < 1000);
'''.replace('OWNERSHIP_SHA', OWNERSHIP_SHA256)
    suffix = '''}

fn get_params(px: u16, py: u16) Params {
    @comptime_assert(px < WIDTH and py < HEIGHT);
    const owner: u16 = WIDTH * py + px;
    const source: u16 = HEIGHT * px + py;
    const target: u16 = WIDTH * (owner % HEIGHT) + owner / HEIGHT;
    return .{
        .owner = owner,
        .source_owner = source,
        .destination_owner = target,
        .source_x = source % WIDTH,
        .source_y = source / WIDTH,
        .destination_x = target % WIDTH,
        .destination_y = target / WIDTH,
        .send_phase = outgoing_phase(owner),
        .receive_phase = outgoing_phase(source),
        .local_copy = source == owner,
    };
}
'''
    return prefix + phase_tree([p['send_phase'] for p in params]) + suffix


def render_protocol():
    return '''// GENERATED: small per-PE helper. Receives only a compile-time Params value.
// It does not import ownership_layout.csl and declares no runtime array/table.
param ownership;
const ROLE_IDLE: u16 = 0;
const ROLE_SEND: u16 = 1;
const ROLE_RECEIVE: u16 = 2;
const PHASES: u16 = 3;
const NO_PHASE: u16 = 3;
const OWNER_COUNT: u32 = 1000;
const SELF_OWNER: u32 = @as(u32, ownership.owner);
const EXPECTED_SOURCE_OWNER: u32 = @as(u32, ownership.source_owner);
const DESTINATION_OWNER: u32 = @as(u32, ownership.destination_owner);
const CHUNK_WORDS: u16 = 3;
const PERMUTATION_WORDS: u16 = 4;
const ROWS_PER_BLOCK: u16 = 120;
const COLUMN_VALUES: u16 = 75;
const GATHER_CHUNKS: u16 = 25;
const GATHER_SEEN_MASK: u32 = 0x01ffffff;
const EAST_WORDS: u16 = 241;
const WEST_WORDS: u16 = 121;
const KIND_EAST: u32 = 1;
const KIND_WEST: u32 = 2;
const KIND_PERMUTATION: u32 = 3;

fn role(phase: u16) u16 {
    @assert(phase < PHASES);
    if (ownership.local_copy) { return ROLE_IDLE; }
    if (phase == ownership.send_phase) { return ROLE_SEND; }
    if (phase == ownership.receive_phase) { return ROLE_RECEIVE; }
    return ROLE_IDLE;
}

fn partner_x(phase: u16) u16 {
    const r: u16 = role(phase);
    @assert(r != ROLE_IDLE);
    return if (r == ROLE_SEND) ownership.destination_x else ownership.source_x;
}

fn partner_y(phase: u16) u16 {
    const r: u16 = role(phase);
    @assert(r != ROLE_IDLE);
    return if (r == ROLE_SEND) ownership.destination_y else ownership.source_y;
}

// Nonzero operation epochs/kinds are a narrower protocol domain than the
// representable 16/6/10-bit field layout. Owner1000..1023 is not a physical PE.
fn make_tag(epoch: u32, kind: u32, source_owner: u32) u32 {
    @assert(epoch > 0 and epoch <= 65535);
    @assert(kind > 0 and kind <= 63);
    @assert(source_owner < OWNER_COUNT);
    return (epoch << 16) | (kind << 10) | source_owner;
}

fn local_tag(epoch: u32, kind: u32) u32 {
    return make_tag(epoch, kind, SELF_OWNER);
}

fn expected_permutation_tag(epoch: u32) u32 {
    return make_tag(epoch, KIND_PERMUTATION, EXPECTED_SOURCE_OWNER);
}

comptime {
    @comptime_assert(ownership.owner < 1000 and ownership.source_owner < 1000 and ownership.destination_owner < 1000);
    @comptime_assert(ownership.source_x < 40 and ownership.source_y < 25);
    @comptime_assert(ownership.destination_x < 40 and ownership.destination_y < 25);
    @comptime_assert(ownership.send_phase <= NO_PHASE and ownership.receive_phase <= NO_PHASE);
    @comptime_assert((ownership.local_copy and ownership.send_phase == NO_PHASE and ownership.receive_phase == NO_PHASE) or
        (!ownership.local_copy and ownership.send_phase < PHASES and ownership.receive_phase < PHASES and
         ownership.send_phase != ownership.receive_phase));
}
'''


def encode_tag(epoch, kind, owner):
    integer(epoch, 1, 65536, 'Nonzero16-bit epoch')
    integer(kind, 1, 64, 'Nonzero6-bit kind')
    integer(owner, 0, OWNERS, 'Actual10-bit physical owner')
    return (epoch << 16) | (kind << 10) | owner


def emit(ownership_path, output):
    output = Path(output)
    require(not output.exists(), 'Exclusive output; no clobber/retry')
    value, raw = load_pinned(ownership_path)
    params, validation = validate(value)
    source = Path(__file__).read_bytes()
    files = {
        'ownership_layout.csl': render_layout(params).encode('utf8'),
        'protocol.csl': render_protocol().encode('utf8'),
        'params.json': (json.dumps(dict(scope='HOST_ONLY; never upload as a PE table', params=params),
                                  indent=2, allow_nan=False) + '\n').encode('utf8'),
    }
    require(all(len(data) < 1024 * 1024 for data in files.values()), 'Bounded generated members')
    output.mkdir(parents=True)
    for name, data in files.items():
        with (output / name).open('xb') as handle:
            handle.write(data)
    result = dict(schema='full3000-transport-codegen-v1', status=STATUS,
                  input=dict(path=str(Path(ownership_path).resolve()), bytes=len(raw), sha256=digest(raw)),
                  generator_sha256=digest(source), validation=validation,
                  files={name: dict(bytes=len(data), sha256=digest(data)) for name, data in files.items()},
                  matrix_arrays_opened=0, H_products=0, compiler_invocations=0, native_calls=0,
                  limitations=['Generated CSL syntax has not been compiler-qualified.',
                    'Layout-only phase tree must not be imported by a PE kernel.',
                    'Endpoint matching does not certify message-passing routes or callback lifetimes.',
                    'This is transport constant generation, not matrix/solver fit or arithmetic qualification.'])
    with (output / 'result.json').open('x', encoding='utf8', newline='\n') as handle:
        json.dump(result, handle, indent=2, allow_nan=False)
        handle.write('\n')
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--ownership', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(emit(args.ownership, args.output), indent=2, allow_nan=False))
