import hashlib
from pathlib import Path
import re
import unittest
import compile_admission as old
import compile_admission_v2 as new

class ActualPinTests(unittest.TestCase):
    def test_all_named_source_pins_have_exact_SHA256_length(self):
        for name in ('REPLAY_SOURCE_SHA','REPLAY_TESTS_SHA','PARSER_SHA'):
            self.assertIsNotNone(re.fullmatch('[0-9a-f]{64}',getattr(new,name)),name)
    def test_every_named_source_pin_matches_actual_file(self):
        for path,sha in ((new.REPLAY_SOURCE,new.REPLAY_SOURCE_SHA),(new.REPLAY_TESTS,new.REPLAY_TESTS_SHA),(new.PARSER,new.PARSER_SHA)):
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(),sha,str(path))
    def test_only_parser_pin_changed(self):
        source=Path(old.__file__).read_text()
        corrected=source.replace("PARSER_SHA='"+old.PARSER_SHA+"'","PARSER_SHA='"+new.PARSER_SHA+"'")
        self.assertEqual(corrected,Path(new.__file__).read_text())
        self.assertNotEqual(old.PARSER_SHA,new.PARSER_SHA)

if __name__=='__main__':unittest.main()
