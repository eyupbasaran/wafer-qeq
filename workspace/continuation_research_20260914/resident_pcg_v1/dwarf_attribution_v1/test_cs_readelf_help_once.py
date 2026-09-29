import unittest
import cs_readelf_help_once as m

class HelpTests(unittest.TestCase):
    def test_syntax_and_single_help(self):
        compile(m.REMOTE,'remote','exec')
        self.assertIn("r=bounded([str(helper),'--help'],30,128*1024",m.REMOTE)
        self.assertNotIn("r=bounded([str(sdk/'cs_python')",m.REMOTE)
    def test_new_namespace(self):
        self.assertIn('qeq-resident-pcg-20260914-cs-readelf-help-v1',m.REMOTE)
        self.assertNotIn("root=P('/home/ubuntu/qeq-resident-pcg-20260914-sdk-elf-tools-v1')",m.REMOTE)
    def test_hardened_helper(self):
        self.assertIn('try:\n        sel=selectors.DefaultSelector()',m.SUPPORT)
        self.assertIn('if proc.poll() is None and not fault:',m.SUPPORT)
        self.assertIn('if sel is not None: sel.close()',m.SUPPORT)

if __name__=='__main__': unittest.main()
