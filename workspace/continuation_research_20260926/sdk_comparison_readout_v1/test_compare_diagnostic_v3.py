"""Inherited local diagnostic tests plus exact producer-adaptation checks."""
import hashlib
import unittest
import compare as original
import compare_diagnostic_v2 as preserved
import compare_diagnostic_v3 as v
import test_compare_diagnostic_v2 as inherited
from test_compare import synthetic_release_in_memory

# Reuse the preserved six test bodies against the new adapter, in this process.
# Existing test sources and all real evidence remain unchanged.
inherited.v=v
inherited.c=v.c


class Tests(inherited.Tests):
    def test_07_only_native_lookup_text_changes(self):
        raw=v.V2_PATH.read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(),v.V2_SHA)
        before=("fixed['"+v.OLD_NATIVE_PATH+"']").encode()
        after=("fixed['"+v.NATIVE_PATH+"']").encode()
        self.assertEqual(v.adapted_source(raw).replace(after,before),raw)
        for name in ('classify','validate_quality','descriptive_comparisons'):
            self.assertEqual(getattr(v,name).__code__,getattr(preserved,name).__code__)
        for name in ('validate_release','ack_join','capture_metrics','ratio','span','original_inputs'):
            self.assertEqual(getattr(v.c,name).__code__,getattr(original,name).__code__)

    def test_08_only_native_producer_pin_changes(self):
        pins=dict(original.PINS)
        self.assertEqual(pins.pop(v.OLD_NATIVE_PATH),v.OLD_NATIVE_SHA)
        pins[v.NATIVE_PATH]=v.NATIVE_SHA
        self.assertEqual(v.c.PINS,pins)
        self.assertNotIn(v.OLD_NATIVE_PATH,v.c.PINS)
        self.assertEqual(v.base.__file__,str(v.HERE/'compare_diagnostic_v3.py'))

    def test_09_actual_new_producer_rejects_old_release_identity(self):
        raw=v.c.read(v.c.W/v.NATIVE_PATH,v.NATIVE_SHA,{})
        producer=v.c.ident(raw)
        release=synthetic_release_in_memory()
        release['audit_source']=producer
        v.c.validate_release(release,producer)
        release['audit_source']=v.c.ident(v.c.read(v.c.W/v.OLD_NATIVE_PATH,v.OLD_NATIVE_SHA,{}))
        with self.assertRaisesRegex(ValueError,'producer'):
            v.c.validate_release(release,producer)

    def test_10_changed_preserved_reader_is_rejected(self):
        with self.assertRaisesRegex(ValueError,'preserved'):
            v.adapted_source(v.V2_PATH.read_bytes()+b'\n')


if __name__=='__main__':unittest.main(verbosity=2)
