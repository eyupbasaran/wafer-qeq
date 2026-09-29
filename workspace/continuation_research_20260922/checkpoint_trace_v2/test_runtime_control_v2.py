"""Repeat bounded runtime tests with the exact fresh full-compile binding."""
from pathlib import Path
import unittest

_parent=Path(__file__).resolve().with_name('test_runtime_control.py')
_text=_parent.read_text().replace('import runtime_builder as b','import runtime_builder_v2 as b')
_text=_text.replace("if __name__=='__main__':unittest.main(verbosity=2)", '')
exec(compile(_text,str(_parent),'exec'),globals())


class FreshCompileBindingTests(unittest.TestCase):
    def test_exact_corrected_compile_namespace(self):
        files=b.outputs('1'*64,'2'*64,'3'*64)
        self.assertIn(b'qeq-checkpoint-trace2-full-20260922-attempt2-compile-v1', files['launch_once.py'])
        self.assertNotIn(b'qeq-checkpoint-trace2-full-20260922-compile-v1', files['launch_once.py'])
        self.assertIn(b'qeq-checkpoint-trace2-full-attempt2-compile-v1-20260922', files['remote_once.py'])
        self.assertIn(b'full-compile-v2', files['launch_once.py'])
        self.assertNotIn(b'full-compile-v1', files['launch_once.py'])

    def test_runtime_attempt_still_fresh(self):
        self.assertFalse((b.BASE/'runtime_control_v1').exists())
        self.assertFalse((b.BASE/'probe_driver.py').exists())


if __name__=='__main__':unittest.main(verbosity=2)
