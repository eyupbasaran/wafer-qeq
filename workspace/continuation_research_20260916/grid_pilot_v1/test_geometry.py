import unittest
import geometry as m


class GeometryTests(unittest.TestCase):
    def test_exact_cover_and_schedule(self):
        for w,h in ((40,25),(50,30),(100,30)):
            g=m.geometry(w,h); s=m.schedule(g)
            self.assertEqual(sum(s['phase_counts'])+len(s['fixed_points']),g['owners'])
            self.assertEqual(g['local_size']*g['owners'],3000)
            self.assertEqual(sorted(s['destination']),list(range(g['owners'])))
            self.assertEqual(len(s['params']),g['owners'])
    def test_old_schedule_regression(self):
        s=m.schedule(m.geometry(40,25))
        self.assertEqual(s['phase_counts'],[496,496,4])
        self.assertEqual(s['fixed_points'],[0,333,666,999])
    def test_tag_domains_do_not_overlap(self):
        for w,h in ((40,25),(50,30),(100,30)):
            g=m.geometry(w,h)
            values=[m.tag(g,e,k,o) for e in (1,65535) for k in range(1,1<<g['kind_bits']) for o in range(g['owners'])]
            self.assertEqual(len(values),len(set(values)))
            for v in values:
                self.assertIn(v>>16,(1,65535))
                self.assertLess(v&((1<<g['owner_bits'])-1),g['owners'])
    def test_reject_unreviewed_or_padded_shapes(self):
        for w,h in ((50,40),(60,50),(0,30),(40,30)):
            with self.assertRaises(ValueError): m.geometry(w,h)
    def test_tag_out_of_range(self):
        g=m.geometry(50,30)
        for values in ((0,1,0),(65536,1,0),(1,0,0),(1,32,0),(1,1,1500)):
            with self.assertRaises(ValueError):m.tag(g,*values)
    def test_generated_layout_has_no_runtime_arrays(self):
        raw=m.render_ownership(m.schedule(m.geometry(50,30))).decode()
        self.assertNotIn('@zeros',raw)
        self.assertIn('owner < 1500',raw)


if __name__=='__main__': unittest.main()
