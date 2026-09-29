"""Independent static routing replay for the block3 candidate; no native run."""
import json
from pathlib import Path
import unittest
import numpy as np
import prepare as p

HERE = Path(__file__).resolve().parent
CANDIDATE = HERE / 'candidate-v1'


class Prepared(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with np.load(CANDIDATE / 'fixture/initialization.npz', allow_pickle=False) as z:
            cls.z = {k: z[k].copy() for k in z.files}
        with np.load(p.FIXTURE / 'initialization.npz', allow_pickle=False) as z:
            cls.old = {k: z[k].copy() for k in z.files}

    def test_complete_matrix_ownership_and_input_identity(self):
        for name in ('csr_values', 'csr_columns_global', 'csr_rowptr', 'permutation_new_to_old', 'permutation_old_to_new'):
            self.assertEqual(self.z[name].tobytes(), self.old[name].tobytes())
        for name in ('inputs.npz', 'oracle-LOCAL-ONLY.npz'):
            self.assertEqual((CANDIDATE/'fixture'/name).read_bytes(), (p.FIXTURE/name).read_bytes())
        self.assertEqual(int(self.z['csr_rowptr'][:, -1].sum()), 1259670)

    def test_kernel_layout_and_collectives_unchanged(self):
        for name in ('kernel.csl', 'layout.csl', 'third_party/cerebras_allreduce/pe.csl', 'third_party/cerebras_allreduce/layout.csl'):
            self.assertEqual((CANDIDATE/'sparse/source'/name).read_bytes(), (p.PARENT/'source'/name).read_bytes())

    def test_source_and_initializer_manifests_closed(self):
        m = json.loads((CANDIDATE/'sparse/manifest.json').read_bytes())
        actual = {f.relative_to(CANDIDATE/'sparse/source').as_posix(): p.ident(f.read_bytes())
                  for f in (CANDIDATE/'sparse/source').rglob('*') if f.is_file()}
        self.assertEqual(actual, m['sources']); self.assertEqual(len(actual), 1004)
        self.assertEqual(len(m['initializers']), 11000)
        self.assertEqual(m['exports']['descriptor_words'], ['u16', 609])
        fixture = json.loads((CANDIDATE/'fixture/manifest.json').read_bytes())
        self.assertEqual(m['fixture'], p.ident((CANDIDATE/'fixture/initialization.npz').read_bytes()))
        for name, pin in fixture['arrays'].items():
            a = self.z[name]
            self.assertEqual(pin, dict(dtype=a.dtype.str, shape=list(a.shape), **p.ident(a.tobytes())))

    def test_every_CSR_reference_maps_back(self):
        z = self.z
        for owner in range(1000):
            n = int(z['csr_rowptr'][owner, -1])
            actual = z['compact_global_columns'][owner, z['csr_columns_compact'][owner, :n]]
            np.testing.assert_array_equal(actual, z['csr_columns_global'][owner, :n])

    def test_descriptor_driven_full_vertical_schedule(self):
        z = self.z
        compact = np.full_like(z['compact_global_columns'], 65535)
        written = np.zeros_like(compact, dtype='u1')

        def apply(owner, group, src, dst, counts=None):
            base = int(z['owner_descriptor_base'][owner])
            lo, hi = map(int, z['descriptor_offsets'][owner, group:group+2])
            total = 0
            for a, b, n in z['descriptors'][base+lo:base+hi]:
                a, b, n = int(a), int(b), int(n)
                self.assertGreater(n, 0)
                self.assertLessEqual(a+n, len(src)); self.assertLessEqual(b+n, len(dst))
                dst[b:b+n] = src[a:a+n]
                if counts is not None:
                    counts[b:b+n] += 1
                total += n
            return total

        edges = 0
        for owner in range(1000):
            y = owner // 40
            src = np.arange(120*y, 120*(y+1), dtype='u2')
            apply(owner, 0, src, compact[owner], written[owner])
        for x in range(40):
            for sy in range(25):
                origin = 40*sy+x
                row = np.arange(120*sy, 120*(sy+1), dtype='u2')
                for step, initial, out_index in ((1, 1, sy), (-1, 2, 25)):
                    packet = np.full(int(z['outgoing_counts'][origin, out_index]), 65535, dtype='u2')
                    self.assertEqual(apply(origin, initial, row, packet), len(packet))
                    y = sy + step
                    while 0 <= y < 25:
                        owner = 40*y+x
                        index = sy if sy < y else sy-1
                        self.assertEqual(len(packet), int(z['incoming_counts'][owner, index]))
                        self.assertTrue(np.all(packet < 3000))
                        apply(owner, 3+sy, packet, compact[owner], written[owner])
                        onward = np.full(int(z['outgoing_counts'][owner, sy]), 65535, dtype='u2')
                        self.assertEqual(apply(owner, 28+sy, packet, onward), len(onward))
                        packet = onward; y += step; edges += 1
                    self.assertEqual(len(packet), 0)
        self.assertEqual(edges, 24000)
        for owner in range(1000):
            n = int(z['compact_slots'][owner])
            np.testing.assert_array_equal(compact[owner], z['compact_global_columns'][owner])
            self.assertTrue(np.all(written[owner, :n] == 1))
            self.assertTrue(np.all(written[owner, n:] == 0))


if __name__ == '__main__':
    unittest.main()
