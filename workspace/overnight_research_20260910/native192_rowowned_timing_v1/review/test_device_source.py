"""Compiler-free source/reversal and finite protocol model tests, no SDK import."""
from pathlib import Path
import re
import struct
import unittest

ROOT = Path(__file__).resolve().parents[1]
REL = Path('source/benchmarks/spmv-hypersparse/src')
OLD = ROOT.parent / 'native192_timing_v1' / REL
NEW = ROOT / REL
POISON = 0xdeadbeef
NATIVE_POISON = struct.unpack('<I', struct.pack('<f', -12345.25))[0]


def text(p):
    return p.read_text(encoding='utf-8')


def erase(s, name):
    pattern = rf'^[ \t]*// ROW-TRANSPOSE-{name}-BEGIN\n.*?^[ \t]*// ROW-TRANSPOSE-{name}-END\n'
    out, n = re.subn(pattern, '', s, flags=re.M | re.S)
    if n != 1:
        raise AssertionError((name, n))
    return out


def canonical(s):
    # Only blank-line multiplicity is normalized; all tokens/comments retained.
    return re.sub(r'\n{3,}', '\n\n', s)


def block(s, signature):
    start = s.index(signature)
    opening = s.index('{', start)
    depth = 1
    pos = opening + 1
    while depth:
        depth += (s[pos] == '{') - (s[pos] == '}')
        pos += 1
    return s[start:pos]


def reverse_kernel(s, old):
    ready = re.search(r'        if \(run_config\[1\] == 0\).*?        spmv_mod.spmv\(&x_tx_buf, &y_local_buf\);\n',
                      block(old, 'fn barrier_done()'), re.S).group(0)
    s, count = re.subn(r'        // ROW-TRANSPOSE-READY-BEGIN\n.*?        // ROW-TRANSPOSE-READY-END\n',
                      lambda _: ready, s, flags=re.S)
    assert count == 1
    for name in ('STATE', 'RESET', 'FUNCTIONS', 'BARRIERS', 'EXPORTS'):
        s = erase(s, name)
    s = s.replace('// TIMING-WRAPPER: principal192 resident timing with row-owned input conversion.',
                  '// TIMING-WRAPPER: native-layout principal192 resident timing, not redistribution.')
    s = s.replace('const bits: u32 = row_input_bits[j]; // ROW-TRANSPOSE: immutable host input',
                  'const bits: u32 = @bitcast(u32, x_tx_buf[j]);')
    s = s.replace('if (wrapper_phase == PRECHECK or wrapper_phase == TRANSPOSE_INIT or\n'
                  '        wrapper_phase == TRANSPOSE_BARRIER) { return; }',
                  'if (wrapper_phase == PRECHECK) { return; }')
    s = s.replace('    .f_external_completion = external_completion, // ROW-TRANSPOSE-HOOK\n', '')
    return canonical(s)


class PE:
    def __init__(self, x, y, epoch, mode):
        self.x, self.y, self.epoch, self.mode = x, y, epoch, mode
        self.row = tuple(0x3f800000 + (24*y+3*x+j)*1024 for j in range(3))
        self.native = [NATIVE_POISON]*3
        self.received = [POISON]*4
        self.status = [epoch, mode, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0]
        self.phase = 0
        self.wrapper = 'INIT'
        self.armed = False
        self.role = 0
        self.errors = 0
        self.old_callbacks = 0
        self.native_calls = 0

    def error(self):
        self.status[10] += 1
        self.errors += 1

    def begin(self):
        self.sent = self.recv = 0
        if self.x == self.y:
            self.role = 0
            self.join()
            return
        self.role = 1 if ((self.phase == 0 and self.x < self.y) or
                          (self.phase == 1 and self.x > self.y)) else 2
        self.wrapper = 'PAYLOAD'
        self.armed = True
        if self.role == 1:
            self.tx = [(self.epoch << 16) | (self.x+8*self.y), *self.row]
        else:
            self.received = [POISON]*4

    def complete(self, ar_state='DONE', packet=None):
        if ar_state != 'DONE' or self.wrapper != 'PAYLOAD':
            return False
        if not self.armed or self.phase > 1 or self.role not in (1, 2):
            self.error()
            return True
        self.armed = False
        self.status[9] += 1
        if self.status[9] != self.phase+1:
            self.error()
        if self.role == 1:
            self.sent = 1
            self.status[4] += 1
        else:
            # A size mismatch is a host/prospective fixed-sender gate. The CSL
            # receive API itself has no capacity or returned-length parameter.
            if packet is None or len(packet) != 4:
                raise ValueError('fixed packet size')
            self.received[:] = packet
            self.recv = 1
            self.status[5] += 1
            self.status[7] += 1
            valid = packet[0] == ((self.epoch << 16) | (self.y+8*self.x))
            valid &= all((v & 0x7f800000) != 0x7f800000 for v in packet[1:])
            if valid:
                self.native[:] = packet[1:]
                self.status[8] += 3
            else:
                self.error()
        self.join()
        return True

    def join(self):
        if self.armed:
            self.error()
        if self.phase == 1:
            diag = self.x == self.y
            if self.status[2:10] != [1, 1, int(not diag), int(not diag), int(diag),
                                     int(not diag), 3, 0 if diag else 2]:
                self.error()
        self.wrapper = 'BARRIER'


def simulate(epoch=2, mode=1, mutate=None):
    pes = {(x, y): PE(x, y, epoch, mode) for y in range(8) for x in range(8)}
    if not mode:
        return pes, []
    for (x,y), p in pes.items():
        if x == y:
            p.native[:] = p.row
            p.status[6], p.status[8] = 1, 3
    aggregates = []
    for phase in range(2):
        for p in pes.values():
            p.phase = phase
            p.begin()
        # Complete all receivers before sender callbacks: no tx-buffer reuse.
        for (x,y), p in pes.items():
            if p.role == 2:
                packet = list(pes[(y,x)].tx)
                if mutate:
                    packet = mutate(phase, x, y, packet)
                assert p.complete(packet=packet)
        for p in pes.values():
            if p.role == 1:
                assert p.complete()
        total = [sum(p.sent for p in pes.values()), sum(p.recv for p in pes.values()),
                 sum(p.errors for p in pes.values())]
        aggregates.append(total)
        for p in pes.values():
            assert p.wrapper == 'BARRIER' and not p.armed
            p.status[3] += 1
            if total != [28, 28, 0]:
                p.error()
            if phase == 1 and total == [28, 28, 0]:
                p.status[11] = 1
                p.native_calls = 1
    return pes, aggregates


class SourceGate(unittest.TestCase):
    def test_inventory_only_three_changes(self):
        before = {p.relative_to(OLD).as_posix(): p.read_bytes() for p in OLD.rglob('*.csl')}
        after = {p.relative_to(NEW).as_posix(): p.read_bytes() for p in NEW.rglob('*.csl')}
        self.assertEqual(set(before), set(after))
        self.assertEqual(len(before), 8)
        before_all = {p.relative_to(OLD.parents[2]).as_posix(): p.read_bytes()
                      for p in OLD.parents[2].rglob('*') if p.is_file()}
        after_all = {p.relative_to(NEW.parents[2]).as_posix(): p.read_bytes()
                     for p in NEW.parents[2].rglob('*') if p.is_file()}
        self.assertEqual(set(before_all), set(after_all))
        self.assertEqual(len(before_all), 13)
        self.assertEqual(sum(before_all[p] == after_all[p] for p in before_all), 10)
        self.assertEqual({p for p in before if before[p] != after[p]},
                         {'kernel.csl', 'layout.csl', 'third_party/cerebras_allreduce/pe.csl'})

    def test_collective_reversal_entire_source(self):
        path = 'third_party/cerebras_allreduce/pe.csl'
        s = erase(erase(text(NEW/path), 'HOOK-PARAM'), 'HOOK-DISPATCH')
        self.assertEqual(s, text(OLD/path))

    def test_layout_reversal_entire_source(self):
        self.assertEqual(erase(text(NEW/'layout.csl'), 'EXPORTS'), text(OLD/'layout.csl'))

    def test_kernel_reversal_entire_source(self):
        old = text(OLD/'kernel.csl')
        self.assertEqual(reverse_kernel(text(NEW/'kernel.csl'), old), canonical(old))

    def test_resource_and_callback_contract(self):
        k = text(NEW/'kernel.csl')
        ar = text(NEW/'third_party/cerebras_allreduce/pe.csl')
        self.assertIn('.input_queue_id = 2, .output_queue_id = 7', k)
        self.assertIn('.bank_id = 14', k)
        self.assertIn('const MP_COMPLETE: local_task_id = @get_local_task_id(22);', k)
        self.assertIn('if (cur_state == STATE_DONE) {\n        if (f_external_completion()) { return; }\n    }', ar)
        self.assertEqual(k.count('mp.send_message('), 1)
        self.assertEqual(k.count('mp.recv_message('), 1)
        self.assertIn('mp.send_message(py, px, transpose_tx_ptr, 4,', k)
        cb = block(k, 'fn external_completion()')
        self.assertLess(cb.index('transpose_armed = false'), cb.index('join_transpose_phase()'))
        join = block(k, 'fn join_transpose_phase()')
        self.assertLess(join.index('wrapper_phase = TRANSPOSE_BARRIER'), join.index('reduce_mod.allreduce'))
        self.assertIn('return true;', cb.split('join_transpose_phase();')[1])

    def test_timestamp_reads_unchanged(self):
        old = text(OLD/'kernel.csl'); new = text(NEW/'kernel.csl')
        self.assertEqual(re.findall(r'timestamp.get_timestamp\([^;]+;', old),
                         re.findall(r'timestamp.get_timestamp\([^;]+;', new))
        hook = block(new, 'fn before_root_broadcast()')
        self.assertLess(hook.index('TRANSPOSE_INIT'), hook.index('timestamp.get_timestamp'))

    def test_declared_new_arrays_and_bounds(self):
        k = text(NEW/'kernel.csl')
        specs = {'row_input_bits':3, 'transpose_status':12, 'transpose_init_result':3,
                 'transpose_phase_results':6, 'transpose_received':4, 'transpose_tx':4}
        for name, size in specs.items():
            self.assertRegex(k, rf'var {name} = @zeros\(\[{size}\](u32|f32)\);')
        self.assertEqual(sum(specs.values())*4, 128)
        self.assertLessEqual(64*65535, 2**24)
        self.assertEqual(max(3*p+j for p in range(2) for j in range(3)), 5)


class ProtocolGate(unittest.TestCase):
    def test_all192_mappings_sixepochs(self):
        for epoch, mode in ((1,0),(2,1),(3,1),(4,1),(5,1),(6,0)):
            pes, aggregate = simulate(epoch, mode)
            self.assertEqual(aggregate, [[28,28,0],[28,28,0]] if mode else [])
            for (x,y), p in pes.items():
                if not mode:
                    self.assertEqual(p.status, [epoch,0,1,0,0,0,0,0,0,0,0,0])
                    self.assertEqual(p.native, [NATIVE_POISON]*3)
                    continue
                self.assertEqual(p.native, list(pes[(y,x)].row))
                diag = x == y
                self.assertEqual(p.status, [epoch,1,1,2,int(not diag),int(not diag),int(diag),
                                            int(not diag),3,0 if diag else 2,0,1])
                self.assertEqual(p.native_calls, 1)
                if diag:
                    self.assertEqual(p.received, [POISON]*4)

    def test_role_disjointness_counts(self):
        for phase in range(2):
            sources={(x,y) for y in range(8) for x in range(8)
                     if (phase==0 and x<y) or (phase==1 and x>y)}
            sinks={(y,x) for x,y in sources}
            self.assertEqual(len(sources), 28)
            self.assertFalse(sources & sinks)
            self.assertEqual(len(sources|sinks), 56)

    def test_phase0_bad_tag_still_drains_phase1(self):
        def bad(phase,x,y,p):
            if phase==0 and (x,y)==(1,0): p[0] ^= 1
            return p
        pes, aggregates = simulate(mutate=bad)
        self.assertEqual([v[:2] for v in aggregates], [[28,28],[28,28]])
        self.assertTrue(all(p.native_calls==0 for p in pes.values()))
        self.assertTrue(all(p.status[3]==2 for p in pes.values()))
        self.assertEqual(pes[(1,0)].received[0], ((2<<16)|8)^1)

    def test_bad_epoch_source_nonfinite(self):
        for field, value in ((0, (3<<16)|8), (0,(2<<16)|9), (1,0x7f800000)):
            def bad(phase,x,y,p):
                if phase==0 and (x,y)==(1,0): p[field]=value
                return p
            pes, _ = simulate(mutate=bad)
            self.assertTrue(all(p.native_calls==0 for p in pes.values()))
            self.assertEqual(pes[(1,0)].native, [NATIVE_POISON]*3)

    def test_ordinary_collective_dispatch_has_no_sideeffects(self):
        p = PE(1,0,2,1)
        before = dict(p.__dict__)
        self.assertFalse(p.complete())
        self.assertEqual(p.__dict__, before)
        p.begin()
        before = dict(p.__dict__)
        self.assertFalse(p.complete(ar_state='ROW_REDUCE'))
        self.assertEqual(p.__dict__, before)

    def test_wrong_armed_state_is_rejected_no_stale_callback(self):
        p = PE(1,0,2,1); p.begin(); p.armed=False
        self.assertTrue(p.complete())
        self.assertEqual(p.errors,1)
        self.assertEqual(p.status[9],0)
        self.assertEqual(p.old_callbacks,0)

    def test_fixed_length_is_host_gate(self):
        for packet in ([],[1]*3,[1]*5):
            p = PE(1,0,2,1);p.begin()
            with self.assertRaisesRegex(ValueError,'fixed packet size'):
                p.complete(packet=packet)


if __name__ == '__main__':
    unittest.main(verbosity=2)
