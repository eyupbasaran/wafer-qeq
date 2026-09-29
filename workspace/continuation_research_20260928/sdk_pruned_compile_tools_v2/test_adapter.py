"""Source-only tests; inherit blocked-network v1 tests, add exact v2 bounds."""
import hashlib
from pathlib import Path

_V1 = Path(__file__).resolve().parent.parent/'sdk_pruned_compile_tools_v1/test_adapter.py'
_PIN = 'e9c550429838e3bc74fd521c7c730d3e80f5445e84200477eea382c4acbe6303'
_raw = _V1.read_bytes()
if _V1.is_symlink() or hashlib.sha256(_raw).hexdigest() != _PIN:
    raise ValueError('Preserved v1 test source changed')
_code = _raw.decode().split("\nif __name__=='__main__':", 1)[0]
_before = 'time.time()+1680<c.DEADLINE'
if _code.count(_before) != 1:
    raise ValueError('Exact old reservation test anchor')
_code = _code.replace(_before, 'time.time()+2400<c.DEADLINE', 1)
_code = _code.replace("namespace='/home/ubuntu/qeq-sdkresident3000-pruned-20260928-compile-v1'",
                      "namespace='/home/ubuntu/qeq-sdkresident3000-pruned-20260928-compile-v2'")
exec(compile(_code, str(_V1)+'::bounded-v2', 'exec'), globals())


class BoundTests(AdapterTests):
    def test_full_reservation_sum_and_remote_publication_limit(self):
        self.assertEqual(self.a.WHOLE_RESERVATION_SECONDS,2400)
        self.assertEqual(sum(self.a.BOUND_SECONDS.values()),2400)
        self.assertEqual(self.a.BOUND_SECONDS['two_owned_group_terminations'],42)
        code=self.a.bounded_bootstrap(self.c);ast.parse(code)
        self.assertIn("time.time()+2400<manifest['deadline_epoch']",code)
        self.assertIn('signal.setitimer(signal.ITIMER_REAL,min(120,remaining))',code)
        self.assertNotIn('signal.setitimer(signal.ITIMER_REAL,remaining)',code)
        self.assertIn('child.wait(timeout=1440)',code)
        old=(self.a.BASE/'bootstrap.py').read_text()
        restored=code.replace("time.time()+2400<manifest['deadline_epoch'],'Full compile/retrieval/ACK reservation fits deadline'",
                              "time.time()+1680<manifest['deadline_epoch'],'Compilation and publication fit deadline'")
        restored=restored.replace('signal.setitimer(signal.ITIMER_REAL,min(120,remaining))',
                                  'signal.setitimer(signal.ITIMER_REAL,remaining)')
        self.assertEqual(restored,old)

    def test_v2_exclusive_namespace_and_cli_default(self):
        code=self.a.adapted_source()
        self.assertIn("c.need(version=='v2'",code)
        self.assertIn("p.add_argument('--version',default='v2')",code)
        p=self.mock_prepared()
        p['manifest']['namespace']='/home/ubuntu/qeq-sdkresident3000-pruned-20260928-compile-v1'
        with patch.object(self.c,'prepared',return_value=p),self.assertRaisesRegex(ValueError,'Separate SDK namespace'):
            self.a.prepared(self.c,HERE/'NOT_CREATED')


if __name__=='__main__':
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(BoundTests)
    result=unittest.TextTestRunner(verbosity=2).run(suite)
    raise SystemExit(0 if result.wasSuccessful() else 1)
