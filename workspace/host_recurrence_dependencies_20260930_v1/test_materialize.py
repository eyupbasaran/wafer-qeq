"""Small synthetic packaging tests. No scientific input or remote access."""
import hashlib
from pathlib import Path
import stat
import tempfile
import unittest
import warnings
import zipfile
import materialize as m

class Tests(unittest.TestCase):
    def test_unsafe_names(self):
        for name in ('../escape','/absolute','a/../b','a//b','a\\b','C:ads','NUL.txt','a.','a/'):
            with self.subTest(name=name),self.assertRaises(ValueError):m.safe_name(name)

    def test_valid_name(self):
        self.assertEqual(str(m.safe_name('case/frame-1/trace.npz')),'case/frame-1/trace.npz')

    def test_duplicate_archive(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'test.zip'
            with warnings.catch_warnings():
                warnings.simplefilter('ignore',UserWarning)
                with zipfile.ZipFile(path,'x') as z:z.writestr('a',b'1');z.writestr('a',b'2')
            with zipfile.ZipFile(path) as z,self.assertRaises(ValueError):m.archive_index(z)

    def exercise(self, defect=None):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);repo=root/'repo';repo.mkdir();(repo/'a').write_bytes(b'git')
            path=root/'test.zip';info=zipfile.ZipInfo('nested/b')
            if defect=='symlink':info.external_attr=(stat.S_IFLNK|0o777)<<16
            with zipfile.ZipFile(path,'x') as z:z.writestr(info,b'zip')
            plan=[dict(path='a',source='a',kind='git',bytes=3,sha256=hashlib.sha256(b'git').hexdigest()),
                  dict(path='nested/b',archive='e1',kind='archive',bytes=3,sha256=hashlib.sha256(b'zip').hexdigest())]
            if defect=='hash':plan[1]['sha256']='0'*64
            if defect=='size':plan[1]['bytes']=2
            if defect=='collision':plan.append(dict(plan[0],path='A'))
            out=root/'out'
            if defect=='overwrite':out.mkdir();(out/'keep').write_bytes(b'old')
            with zipfile.ZipFile(path) as z:
                if defect:
                    with self.assertRaises(ValueError):m.restore_plan(plan,out,repo,{'e1':(z,m.archive_index(z))})
                    if defect=='overwrite':self.assertEqual((out/'keep').read_bytes(),b'old')
                else:
                    self.assertEqual(m.restore_plan(plan,out,repo,{'e1':(z,m.archive_index(z))}),{'git':1,'e1':1,'e2':0})
                    self.assertEqual((out/'nested/b').read_bytes(),b'zip')

    def test_exact_restore(self):self.exercise()
    def test_hash_rejection(self):self.exercise('hash')
    def test_size_rejection(self):self.exercise('size')
    def test_symlink_rejection(self):self.exercise('symlink')
    def test_case_collision(self):self.exercise('collision')
    def test_no_overwrite(self):self.exercise('overwrite')

if __name__=='__main__':unittest.main()
