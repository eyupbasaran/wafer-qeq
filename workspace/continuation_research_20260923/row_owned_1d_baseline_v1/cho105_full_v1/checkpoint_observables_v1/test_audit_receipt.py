import copy,sys,unittest
import audit_receipt as a

class Receipt(unittest.TestCase):
    def good(self):return dict(passed=True,known_terminated=True,returncode=0,failure=None,processes=1,limit_seconds=120,
        command=[sys.executable,'-B',str(a.p.HERE/'run.py'),'--plan-sha256',a.PLAN])
    def test_closed(self):a.closed_capture(self.good())
    def test_wrong_command_or_state(self):
        for key,value in [('passed',False),('known_terminated',False),('returncode',2),('failure','timeout'),('processes',2),('limit_seconds',121)]:
            c=self.good();c[key]=value
            with self.assertRaises(ValueError):a.closed_capture(c)
        c=self.good();c['command'][-1]='0'*64
        with self.assertRaises(ValueError):a.closed_capture(c)
    def test_independent_prefix_rejects_bad_counter(self):
        root=a.p.CHO/'centering_screen_v1';r=a.p.read(root/'case-v1/result.json');s=a.p.read(root/'auditv2/result-v1.json')['schedule']
        reported={'total_H':73,'logical_SUM_lanes':161,'prospective_paired_H_traversals':38,'prospective_paired_SUM_phases':88,'completed_updates':72}
        a.recheck_work(r['events'][3],s,reported)
        for key in reported:
            bad=dict(reported);bad[key]+=1
            with self.assertRaises(ValueError):a.recheck_work(r['events'][3],s,bad)

if __name__=='__main__':unittest.main()
