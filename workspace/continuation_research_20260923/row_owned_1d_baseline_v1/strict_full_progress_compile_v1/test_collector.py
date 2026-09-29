"""Read-only collector parsing/source tests; no connection or archive execution."""
import ast,json,unittest
import collector as c

class Tests(unittest.TestCase):
    def test_query_is_bounded_and_read_only(self):
        for wait in (0,900,1500):ast.parse(c.query('job','/home/ubuntu/fresh','a'*64,'b'*64,wait))
        for wait in (-1,1501,True):
            with self.assertRaises(ValueError):c.query('j','n','a','b',wait)
        for token in ('mkdir(','.chmod(',".open('x'",'Popen(',"['begin'","['finish'","['received'","['cancel'"):
            self.assertNotIn(token,c.REMOTE)
    def test_exact_two_frames(self):
        a,b=c.parse(b'EVIDENCE {"bytes":0}\nCOMPLETE {"job":"j"}\n')
        self.assertEqual(a,{'bytes':0});self.assertEqual(b,{'job':'j'})
        for raw in (b'COMPLETE {}\n',b'EVIDENCE {}\nCOMPLETE {}\nextra\n'):
            with self.assertRaises(ValueError):c.parse(raw)
    def test_sealed_process_and_receipt_order(self):
        self.assertIn('if not live(owner):raw=candidate',c.REMOTE)
        self.assertIn("entry['phase']=='awaiting_results'",c.REMOTE)
        self.assertIn("verify();need(guard()==state",c.REMOTE)
        self.assertIn("No closed complete receipt within read-only wait",c.REMOTE)
        self.assertIn('scientific_success_claimed=False',c.REMOTE)

if __name__=='__main__':unittest.main(verbosity=2)
