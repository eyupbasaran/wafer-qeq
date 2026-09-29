import unittest
import sdk_dwarf_once as m

class ProbeTests(unittest.TestCase):
    def test_syntax(self):
        compile(m.PROBE,'probe','exec'); compile(m.REMOTE,'remote','exec')
    def test_readonly_bind(self):
        self.assertEqual(m.REMOTE.count("f'{root}:{root},{old}:{old}:ro'"),2)
        self.assertIn('sdk-dwarf-probe-v1',m.REMOTE)
    def test_normal_decoder_only(self):
        self.assertIn('relocate_dwarf_sections=True,follow_links=False',m.PROBE)
        self.assertNotIn('relocate_dwarf_sections=False',m.PROBE)
        self.assertNotIn('SdkRuntime',m.PROBE)
        self.assertNotIn('subprocess.',m.PROBE[len(m.SUPPORT):])
        self.assertIn(m.OBJECT,m.PROBE)

if __name__=='__main__': unittest.main()
