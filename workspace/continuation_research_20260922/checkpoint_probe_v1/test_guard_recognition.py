"""Offline adversarial tests; never inspect real /proc or invoke the guard."""
import types
import unittest
from unittest.mock import patch
import guard_recognition as g
import full_compile

class File:
    def __init__(self,value): self.value=value
    def read_bytes(self): return self.value if isinstance(self.value,bytes) else self.value.encode()
    def read_text(self): return self.value.decode() if isinstance(self.value,bytes) else self.value
class Entry:
    def __init__(self,**changes):
        self.files={'cmdline':b'/sbin/init\0','cgroup':g.SERVICE_CGROUP+'\n',
                    'stat':'3329 (python3) R 1 '+'0 '*20,'status':'Uid:\t0\t0\t0\t0\n'}
        self.files.update(changes)
    def __truediv__(self,name): return File(self.files[name])

class RecognitionTests(unittest.TestCase):
    def check(self,entry=None,uid=0,comm='(python3)',guard=True,unit=True):
        def pinned(path,digest):return guard if path==g.GUARD_PATH else unit
        with patch.object(g,'_pinned_root_file',side_effect=pinned):
            return g.verified_guard_probe(entry or Entry(),uid,comm)
    def test_authenticated_preexec_service(self):self.assertTrue(self.check())
    def test_actual_guard_normal_and_wrapped(self):
        for name in ('python3','(python3)'):
            for suffix in (b'tick',b'status',b'--dry-run\0status'):
                e=Entry(cmdline=b'/usr/bin/python3\0'+g.GUARD_PATH.encode()+b'\0'+suffix+b'\0')
                with self.subTest(name=name,suffix=suffix):self.assertTrue(self.check(e,comm=name))
    def test_unrelated_root_python(self):
        self.assertFalse(self.check(Entry(cmdline=b'/usr/bin/python3\0other.py\0'),comm='python3'))
    def test_wrapped_unrelated_python(self):
        self.assertFalse(self.check(Entry(cmdline=b'/usr/bin/python3\0other.py\0')))
    def test_guard_mutation(self):self.assertFalse(self.check(guard=False))
    def test_unit_mutation(self):self.assertFalse(self.check(unit=False))
    def test_unprivileged_process(self):self.assertFalse(self.check(uid=1000))
    def test_wrong_cgroup(self):self.assertFalse(self.check(Entry(cgroup='0::/system.slice/other.service\n')))
    def test_cgroup_prefix_not_enough(self):self.assertFalse(self.check(Entry(cgroup=g.SERVICE_CGROUP+'-worker\n')))
    def test_wrong_parent(self):self.assertFalse(self.check(Entry(stat='3329 (python3) R 599 '+'0 '*20)))
    def test_changed_live_uid(self):self.assertFalse(self.check(Entry(status='Uid:\t1000\t1000\t1000\t1000\n')))
    def test_extra_init_argument(self):self.assertFalse(self.check(Entry(cmdline=b'/sbin/init\0extra\0')))
    def test_other_comm_not_exempt(self):self.assertFalse(self.check(comm='python3'))
    def test_root_guard_extra_argument(self):
        e=Entry(cmdline=b'/usr/bin/python3\0'+g.GUARD_PATH.encode()+b'\0tick\0extra\0')
        self.assertFalse(self.check(e))
    def test_foreign_worker_classification_still_blocks(self):
        scope={'__name__':'monitor'}
        exec(compile(full_compile.artifacts()['host_admission.py'],'monitor.py','exec'),scope)
        records=[dict(pid=1,ppid=0,pgid=1,uid=0,comm='systemd',start_ticks=1),
                 dict(pid=10,ppid=1,pgid=10,uid=1000,comm='python3',start_ticks=2),
                 dict(pid=20,ppid=1,pgid=20,uid=0,comm='python3',start_ticks=3,verified_guard_probe=False),
                 dict(pid=21,ppid=1,pgid=21,uid=0,comm='(python3)',start_ticks=4,verified_guard_probe=True)]
        self.assertEqual([p['pid'] for p in scope['classify'](records,10)],[20])

if __name__=='__main__':unittest.main(verbosity=2)
