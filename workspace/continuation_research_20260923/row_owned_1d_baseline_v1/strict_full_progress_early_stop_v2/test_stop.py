import ast,unittest
import stop_owned as s
import observation as o

class StopTests(unittest.TestCase):
    def test_only_identity_block_and_presignal_recheck_change(self):
        m=s.adapted(o.APPINIT_COMMAND,o.DRIVER_COMMAND,o.DRIVER_CWD)
        original=s.PARENT.read_text();scope={'__file__':str(s.PARENT),'__name__':'source_only'}
        exec(compile(original,str(s.PARENT),'exec'),scope)
        restored=m.REMOTE.replace(s.replacement(o.APPINIT_COMMAND,o.DRIVER_COMMAND,o.DRIVER_CWD),s.OLD)
        restored=restored.replace('    exact_observed_tree() # Revalidate immediately before signalling only the owned SDK group.\n','')
        self.assertEqual(restored,scope['REMOTE'])
        self.assertEqual(m.SSH,scope['SSH']);self.assertEqual(m.CONTROL,scope['CONTROL'])
        self.assertEqual(m.HERE,s.HERE)
        ast.parse(m.REMOTE)
    def test_every_observed_identity_field_is_strict(self):
        wanted=dict(pid=23316,ppid=23289,pgid=23266,sid=23266,start_ticks=7095675)
        s.validate_identity(dict(wanted,state='S'),wanted)
        for field in wanted:
            bad=dict(wanted);bad[field]+=1
            with self.assertRaises(ValueError):s.validate_identity(bad,wanted)
    def test_namespace_not_arbitrary(self):
        for command,cwd in [('python other.py',o.DRIVER_CWD),(o.DRIVER_COMMAND,'/tmp')]:
            with self.assertRaises(ValueError):s.replacement(o.APPINIT_COMMAND,command,cwd)
    def test_exact_commands_and_no_publisher_signal(self):
        text=s.adapted(o.APPINIT_COMMAND,o.DRIVER_COMMAND,o.DRIVER_CWD).REMOTE
        self.assertIn(repr(s.PARENT_COMMAND),text);self.assertIn(repr(o.DRIVER_COMMAND),text)
        self.assertEqual(text.count('support.terminate_group('),1)
        self.assertIn("owner['pid'] not in members and supervisor['pid'] not in members",text)
        self.assertIn("observed['state']!='Z'",text)
        self.assertIn("os.readlink('/proc/'",text)
if __name__=='__main__':unittest.main()
