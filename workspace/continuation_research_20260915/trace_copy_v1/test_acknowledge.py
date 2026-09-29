import ast,unittest
from unittest.mock import patch
import acknowledge_once as a
class Tests(unittest.TestCase):
    def test_verified_complete_local_receipt(self):
        with patch.object(a.subprocess,'run',side_effect=AssertionError('No network')):
            proof=a.verify_local()
        self.assertEqual(proof['receipt_sha256'],a.RECEIPT)
        self.assertEqual(proof['files'],1053)
    def test_remote_calls_are_status_received_cancel(self):
        compile(a.REMOTE,'ack','exec')
        calls=[n for n in ast.walk(ast.parse(a.REMOTE)) if isinstance(n,ast.Call)
            and isinstance(n.func,ast.Attribute) and isinstance(n.func.value,ast.Name) and n.func.value.id=='subprocess']
        self.assertEqual(len(calls),3)
        self.assertTrue(all(n.func.attr=='check_output' for n in calls))
        self.assertEqual(a.REMOTE.count("cmd+['received',job,'--receipt',expected]"),1)
        self.assertEqual(a.REMOTE.count("cmd+['cancel']"),1)
        self.assertLess(a.REMOTE.index("cmd+['received'"),a.REMOTE.index("cmd+['cancel'"))
        self.assertIn("cancelled['state']['jobs']==after['state']['jobs']",a.REMOTE)
        self.assertIn("cancelled['state']['requested'] is False",a.REMOTE)
        for text in ('systemctl','SdkRuntime','support.command(','.unlink(','.rename(',"['arm'","['begin'"):
            self.assertNotIn(text,a.REMOTE)
    def test_one_ssh_and_exact_address(self):
        raw=(a.HERE/'acknowledge_once.py').read_text()
        calls=[n for n in ast.walk(ast.parse(raw)) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute)
            and isinstance(n.func.value,ast.Name) and n.func.value.id=='subprocess' and n.func.attr=='run']
        self.assertEqual(len(calls),1)
        self.assertEqual(a.launch.SSH[-2],'ubuntu@13.60.227.158')
        self.assertIn('ConnectionAttempts=1',a.launch.SSH)
if __name__=='__main__':unittest.main(verbosity=2)
