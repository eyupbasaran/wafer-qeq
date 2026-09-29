"""Synthetic state-machine tests. No SSH, subprocess, timer or poweroff calls."""
import unittest
from guard import initial, transition, DELAY, INSTANCE

GOOD = dict(instance_id=INSTANCE, shutdown_behavior='stop', verified_evidence='test-only fixture')
BAD = dict(instance_id=INSTANCE, shutdown_behavior='unverified', verified_evidence=None)
RECEIPT = 'a' * 64


class Tests(unittest.TestCase):
    def call(self, s, action='tick', now=10, busy=None, config=GOOD, boot='boot1', **values):
        return transition(s, config, boot, now, busy or [], action, values)

    def armed(self):
        s, fire = self.call(initial('boot1'), 'arm', receipt=RECEIPT)
        self.assertFalse(fire)
        return s

    def test_initial_never_shuts_down(self):
        s, fire = self.call(initial('boot1'), now=10**9)
        self.assertFalse(fire); self.assertFalse(s['requested'])

    def test_exact_30_minute_boundary(self):
        s = self.armed()
        self.assertEqual(s['deadline_uptime'], 10 + DELAY)
        self.assertFalse(self.call(s, now=10+DELAY-0.01)[1])
        final, fire = self.call(s, now=10+DELAY)
        self.assertTrue(fire); self.assertEqual(final['phase'], 'poweroff_requested')

    def test_unverified_or_terminate_never_fires(self):
        for config in [BAD, dict(GOOD, shutdown_behavior='terminate'), dict(GOOD, verified_evidence='')]:
            s, _ = self.call(initial('boot1'), 'arm', config=config, receipt=RECEIPT)
            s, fire = self.call(s, config=config, now=10**9)
            self.assertFalse(fire); self.assertIsNone(s['deadline_uptime'])

    def test_wrong_instance_blocked(self):
        s, fire = self.call(self.armed(), config=dict(GOOD, instance_id='wrong'), now=10**9)
        self.assertFalse(fire); self.assertIn('INSTANCE_MISMATCH', s['reason'])

    def test_job_lifecycle_requires_actual_ack(self):
        s, _ = self.call(initial('boot1'), 'begin', job='example')
        s, _ = self.call(s, 'finish', job='example', exit_code=0)
        self.assertFalse(self.call(s, now=10**9)[1])
        s, _ = self.call(s, 'received', job='example', receipt=RECEIPT, now=100)
        self.assertEqual(s['deadline_uptime'], 100+DELAY)

    def test_multiple_jobs_all_must_finish_and_ack(self):
        s = initial('boot1')
        for j in ['a', 'b']: s, _ = self.call(s, 'begin', job=j)
        s, _ = self.call(s, 'finish', job='a', exit_code=0)
        s, _ = self.call(s, 'received', job='a', receipt=RECEIPT)
        self.assertIsNone(s['deadline_uptime'])
        s, _ = self.call(s, 'finish', job='b', exit_code=1)
        s, _ = self.call(s, 'received', job='b', receipt=RECEIPT)
        self.assertIsNotNone(s['deadline_uptime'])

    def test_new_job_cancels_existing_deadline(self):
        s, _ = self.call(self.armed(), 'begin', job='new')
        self.assertFalse(s['requested']); self.assertIsNone(s['deadline_uptime'])

    def test_busy_process_restarts_full_delay(self):
        s, fire = self.call(self.armed(), now=2000, busy=['process:12:python3'])
        self.assertFalse(fire); self.assertIsNone(s['deadline_uptime'])
        s, fire = self.call(s, now=2100)
        self.assertFalse(fire); self.assertEqual(s['deadline_uptime'], 3900)

    def test_login_blocks(self):
        s, fire = self.call(self.armed(), now=2000, busy=['interactive_login'])
        self.assertFalse(fire); self.assertEqual(s['phase'], 'blocked')

    def test_cancel_is_sticky(self):
        s, _ = self.call(self.armed(), 'cancel')
        for now in [5000, 10000, 999999]:
            s, fire = self.call(s, now=now)
            self.assertFalse(fire); self.assertFalse(s['requested'])

    def test_reboot_disarms_old_timer_and_marks_jobs(self):
        s, fire = self.call(self.armed(), now=2000, boot='boot2')
        self.assertFalse(fire); self.assertIsNone(s['deadline_uptime']); self.assertFalse(s['requested'])
        s, _ = self.call(initial('boot1'), 'begin', job='a')
        s, _ = self.call(s, boot='boot2')
        self.assertEqual(s['jobs']['a']['phase'], 'interrupted')

    def test_status_does_not_fire(self):
        s, fire = self.call(self.armed(), 'status', now=99999)
        self.assertFalse(fire); self.assertEqual(s['phase'], 'countdown')

    def test_cannot_start_after_commit(self):
        s, _ = self.call(self.armed(), now=2000)
        with self.assertRaises(ValueError): self.call(s, 'begin', job='late')
        self.assertFalse(self.call(s, 'status')[1])

    def test_invalid_receipt_id_duplicate_or_early_ack(self):
        with self.assertRaises(ValueError): self.call(initial('boot1'), 'arm', receipt='x')
        with self.assertRaises(ValueError): self.call(initial('boot1'), 'begin', job='../bad')
        s, _ = self.call(initial('boot1'), 'begin', job='a')
        with self.assertRaises(ValueError): self.call(s, 'begin', job='a')
        with self.assertRaises(ValueError): self.call(s, 'received', job='a', receipt=RECEIPT)
        with self.assertRaises(ValueError): self.call(s, 'arm', receipt=RECEIPT)

    def test_no_input_mutation(self):
        s = initial('boot1')
        self.call(s, 'begin', job='a')
        self.assertEqual(s, initial('boot1'))


if __name__ == '__main__': unittest.main()
