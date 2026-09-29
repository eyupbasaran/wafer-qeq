"""New scope checks plus the unchanged all-owner static summary rules."""
import copy
import json
import unittest
import linked_audit as a


class ScopeTests(unittest.TestCase):
    def setUp(self):
        self.m = json.loads(a.read(a.HERE / 'candidate-full-v1/manifest.json'))
        self.mid = dict(sha256=a.MANIFEST_SHA)
        self.receipt = dict(job=a.JOB, returncode=0)
        self.p = dict(schema=a.PACKAGE_SCHEMA, remote_namespace=a.NAMESPACE, bounds=a.BOUNDS,
            params=self.m['params'], compile_invocations_max=1, runtime_sessions=0, scientific_entrypoints=0,
            candidate_manifest_sha256=a.MANIFEST_SHA, selected_owners=None, clock_source_lineage=self.m['clock_fix'],
            prior_receipt_sha256='9916f0e98d29055631d7a188908c9f45ff493b27f2d5e8bcab3bd3d3df4d6c1f',
            files={'remote_once.py': dict(sha256=a.RUNNER_SHA), 'clock_contract.py': dict(sha256=a.CONTRACT_SHA)})

    def test_exact_scope(self): a.check_scope(self.p, self.receipt, self.m, self.mid)

    def test_wrong_receipt_job(self):
        self.receipt['job'] = 'old-full-grid'
        with self.assertRaises(ValueError): a.check_scope(self.p, self.receipt, self.m, self.mid)

    def test_unsuccessful_operation(self):
        for value in (1, False, '0'):
            self.receipt['returncode'] = value
            with self.assertRaises(ValueError): a.check_scope(self.p, self.receipt, self.m, self.mid)

    def test_wrong_namespace_or_bound(self):
        for field, value in [('remote_namespace','/tmp/other'), ('bounds', dict(a.BOUNDS, compile_seconds=240))]:
            p = copy.deepcopy(self.p); p[field] = value
            with self.assertRaises(ValueError): a.check_scope(p, self.receipt, self.m, self.mid)

    def test_wrong_candidate_or_stub_selection(self):
        for field, value in [('candidate_manifest_sha256','0'*64), ('selected_owners',[0,1499])]:
            p = copy.deepcopy(self.p); p[field] = value
            with self.assertRaises(ValueError): a.check_scope(p, self.receipt, self.m, self.mid)

    def test_no_runtime_or_extra_compiler(self):
        for field, value in [('runtime_sessions',1), ('scientific_entrypoints',1), ('compile_invocations_max',2)]:
            p = copy.deepcopy(self.p); p[field] = value
            with self.assertRaises(ValueError): a.check_scope(p, self.receipt, self.m, self.mid)

    def test_wrong_lineage_or_producer(self):
        p = copy.deepcopy(self.p); p['clock_source_lineage']['timing_qualified'] = True
        with self.assertRaises(ValueError): a.check_scope(p, self.receipt, self.m, self.mid)
        p = copy.deepcopy(self.p); p['files']['remote_once.py']['sha256'] = '0'*64
        with self.assertRaises(ValueError): a.check_scope(p, self.receipt, self.m, self.mid)


class SummaryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.helper = a.tools()[2]

    def rows(self, endpoint=46976):
        return [dict(owner=i, static_end=endpoint, static_headroom=49152-endpoint,
                     reserve_pass=endpoint<=48128) for i in a.OWNERS]

    def test_all_owners_under_limit(self):
        r = a.summarize(self.helper, self.rows(), dict(images=self.rows()))
        self.assertEqual(r['status'], 'PASS_CLOCKFIX_FULLGRID1500_LINKED_STATIC_ONLY')
        self.assertFalse(r['timing_qualified']); self.assertFalse(r['dynamic_stack_proven'])

    def test_over_limit_fails(self):
        r = a.summarize(self.helper, self.rows(48129), dict(images=self.rows()))
        self.assertEqual(r['status'], 'FAIL_CLOCKFIX_FULLGRID1500_STATIC_RESERVE')

    def test_exact_limit_preserved(self):
        self.assertTrue(a.summarize(self.helper, self.rows(48128), dict(images=self.rows()))['all_owners_reserve_pass'])

    def test_missing_or_duplicate_owner_rejected(self):
        for rows in (self.rows()[:-1], self.rows()[:-1]+[self.rows()[0]]):
            with self.assertRaises(ValueError): a.summarize(self.helper, rows, dict(images=self.rows()))

    def test_inconsistent_reserve_or_headroom_rejected(self):
        for field, value in [('reserve_pass',False), ('static_headroom',9999)]:
            rows = self.rows(); rows[0][field] = value
            with self.assertRaises(ValueError): a.summarize(self.helper, rows, dict(images=self.rows()))

    def test_memory_comparison_is_same_owner(self):
        rows = self.rows(); rows[17].update(static_end=46972, static_headroom=2180)
        r = a.summarize(self.helper, rows, dict(images=self.rows()))
        self.assertEqual(r['parent_static_endpoint_comparison'][17]['delta_bytes'], -4)


if __name__ == '__main__': unittest.main()
