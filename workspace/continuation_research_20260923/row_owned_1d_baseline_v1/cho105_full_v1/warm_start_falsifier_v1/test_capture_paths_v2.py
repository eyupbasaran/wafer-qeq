"""Read-only actual watchdog joins and synthetic failures; no scientific audit."""
import copy,unittest
from pathlib import Path
import audit_capture_paths_v2 as a
class Tests(unittest.TestCase):
 def test_exact_two_readonly_bindings(self):
  rows=a.bindings();self.assertEqual(len(rows),2)
  for k,v in rows.items():self.assertEqual(a.identity(a.redirect(k,rows)),{n:v[n] for n in ('bytes','sha256')})
  p=a.HERE/'plan.json';self.assertEqual(a.redirect(p,rows),p)
 def test_actual_closures_reject_faults(self):
  for case in a.CAPTURES:
   original=a.prepare.read(a.HERE/(case+'-capture-v1')/'result.json');a.validate_capture(original,case)
   for key,value in [('known_terminated',False),('returncode',2),('failure','timeout'),('processes',2),('limit_seconds',240),('passed',False)]:
    c=copy.deepcopy(original);c[key]=value
    with self.assertRaises(ValueError):a.validate_capture(c,case)
   c=copy.deepcopy(original);c['command'][-1]='other-case'
   with self.assertRaises(ValueError):a.validate_capture(c,case)
 def test_adapter_builds_without_audit_or_source_edits(self):
  before={n:a.identity(a.HERE/n) for n in ('plan.json','audit_saved.py','audit-result-v1.json')};m,rows=a.build();q=m.projected_helper()
  case=next(iter(a.CAPTURES));expected=a.HERE/('capture-'+case+'-v1')/'result.json';self.assertEqual(q.read(expected),a.prepare.read(a.HERE/(case+'-capture-v1')/'result.json'))
  self.assertEqual(before,{n:a.identity(a.HERE/n) for n in before});self.assertEqual(m.identity(m.HERE/'plan.json')['sha256'],a.PLAN_SHA)
if __name__=='__main__':unittest.main(verbosity=2)
