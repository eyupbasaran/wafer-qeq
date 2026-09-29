"""Read-only tests of changed full-build bindings/admission; no remote work."""
import types
import unittest
from pathlib import Path
import full_compile

class FullControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files=full_compile.artifacts()
        cls.monitor=types.ModuleType('probe_monitor_test')
        exec(compile(cls.files['host_admission.py'],'host_admission.py','exec'),cls.monitor.__dict__)
    def p(self,pid,ppid=1,comm='node',uid=1000,start=100,pgid=None):
        return dict(pid=pid,ppid=ppid,comm=comm,uid=uid,start_ticks=start,
                    pgid=pid if pgid is None else pgid)
    def base(self):return [self.p(1,0,'systemd',0),self.p(10,1,'python3',1000)]
    def test_exact_idle_services(self):
        records=self.base()+[self.p(pid,comm=comm,uid=uid,start=start)
                            for pid,start,uid,comm in self.monitor.INFRA_PINS]
        self.assertEqual(self.monitor.classify(records,10),[])
    def test_idle_service_children_not_exempt(self):
        records=self.base()+[self.p(860,639,'Runner.Listener',start=700),self.p(999,860,'Runner.Worker')]
        self.assertEqual([x['pid'] for x in self.monitor.classify(records,10)],[999])
    def test_reused_pid_not_exempt(self):
        self.assertEqual(len(self.monitor.classify(self.base()+[self.p(639,599,'node',start=647)],10)),1)
    def test_same_name_not_exempt(self):
        self.assertEqual(len(self.monitor.classify(self.base()+[self.p(999,1,'Runner.Listener')],10)),1)
    def test_foreign_scientific_root_process(self):
        self.assertEqual(len(self.monitor.classify(self.base()+[self.p(999,1,'python3',0)],10)),1)
    def test_only_own_compiler_group(self):
        records=self.base()+[self.p(20,10,'python3',start=200),self.p(21,20,'cslc',pgid=20)]
        self.assertEqual(self.monitor.classify(records,10,(20,200)),[])
        records.append(self.p(22,1,'cslc'))
        self.assertEqual([x['pid'] for x in self.monitor.classify(records,10,(20,200))],[22])
    def test_frozen_generated_bytes_and_current_target(self):
        for name,raw in self.files.items():self.assertEqual((full_compile.HERE/name).read_bytes(),raw)
        local=self.files['transport.generated.py'].decode()
        self.assertIn('ubuntu@13.60.34.91',local)
        self.assertNotIn('ubuntu@16.171.5.14',local)
        remote=self.files['remote_compile.py'].decode()
        self.assertIn(full_compile.CANDIDATE_SHA,remote)
        self.assertNotIn(full_compile.OLD_SHA,remote)
        self.assertEqual(remote.count('passed=support.command('),1)
        self.assertIn('args,2400,',remote)
        self.assertIn('qeq-checkpoint-probe-full-',remote)
    def test_boot_is_explicitly_pinned(self):
        self.assertIn(b'41b13af5-1e8d-451a-95b9-897015cb561b',self.files['host_admission.py'])
        self.assertIn(b'different boot',self.files['host_admission.py'])

if __name__=='__main__':unittest.main(verbosity=2)
