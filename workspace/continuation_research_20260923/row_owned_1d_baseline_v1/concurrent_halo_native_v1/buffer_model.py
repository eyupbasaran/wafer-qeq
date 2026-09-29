"""Tiny four-buffer callback model; atomic rendezvous, not a hardware emulator."""
from collections import deque
import numpy as np
import fixture as f

class Model:
    def __init__(self, built=None):
        self.b = f.build() if built is None else built
        self.completed = 0

    def run(self, epoch, rhs, receive_first=False, header_fault=False):
        f.need(epoch == self.completed+1 and (epoch, rhs) in f.SEQUENCE, 'Exact planned epoch progression')
        s = self.b['schedule']; meta = self.b['metadata']; old = f.load('schedule')
        source = f.source(epoch, rhs)
        row = np.full((12, 12, 2), f.POISON, dtype='<u4')
        compact = np.full((12, 15, 2), f.POISON, dtype='<u4')
        row_seen = np.zeros((12, 12), dtype=bool); seen = np.zeros((12, 15), dtype=bool)
        tx = np.full((12, 2, 25), f.POISON, dtype='<u4'); rx = tx.copy()
        tx_live = np.zeros(12, dtype=bool); rx_live = np.zeros(12, dtype=bool)
        axis = [0]*12; stage = [0]*12; state = [[0, 0] for _ in range(12)]
        retired = [[False, False] for _ in range(12)]; descriptor = [[None]*4 for _ in range(12)]
        records = [dict(tx_posts=0, rx_posts=0, tx_words=0, rx_words=0,
            tx_skips=0, rx_skips=0, tx_headers=[], rx_headers=[], tx_completed=0, rx_completed=0) for _ in range(12)]
        queues = deque(); sends = {}; recvs = {}; events = 0; finished = 0; fault_used = False
        for o in range(12):
            x = o%4; row[o, 3*x:3*x+3, :rhs] = f.canonical(source[3*o:3*o+3, :rhs]); row_seen[o, 3*x:3*x+3] = True

        def store(o, slots, values):
            f.need(not seen[o, slots].any(), 'No duplicate compact writes')
            compact[o, slots, :rhs] = values; seen[o, slots] = True

        def prep(o):
            f.need(not tx_live[o] and not rx_live[o], 'Both streams retired before repacking')
            # All TX packing reads previous RX before either RX buffer is poisoned/rearmed.
            for direction in (0, 1):
                req = s.request(o, axis[o], stage[o], True, direction)
                descriptor[o][direction] = req
                if req is None: continue
                cols = req[2]; count = len(cols)
                if axis[o] == 0:
                    off = cols-(o//4)*12
                    f.need(row_seen[o, off].all(), 'Horizontal source has arrived')
                    tx[o, direction, :count*rhs] = row[o, off, :rhs].reshape(-1)
                else:
                    sy = int(cols[0])//12
                    tx[o, direction, 0] = old.packet_header(epoch, sy, count, rhs)
                    if sy == o//4:
                        f.need(row_seen[o].all(), 'Full physical row before vertical packet')
                        values = row[o, cols-sy*12, :rhs]
                    else:
                        incoming = int(meta['incoming_counts'][o, sy if sy < o//4 else sy-1])
                        _, _, values = f.scan_packet(o, sy, rx[o, direction, :1+incoming*rhs], epoch, rhs, meta)
                        f.need(values.shape == (count, rhs), 'Forward subset has exact outgoing extent')
                    tx[o, direction, 1:1+count*rhs] = values.reshape(-1)
            rx[o].fill(f.POISON)
            for direction in (0, 1): descriptor[o][2+direction] = s.request(o, axis[o], stage[o], False, direction)
            state[o] = [0, 0]; retired[o] = [False, False]
            queues.extend(((0, o, False), (1, o, False)))

        def issue(o, task, direction, req):
            nonlocal fault_used
            src, dst, cols = req; edge = (src, dst); own = sends if task == 0 else recvs
            f.need(edge not in own, 'At most one pending descriptor per edge')
            own[edge] = (o, axis[o], stage[o], direction, cols)
            if task == 0: tx_live[o] = True
            else: rx_live[o] = True
            if edge not in sends or edge not in recvs: return
            so, sa, sk, sd, sc = sends.pop(edge); ro, ra, rk, rd, rc = recvs.pop(edge)
            f.need(sa == ra and sk == rk and np.array_equal(sc, rc), 'Reciprocal message order/extent')
            n = len(sc)*rhs+sa
            rx[dst, rd, :n] = tx[src, sd, :n]
            if sa and header_fault and not fault_used:
                rx[dst, rd, 0] ^= np.uint32(1 << 14); fault_used = True
            callbacks = ((1, dst, True), (0, src, True)) if receive_first else ((0, src, True), (1, dst, True))
            queues.extend(callbacks)

        for owner in range(12): prep(owner)
        while queues:
            task, o, callback = queues.popleft(); events += 1
            f.need(events <= 2000, 'Bounded callback model')
            f.need(axis[o] in (0, 1), 'No post-terminal callback')
            if task < 2:
                f.need(not retired[o][task], 'No callback after stream retirement')
                key = 'tx' if task == 0 else 'rx'
                if callback:
                    live = tx_live if task == 0 else rx_live
                    f.need(live[o], 'Only actual posted transfers complete')
                    live[o] = False; records[o][key+'_completed'] += 1
                d = state[o][task]
                if d < 2:
                    state[o][task] += 1; req = descriptor[o][2*task+d]
                    if req is None:
                        records[o][key+'_skips'] += 1; queues.append((task, o, False))
                    else:
                        n = len(req[2])*rhs+axis[o]
                        records[o][key+'_posts'] += 1; records[o][key+'_words'] += n
                        if task == 0 and axis[o]: records[o]['tx_headers'].append(int(tx[o, d, 0]))
                        issue(o, task, d, req)
                else:
                    retired[o][task] = True
                    if all(retired[o]): queues.append((2, o, False))
            else:
                f.need(all(retired[o]) and not tx_live[o] and not rx_live[o], 'Both retired before scatter/prepare')
                for d in (0, 1):
                    req = descriptor[o][2+d]
                    if req is None: continue
                    cols = req[2]
                    if axis[o] == 0:
                        off = cols-(o//4)*12
                        f.need(not row_seen[o, off].any(), 'Row entries written once')
                        row[o, off, :rhs] = rx[o, d, :3*rhs].reshape(3, rhs); row_seen[o, off] = True
                    else:
                        packet = rx[o, d, :1+len(cols)*rhs]
                        slots, kept, _ = f.scan_packet(o, int(cols[0])//12, packet, epoch, rhs, meta)
                        records[o]['rx_headers'].append(int(packet[0])); store(o, slots, kept)
                stage[o] += 1
                if axis[o] == 0 and stage[o] == 3:
                    f.need(row_seen[o].all(), 'Complete row after three local stages')
                    sy = o//4; cols = np.flatnonzero(s.demand[o, sy*12:(sy+1)*12])
                    slots = np.arange(int(meta['local_rank_prefix'][o, sy]), int(meta['local_rank_prefix'][o, sy+1]))
                    store(o, slots, row[o, cols, :rhs]); axis[o] = 1; stage[o] = 0
                elif axis[o] == 1 and stage[o] == 2:
                    axis[o] = 2; finished += 1; continue
                prep(o)
        f.need(finished == 12 and not sends and not recvs and not tx_live.any() and not rx_live.any(), 'No live transfers at final boundary')
        expected = f.expected(epoch, rhs, s)
        f.need(np.array_equal(compact.reshape(3, 4, 30), expected['compact_bits']), 'All compact active/padding/lane bits')
        f.need(np.array_equal(row.reshape(3, 4, 24), expected['row_bits']), 'All physical row active/padding bits')
        want = f.ledger(epoch, rhs, s)
        for got, required in zip(records, want):
            f.need(all(got[k] == v for k, v in required.items()), 'Independent full message/header ledger')
            f.need(got['tx_completed'] == got['tx_posts'] and got['rx_completed'] == got['rx_posts'], 'Complete actual callback census')
        self.completed = epoch
        return dict(epoch=epoch, rhs=rhs, events=events, all_bits_equal=True, records=records,
                    atomic_rendezvous_only=True, finite_queue_liveness=False, native_execution=False)
