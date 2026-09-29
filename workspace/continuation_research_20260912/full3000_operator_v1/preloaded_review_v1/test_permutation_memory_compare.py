"""Pure local summary/specialization regressions; no SDK or transport."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import permutation_memory_compare as review


def fixture(saving):
    images = []
    for owner in range(1000):
        image = {key: 100 for key in review.FIELDS}
        image.update(owner=owner, low_memory_end=48000 + owner % 4 - saving,
                     matrix_declared_bytes=13686 - saving)
        images.append(image)
    return dict(images=images, summary=review.summarize(images),
                exact_initialized_bytes=sum(i['matrix_declared_bytes'] for i in images))


class CompareTests(unittest.TestCase):
    def test_measured_deltas_signs_and_totals(self):
        result = review.compare(fixture(0), fixture(4710))
        self.assertEqual(result['measured_max_static_end_change_bytes'], -4710)
        self.assertEqual(result['measured_minimum_headroom_gain_bytes'], 4710)
        self.assertEqual(result['measured_total_matrix_storage_reduction_bytes'], 4710000)
        self.assertEqual(result['maxima_change']['text_bytes'], 0)
        self.assertEqual(result['authored_coordinate_paired_delta_summary']['low_memory_end']['max'], -4710)

    def test_owner_pairing_independent_of_file_order(self):
        old, new = fixture(0), fixture(4710)
        wanted = review.compare(old, new)
        new['images'].reverse()
        self.assertEqual(review.compare(old, new), wanted)

    def test_incomplete_or_duplicate_owners_reject(self):
        with self.assertRaises(ValueError):
            review.summarize(fixture(0)['images'][:-1])
        broken = fixture(4710)
        broken['images'][-1]['owner'] = 0
        with self.assertRaises(ValueError):
            review.compare(fixture(0), broken)

    def test_candidate_parser_and_reference_pins(self):
        parser = review.load(review.BASE / 'permutation_storage_v1/elf_initializers.py',
                             review.NEW_INSPECTOR_SHA, 'test_permutation_memory_parser')
        self.assertEqual(parser.MATRIX['mat_vals_buf'], (1380, 'f4'))
        self.assertEqual(parser.MATRIX['mat_rows_buf'], (1380, 'u2'))
        self.assertEqual(sum(n * (4 if kind == 'f4' else 2) for n, kind in parser.MATRIX.values()), 8976)
        with self.assertRaises(ValueError):
            review.load(Path(__file__), '0' * 64, 'untrusted_review_test')


if __name__ == '__main__':
    unittest.main(verbosity=2)
