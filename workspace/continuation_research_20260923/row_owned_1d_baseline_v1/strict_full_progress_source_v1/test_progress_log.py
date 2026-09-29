"""Synthetic marker parsing only: no SDK, solver or actual scientific products."""
import struct
import unittest
import progress_log as p


def log(events):
    return b''.join(f'@{i*10} PE(39,24): QFP R {e} {v}\n'.encode() for i,(e,v) in enumerate(events))


def eta_events(eta=4e-7):
    bits=struct.unpack('<I',struct.pack('<f',eta))[0]
    return [(6,bits&65535),(7,bits>>16)]


def one_update():
    return [(1,5),(2,2),(3,2),(4,1),(2,5),(3,5)]+eta_events()+[(5,5),(8,1),(9,1)]


class Tests(unittest.TestCase):
    def reject(self,events):
        with self.assertRaises(p.EvidenceError):p.parse_bytes(log(events))

    def test_terminal_is_not_a_solve(self):
        result=p.parse_bytes(log(one_update()))
        self.assertEqual(result['classification'],'TERMINAL_PRE_UNBLOCK_OBSERVED')
        self.assertEqual(result['observed_counts'],dict(H_launches=2,H_callbacks=2,Hp_callbacks=1,Hq_callbacks=1,updates=1,checkpoints=1))
        self.assertEqual(result['H_stages'][0]['instrumented_cycle_span'],10)
        for key in ('native_execution_proven','numerical_acceptance','readback_proven','performance_claimed','deadlock_proven'):
            self.assertIs(result[key],False)

    def test_every_valid_prefix_is_partial(self):
        events=one_update()
        for n in range(len(events)):
            result=p.parse_bytes(log(events[:n]))
            self.assertNotEqual(result['classification'],'TERMINAL_PRE_UNBLOCK_OBSERVED')
        self.assertEqual(p.parse_bytes(log(events[:2]))['active_H']['product'],'Hp')
        self.assertEqual(p.parse_bytes(log(events[:5]))['active_H']['product'],'Hq')

    def test_error_can_interrupt_between_markers(self):
        for prefix in ([(1,5)],[(1,5),(2,2),(3,2)],one_update()[:6]):
            result=p.parse_bytes(log(prefix+[(8,3),(9,3)]))
            self.assertEqual(result['terminal_pre_unblock']['value'],3)
        result=p.parse_bytes(log(one_update()[:-1]+[(9,3)]))
        self.assertEqual(result['terminal_pre_unblock']['value'],3)

    def test_restart_and_zero_rhs(self):
        prefix=one_update()[:-3]+[(5,4),(2,6),(3,6),(4,2)]
        result=p.parse_bytes(log(prefix));self.assertEqual(result['observed_counts']['updates'],2)
        zero=[(1,5),(2,3),(3,3)]+eta_events(0.)+[(5,5),(8,1),(9,1)]
        self.assertEqual(p.parse_bytes(log(zero))['observed_counts']['updates'],0)
        zero_bad=[(1,5),(2,3),(3,3)]+eta_events(1.)+[(5,7),(8,4),(9,4)]
        self.assertEqual(p.parse_bytes(log(zero_bad))['terminal_requested']['value'],4)

    def test_sequence_mutations_rejected(self):
        variants=[[(2,2)],[(1,5),(1,5)],[(1,4)],[(1,5),(2,4)],
          [(1,5),(2,2),(2,2)],[(1,5),(3,2)],[(1,5),(2,2),(3,3)],
          [(1,5),(2,2),(3,2),(4,2)],[(1,5),(2,2),(3,2),(2,4)],
          one_update()+[(8,1)],one_update()[:-1]+[(9,2)],[(1,5),(9,3)],
          one_update()[:6]+[(7,0)],one_update()[:6]+eta_events()+[(5,9)],
          one_update()[:6]+eta_events(1e-6)+[(5,5)],one_update()[:6]+eta_events()+[(5,6)],
          one_update()[:6]+eta_events()+[(5,7)],one_update()[:6]+eta_events()+[(5,4),(2,7)]]
        variants += [one_update()[:7]+[(8,3)],one_update()[:8]+[(8,3)],one_update()[:-2]+[(8,3)]]
        for events in variants:
            with self.subTest(events=events):self.reject(events)

    def test_eta_domain(self):
        for bits in (0x7f800000,0xff800000,0x7fc00000,0xbf800000,1):
            self.reject(one_update()[:6]+[(6,bits&65535),(7,bits>>16)])

    def test_cap_and_periodic_path(self):
        events=[(1,5)];epoch=count=0
        for update in range(1,201):
            epoch+=1;events += [(2,2*epoch),(3,2*epoch),(4,update)]
            if update%16==0 or update==200:
                epoch+=1;count+=1;events += [(2,2*epoch+1),(3,2*epoch+1)]+eta_events(1e-6)+[(5,4*count+(2 if update==200 else 0))]
        events += [(8,2),(9,2)]
        result=p.parse_bytes(log(events));self.assertEqual(result['observed_counts']['updates'],200)
        self.assertEqual(result['terminal_pre_unblock']['value'],2)
        bad=events[:events.index((4,16))+1]+[(2,34)]
        self.reject(bad)

    def test_full_normal_marker_bound(self):
        events=[(1,5)]
        for update in range(1,201):
            hp,hq=2*update-1,2*update
            events += [(2,2*hp),(3,2*hp),(4,update),(2,2*hq+1),(3,2*hq+1)]+eta_events(1e-6)+[(5,4*update+(2 if update==200 else 0))]
        events += [(8,2),(9,2)]
        self.assertEqual(len(events),1603)
        self.assertEqual(p.parse_bytes(log(events))['observed_counts']['H_callbacks'],400)

    def test_raw_grammar_and_bounds(self):
        bad=[b'QFP R 1 5\n',b'@0 QFP R 1 5',b'@0 QFP R 1 5 junk\n',
             b'@0 QFP R 1 5 QFP R 1 5\n',b'@0 QFP R 1 65536\n',b'@0 QFP R 10 1\n',
             b'@18446744073709551616 QFP R 1 5\n',b'x'*2048+b'\n',b'\xff\n',
             b'@10 QFP R 1 5\n@9 QFP R 2 2\n',b'x\n'*(p.MAX_BYTES//2+1)]
        for raw in bad:
            with self.subTest(raw=raw[:80]):
                with self.assertRaises(p.EvidenceError):p.parse_bytes(raw)
        self.assertEqual(p.parse_bytes(b'normal SDK line\n')['classification'],'NO_QFP_MARKERS')


if __name__=='__main__':unittest.main()
