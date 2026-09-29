"""Local paired-transport tests; no launch, network, or compiler."""
import io
from pathlib import Path
import sys
import tarfile
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parent))
import probe_once as p

def archive(names,link=False):
    out=io.BytesIO()
    with tarfile.open(fileobj=out,mode='w:gz') as tar:
        for name in names:
            member=tarfile.TarInfo(name)
            if link:
                member.type=tarfile.SYMTYPE;member.linkname='outside'
                tar.addfile(member)
            else:
                member.size=1;tar.addfile(member,io.BytesIO(b'x'))
    return out.getvalue()

class TransportTests(unittest.TestCase):
    def test_bootstrap_bounds_and_handoff(self):
        code=p.bootstrap()
        self.assertIn('len(files)<=8192',code)
        self.assertIn('<=512*1024*1024',code)
        self.assertIn('<=192*1024*1024',code)
        self.assertLess(code.index("guard+['begin',job]"),code.index("guard+['received',prior_job"))
        self.assertIn("['baseline','pilot']",code)
        self.assertIn("operation['runtime_sessions_requested']==0",code)
        self.assertIn('child.wait(timeout=720)',code)

    def test_frozen_baseline(self):
        footprints=p.baseline_footprints()
        self.assertEqual({int(k):v['static_end'] for k,v in footprints.items()},
                         {0:41648,41:43392,519:43616,999:42256})

    def test_prior_receipt(self):
        self.assertEqual(p.prior()['receipt'],p.PRIOR_RECEIPT)

    def test_new_return_count_accepts_pair(self):
        with tempfile.TemporaryDirectory() as d:
            target=Path(d)/'out'
            p.unpack_evidence(archive([f'a/{i}' for i in range(4210)]),target)
            self.assertEqual(sum(f.is_file() for f in target.rglob('*')),4210)

    def test_excessive_return_count_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            target=Path(d)/'out'
            with self.assertRaises(ValueError):
                p.unpack_evidence(archive([str(i) for i in range(8194)]),target)
            self.assertFalse(target.exists())

    def test_unsafe_duplicate_and_link_rejected(self):
        for names,link in [(['../out'],False),(['/out'],False),(['a','a'],False),(['a'],True)]:
            with self.subTest(names=names,link=link),tempfile.TemporaryDirectory() as d:
                target=Path(d)/'out'
                with self.assertRaises(ValueError):p.unpack_evidence(archive(names,link),target)
                self.assertFalse(target.exists())

    def test_no_clobber(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(FileExistsError):p.unpack_evidence(archive(['a']),Path(d))
            self.assertEqual(list(Path(d).iterdir()),[])

if __name__=='__main__':unittest.main()
