"""Host-only checks of immutable reuse and distinct v2 transport targets."""
import hashlib
import sys
import unittest
from unittest.mock import patch

import campaign_support as support


class SupportTests(unittest.TestCase):
    def test_runtime_reuse_is_exact(self):
        manifest = support.parent_manifest()
        for name in ('common.py','sdk_adapter.py','runtime_cli.py','run_campaign.py','memory_inspection.py','remote_ops.py'):
            self.assertEqual(hashlib.sha256(support.parent_bytes(name)).hexdigest(),manifest['files'][name]['sha256'])

    def test_fresh_targets_and_parent_unchanged(self):
        before = support.common.inventory(support.PARENT)
        value = support.transport()
        self.assertEqual(value.HERE,support.HERE)
        self.assertEqual(value.REMOTE,'/home/ubuntu/qeq-sdk-native-correctness-20260908-v2')
        self.assertEqual(value.PROBE.count(value.REMOTE),1)
        self.assertNotIn('qeq-sdk-native-correctness-20260908-v1',value.PROBE)
        self.assertEqual(value.SSH[-1],'ubuntu@13.48.56.68')
        self.assertIn('ConnectionAttempts=1',value.SSH)
        self.assertEqual(before,support.common.inventory(support.PARENT))

    def test_generated_remote_payloads_compile_without_execution(self):
        value = support.transport()
        for name in ('PROBE','DEPLOY','STATUS','RETRIEVE'):compile(getattr(value,name),name,'exec')

    def test_common_module_binding_restored(self):
        marker = object()
        with patch.dict(sys.modules,{'common':marker}):
            support.transport()
            self.assertIs(sys.modules['common'],marker)

    def test_manifest_pin_rejects_before_loading_code(self):
        with patch.object(support,'PARENT_SHA','0'*64):
            with self.assertRaisesRegex(ValueError,'manifest changed'):support.transport()

    def test_record_hash_rejects_modified_bytes(self):
        manifest = support.parent_manifest()
        manifest['files']['remote_ops.py']['sha256'] = '0'*64
        with patch.object(support,'parent_manifest',return_value=manifest):
            with self.assertRaisesRegex(ValueError,'Parent file changed'):support.transport()


if __name__ == '__main__':unittest.main()
