"""Offline narrow-difference checks; never launch a transport."""
import ast
import unittest
import full_compile_v2 as c


class Tests(unittest.TestCase):
    def test_fresh_namespace_unchanged_science_and_supervisor(self):
        module=c.configure();files=module.artifacts()
        parent=c.load(c.BASE/'compile_control.py',c.PARENT_SHA,'test_original_compile')
        original=parent.configure_full().artifacts()
        for name,raw in files.items():
            ast.parse(raw)
            if name=='host_admission.py':continue
            reverted=raw.replace(b'qeq-checkpoint-trace2-full-20260922-attempt2-compile-',
                                 b'qeq-checkpoint-trace2-full-20260922-compile-')
            reverted=reverted.replace(b'qeq-checkpoint-trace2-full-attempt2-compile-',
                                      b'qeq-checkpoint-trace2-full-compile-')
            self.assertEqual(reverted,original[name])
        self.assertEqual(module.HERE,c.BASE/'full-compile-v2')
        self.assertIn(b'qeq-checkpoint-trace2-full-20260922-attempt2-compile-',files['transport.generated.py'])
        self.assertIn(b'qeq-checkpoint-trace2-full-attempt2-compile-',files['transport.generated.py'])
        self.assertIn(b'compile_seconds=2400',files['transport.generated.py'])
        self.assertEqual(files['process_support.py'],original['process_support.py'])
        self.assertEqual(files['inspect_elf.py'],original['inspect_elf.py'])
        self.assertEqual(module.CANDIDATE_SHA,'6fa932e2aa9ed4fce0a408e1eb2b0442663220ab98204576448ef5a9e0b584ff')

    def test_failed_attempt_custody_and_no_guard_job(self):
        c.verify_prior()


if __name__=='__main__':unittest.main(verbosity=2)
