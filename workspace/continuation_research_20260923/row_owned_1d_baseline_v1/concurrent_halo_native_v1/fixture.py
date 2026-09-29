"""Fixed 12-PE transport fixture; no matrix/product/solver/native execution."""
import hashlib
import types
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
PINS = {
    'schedule': (BASE/'concurrent_halo_feasibility_v1/schedule.py', '1564646891d65517ec0e1b263a1d009906d77932e348ca7c65f55e8315a6ee79'),
    'screen': (BASE/'mapping_bitset_screen_v1/screen.py', '735a4e676d31ffcc3c85dda3dd3320a1fcb3ad2b2fbcbd6e6920ec82b0ad1354'),
    'large_plan': (BASE/'mapping_bitset_screen_v1/plan-v1.json', '90311ebb5c0c278ff13e316d771507fd8a62a31d38522613db9207888e34930a'),
    'large_result': (BASE/'mapping_bitset_screen_v1/result-v1/result.json', 'a8b47831410b069fd7f40f4758c884e83fe2543e230e050791739cd8edee490d'),
}
SEQUENCE = ((1, 1), (2, 2), (3, 1))
POISON = np.uint32(0xdeadbeef)
REMOTE = {0: (24, 25), 4: (1, 25), 8: (0, 1),
          1: tuple(range(24, 36)), 9: (3, 7, 11), 2: (15,)}

def need(ok, label):
    if not bool(ok): raise ValueError(label)

def sha(raw): return hashlib.sha256(raw).hexdigest()

def pinned(name):
    path, digest = PINS[name]
    raw = path.read_bytes()
    need(sha(raw) == digest, 'Pinned '+name)
    return raw

def load(name):
    raw = pinned(name)
    m = types.ModuleType('halo_'+name)
    m.__file__ = str(PINS[name][0])
    exec(compile(raw, m.__file__, 'exec'), m.__dict__)
    return m

def schedule():
    demand = np.zeros((12, 36), dtype=bool)
    for owner, columns in REMOTE.items(): demand[owner, list(columns)] = True
    return load('schedule').Schedule(demand, 4, 3, 3)

def source(epoch, rhs):
    need((epoch, rhs) in SEQUENCE, 'Fixed planned call')
    result = np.full((36, 2), POISON, dtype='<u4')
    for j in range(36):
        for lane in range(rhs):
            word = 0x3f000000 + epoch*0x1000 + j*8 + lane
            if (j+lane) % 3 == 0: word |= 0x80000000
            result[j, lane] = word
    # Entry 1 is both local and forwarded in column zero. Entry 25 travels north.
    result[1, 0] = 0x80000000
    result[25, 0] = 0
    if rhs == 2: result[7, 1] = 0x80000000
    return result

def canonical(words):
    out = np.array(words, dtype='<u4', copy=True)
    out[(out & np.uint32(0x7fffffff)) == 0] = 0
    return out

def expected(epoch, rhs, s=None):
    s = schedule() if s is None else s
    src = source(epoch, rhs)
    compact = np.full((12, 15, 2), POISON, dtype='<u4')
    row = np.full((12, 12, 2), POISON, dtype='<u4')
    valid = np.zeros(12, dtype='<u4')
    for owner, cols in enumerate(s.cols):
        compact[owner, :len(cols), :rhs] = canonical(src[cols, :rhs])
        y = owner//4
        row[owner, :, :rhs] = canonical(src[y*12:(y+1)*12, :rhs])
        valid[owner] = (1 << len(cols))-1
    return dict(input_bits=src.reshape(3, 4, 6), compact_bits=compact.reshape(3, 4, 30),
                row_bits=row.reshape(3, 4, 24), valid=valid.reshape(3, 4, 1))

def ledger(epoch, rhs, s=None):
    s = schedule() if s is None else s
    old = load('schedule')
    records = []
    for owner in range(12):
        r = dict(tx_posts=0, rx_posts=0, tx_words=0, rx_words=0,
                 tx_skips=0, rx_skips=0, tx_headers=[], rx_headers=[])
        for axis, limit in ((0, 3), (1, 2)):
            for k in range(limit):
                for send in (True, False):
                    key = 'tx' if send else 'rx'
                    for state in (0, 1):
                        req = s.request(owner, axis, k, send, state)
                        if req is None:
                            r[key+'_skips'] += 1
                            continue
                        r[key+'_posts'] += 1
                        count = len(req[2])
                        r[key+'_words'] += count*rhs + axis
                        if axis:
                            r[key+'_headers'].append(int(old.packet_header(epoch, int(req[2][0])//12, count, rhs)))
        need(len(r['tx_headers']) <= 4 and len(r['rx_headers']) <= 2, 'Header history bounds')
        records.append(r)
    need(sum(r['tx_posts'] for r in records) == sum(r['rx_posts'] for r in records), 'Message conservation')
    need(sum(r['tx_words'] for r in records) == sum(r['rx_words'] for r in records), 'Word conservation')
    return records

def terminal_arrays(epoch, rhs, s, meta):
    arrays = expected(epoch, rhs, s)
    arrays['valid_bits'] = arrays.pop('valid')
    arrays['row_valid'] = np.full((3, 4, 1), 0xfff, dtype='<u4')
    arrays['run_config'] = np.broadcast_to(np.array([epoch, rhs], dtype='<u4'), (3, 4, 2)).copy()
    status = np.zeros((12, 40), dtype='<u4')
    tx_headers = np.full((12, 4), POISON, dtype='<u4')
    rx_headers = np.full((12, 2), POISON, dtype='<u4')
    for owner, r in enumerate(ledger(epoch, rhs, s)):
        status[owner, [0, 1, 6, 7, 8, 24, 25, 33, 36, 37]] = 1
        status[owner, 3:6] = [5, epoch, rhs]
        status[owner, 9:11] = [3, 2]
        status[owner, 11:19] = [r['tx_posts'], r['tx_posts'], r['rx_posts'], r['rx_posts'],
            r['tx_words'], r['rx_words'], r['tx_skips'], r['rx_skips']]
        status[owner, 19:23] = [len(r['tx_headers']), len(r['rx_headers']), len(s.cols[owner]), epoch]
        status[owner, 27:29] = 2
        status[owner, 34:36] = epoch
        status[owner, 38:40] = [12, 3]
        tx_headers[owner, :len(r['tx_headers'])] = r['tx_headers']
        rx_headers[owner, :len(r['rx_headers'])] = r['rx_headers']
    status[11, 30:33] = 1
    arrays.update(status=status.reshape(3, 4, 40), tx_headers=tx_headers.reshape(3, 4, 4),
                  rx_headers=rx_headers.reshape(3, 4, 2))
    for name, a in meta.items():
        key = 'rank_prefix' if name == 'local_rank_prefix' else name
        arrays[key] = a.reshape(3, 4, -1).copy()
    arrays['precheck_result'] = np.broadcast_to(np.array([epoch, rhs, 0, 0], dtype='<f4'), (3, 4, 4)).copy()
    for name in ('ready_result', 'done_result'):
        arrays[name] = np.broadcast_to(np.array([12, 12*epoch, 12*rhs, 0], dtype='<f4'), (3, 4, 4)).copy()
    return arrays

def check_capture(actual, epoch, rhs, built):
    expected_arrays = terminal_arrays(epoch, rhs, built['schedule'], built['metadata'])
    need(set(actual) == set(expected_arrays), 'Closed complete terminal readback set')
    for name, want in expected_arrays.items():
        got = actual[name]
        need(isinstance(got, np.ndarray) and got.dtype == want.dtype and got.shape == want.shape, 'Exact dtype/shape '+name)
        need(got.tobytes() == want.tobytes(), 'Every saved bit '+name)
    return dict(status='PASS_SMALL_HALO_WORDS_AND_PROTOCOL_ONLY', epoch=epoch, rhs=rhs,
                numerical_solver_qualified=False, performance_claimed=False,
                native_execution_proven=False, outer_custody_required=True)

def build():
    # These reads bind the already completed structural screen, not a native result.
    pinned('large_plan'); pinned('large_result')
    s = schedule()
    meta, proof = load('screen').bitsets(s)
    meta['local_masks'] = meta['local_masks'].reshape(12, 3)
    meta['farther_masks'] = meta['farther_masks'].reshape(12, 4)
    meta['owner_tag'] = np.arange(12, dtype='<u4').reshape(12, 1)
    need(max(map(len, s.cols)) == 15, 'Fixed compact capacity')
    need(all(len(s.cols[o]) == 3 for o in (3, 7, 11)), 'Empty vertical column')
    dag = load('schedule').dependency_dag(s)
    return dict(metadata=meta, schedule=s, bitset_proof=proof, dependency_dag=dag,
                calls=[dict(epoch=e, rhs=r, arrays=terminal_arrays(e, r, s, meta), ledger=ledger(e, r, s))
                       for e, r in SEQUENCE])

def scan_packet(owner, sy, packet, epoch, rhs, meta):
    """Pure checked packet interpretation matching intended CSL scalar scan."""
    old = load('schedule')
    y = owner//4
    need(sy != y and 0 <= sy < 3, 'Foreign source band')
    count = int(meta['incoming_counts'][owner, sy if sy < y else sy-1])
    need(count > 0 and packet.dtype == np.dtype('u4') and packet.shape == (1+count*rhs,), 'Trusted nonempty extent')
    old.check_header(packet[0], epoch, sy, count, rhs)
    values = packet[1:].reshape(count, rhs)
    return load('screen').scan(meta['local_masks'][owner, sy:sy+1],
        meta['farther_masks'][owner, sy:sy+1], meta['local_rank_prefix'][owner, sy], values, 12)
