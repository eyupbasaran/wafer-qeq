"""Bounded CPU-only index/source audit; no numerical solver or remote execution."""
import hashlib
import json
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / 'review/source-range-audit-v1.json'

def unpack(values):
    result = np.empty(values.size * 2, dtype=np.uint32)
    result[0::2] = values & 65535
    result[1::2] = values >> 16
    return result

def phase(src, dst):
    d = src ^ dst
    assert d
    bit = (d & -d).bit_length() - 1
    return 2 * bit + ((src >> bit) & 1)

def main():
    manifest = json.loads((ROOT / 'host/evidence-v1/manifest.json').read_text())
    assert manifest['geometry'] == dict(width=40, height=25, owners=1000, rows_per_pe=3, phases=20, epoch=1)
    caps = manifest['capacities']
    assert caps == dict(K_MAX=1324, H_MAX=1101, SEND_GROUP_MAX=454, SEND_ENTRY_MAX=586, RECV_GROUP_MAX=454)
    files = {}
    old = ROOT.parent / 'generic_spmv_v1/device-evidence-v1/device'
    for file in (ROOT / 'device').rglob('*'):
        if file.is_file():
            relative = file.relative_to(ROOT / 'device')
            data = file.read_bytes()
            assert data == (old / relative).read_bytes()
            files[relative.as_posix()] = hashlib.sha256(data).hexdigest()
    with np.load(ROOT / 'host/evidence-v1/arrays.npz', allow_pickle=False) as archive:
        arrays = {name: archive[name] for name in archive.files if name.startswith('input_')}
        max_indices = {name: 0 for name in ('csr_entry', 'combined_slot', 'staged_word', 'send_entry', 'send_group', 'receive_group', 'receive_start_lane', 'halo_bitmap_word', 'group_bitmap_word')}
        batches = 0
        for owner in range(1000):
            k, h, sg, se, rg = map(int, arrays['input_config'][owner])
            assert k <= 1324 and h <= 1101 and sg <= 454 and se <= 586 and rg <= 454
            slots = unpack(arrays['input_csr_slot_packed'][owner])[:k]
            assert np.all(slots < 3 + h)
            peers = unpack(arrays['input_send_peer_packed'][owner])[:sg]
            recv = unpack(arrays['input_recv_group_owner_packed'][owner])[:rg]
            starts = unpack(arrays['input_recv_group_start_packed'][owner])[:rg + 1]
            assert starts[0] == 0 and starts[-1] == h
            assert np.all((starts[1:] > starts[:-1]) & (starts[1:] - starts[:-1] <= 3))
            assert np.all(recv < 1000) and owner not in recv and np.all(recv[1:] > recv[:-1])
            ptr = arrays['input_send_phase_ptr'][owner]
            receive_count = arrays['input_recv_phase_batches'][owner]
            for f in range(20):
                send_peers = peers[int(ptr[f]):int(ptr[f + 1])]
                expected_recv = sum(phase(int(peer), owner) == f for peer in recv)
                assert int(receive_count[f]) == expected_recv
                assert not (len(send_peers) and expected_recv)
                assert all(phase(owner, int(peer)) == f for peer in send_peers)
                batches += len(send_peers)
            entries = arrays['input_send_entry'][owner][:se]
            assert np.all((entries & 65535) < 3) and np.all((entries >> 16) >= 3) and np.all((entries >> 16) < 3000)
            for key, value in dict(csr_entry=k - 1, combined_slot=int(slots.max()), staged_word=2 * (3 + h) - 1,
                                   send_entry=se - 1, send_group=sg - 1, receive_group=rg - 1,
                                   receive_start_lane=rg, halo_bitmap_word=(h - 1) // 32,
                                   group_bitmap_word=(rg - 1) // 32).items():
                max_indices[key] = max(max_indices[key], value)
        assert batches == 236136
    # Enumerate all possible directed rank pairs, including unused fixture edges,
    # to exercise the non-power-of-two P=1000 phase formula independently.
    all_phases = set()
    for src in range(1000):
        for dst in range(1000):
            if src == dst:
                continue
            f = phase(src, dst)
            assert 0 <= f < 20
            bit, orientation = divmod(f, 2)
            assert ((src >> bit) & 1) == orientation
            assert ((dst >> bit) & 1) != orientation
            all_phases.add(f)
    h2d_words = sum(manifest['h2d_extents'].values())
    d2h_words = sum(row[0] for row in manifest['d2h_spec'].values())
    extra_words = 18 + 3 + 6  # TX/RX + collective + 3 arithmetic two-lane arrays.
    result = dict(status='PASS_SOURCE_AND_FIXED_INPUT_INDEX_AUDIT', source_hashes=files,
                  max_fixed_input_indices=max_indices, max_owner=999, phase_count=20,
                  max_i16_collective_product=20000, phase_power_max=1024,
                  complete_rank_pair_cases=999000, covered_phases=sorted(all_phases),
                  fixture_outgoing_batches_checked=batches,
                  array_ledger=dict(h2d_words=h2d_words, d2h_words=d2h_words, extra_scratch_words=extra_words,
                                    total_words=h2d_words+d2h_words+extra_words,
                                    total_bytes=4*(h2d_words+d2h_words+extra_words)),
                  exclusions='28 pointer aliases, 3 DSDs, 3 bool states, 1 i16 state, 7 u32 states, imported state, code, task tables, alignment, stack/spills.',
                  remaining_gate='Actual 1000-ELF static-memory check and one simulator execution; no compile/fit/performance claim from this local audit.')
    with OUT.open('x') as handle:
        json.dump(result, handle, indent=2)
    print(json.dumps(result, indent=2))

if __name__ == '__main__':
    main()
