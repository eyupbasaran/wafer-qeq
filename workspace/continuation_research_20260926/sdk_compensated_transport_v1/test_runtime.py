"""Retained synthetic custody suite plus new deadline/variant differential tests."""
from pathlib import Path
import hashlib

_HERE=Path(__file__).resolve().parent
_OLD=_HERE.parent/'sdk_bridge_runtime_tools_v1/test_custody.py'
if _OLD.is_symlink() or hashlib.sha256(_OLD.read_bytes()).hexdigest()!='6b4557a4ce01371d5e71b8f3873bf000de701694bce01ad3b014515d06f9d808':
    raise ValueError('Retained synthetic test source changed')
_text=_OLD.read_text()
_changes=[
    ('import adapter as a','import runtime_adapter as a'),
    ("a.WINDOW/'sdk_bridge_harness_v1'", "a.WINDOW/'sdk_compensated_numeric_review_v1/harness'"),
    ("a.WINDOW/'sdk_bridge_elf_audit_v1'/name", "a.WINDOW/'sdk_compensated_numeric_review_v1/elf'/name"),
    ("a.WINDOW/'sdk_bridge_harness_v1/contract.py'", "a.WINDOW/'sdk_compensated_numeric_review_v1/harness/contract.py'"),
]
for _before,_after in _changes:
    if _text.count(_before)!=1:raise ValueError('Nonunique retained test anchor')
    _text=_text.replace(_before,_after,1)
_text=_text.replace('sdk-ordinary-two-h-compile-admission-v1','sdk-parallel-neumaier-two-h-compile-admission-v1')
_text=_text.split("\nif __name__=='__main__':",1)[0]
exec(compile(_text,str(_OLD)+'::compensated','exec'),globals())

class ExtendedWindowTests(unittest.TestCase):
    def test_new_window_at_all_used_deadline_checks(self):
        self.assertEqual(a.DEADLINE,1790456400)
        self.assertIn('DEADLINE=1790456400',a.adapted_source())
        self.assertNotIn('DEADLINE=1790449200',a.adapted_source())
        self.assertIn("manifest['deadline_epoch']",a.bootstrap_source())
        remote=(a.HERE/'remote_runtime.py').read_text()
        self.assertIn("manifest['deadline_epoch']",remote)
        self.assertNotIn('1790449200',remote)
        self.assertNotIn('1790449200',a.bootstrap_source())

    def test_remote_supervisor_only_two_scope_labels_changed(self):
        now=(a.HERE/'remote_runtime.py').read_text()
        restored=now.replace('sdk-compensated3000-runtime-v1','sdk-bridge3000-runtime-v1')
        restored=restored.replace('PASS_SDK_COMPENSATED3000_TWO_H_READBACK_ONLY','PASS_SDK_BRIDGE3000_TWO_H_READBACK_ONLY')
        self.assertEqual(restored.strip(),(a.WINDOW/'sdk_bridge_runtime_tools_v1/remote_runtime.py').read_text().strip())

    def test_only_fresh_compiler_is_selected(self):
        self.assertEqual(a.DEPENDENCIES['sdk_compensated_transport_v1/compile_adapter.py'],
            '7061dc08ccdbf0f5ff9344bb06b34e31431cd7b1991b05f285b203b7feb83486')
        self.assertNotIn('sdk_bridge_compile_tools_v2/adapter.py',a.DEPENDENCIES)
        self.assertEqual(p.CANDIDATE_SHA,'b39b53aa8bfc5d5554ae3b8f6e8a60e800a7165513c34e8dbfb1cde993cb9c86')

    def test_same_runtime_reservation(self):
        b=a.bounds(3600)
        self.assertEqual(b['outer_seconds']+b['publication_margin_seconds'],4020)
        self.assertEqual(1680+b['outer_seconds']+b['publication_margin_seconds'],5700)
        self.assertEqual(a.DEADLINE-4020,1790452380)

if __name__=='__main__':unittest.main(verbosity=2)
