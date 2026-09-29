"""Local synthetic input/transport checks. No connection or source process."""
import ast
import hashlib
import io
import json
from pathlib import Path
import tarfile
import tempfile
import unittest
import launch_window as launch

class Tests(unittest.TestCase):
    def test_source_syntax(self):
        for path in (launch.HERE/'remote_window.py',launch.HERE/'launch_window.py'):
            compile(path.read_text(),str(path),'exec')

    def test_exact_derivation_and_window(self):
        derive,expected=launch.load_remote()
        original=(launch.SOURCE/'in.water.qeq').read_bytes()
        stock=derive(original).decode();export=derive(original,True).decode()
        self.assertEqual(stock.replace('qeq/reaxff ','qeq/reaxff/export '),export)
        self.assertIn('variable capture equal "ternary(step<997,997,step+1)"',stock)
        self.assertEqual([l.split() for l in stock.splitlines() if l.split()[:1]==['run']],[['run','1016']])
        self.assertIn('velocity all create 300.0 4928459 rot yes dist gaussian',stock)
        times=[0];step=0
        while step<1016:
            step=997 if step<997 else step+1;times.append(step)
        self.assertEqual(times,[0,*range(997,1017)])
        with self.assertRaises(ValueError):derive(original.replace(b'run 20',b'run 21'))

    def test_payload_identity(self):
        p=launch.make_payload()
        self.assertEqual(p['protocol']['frames'],list(range(997,1017)))
        self.assertEqual(len(p['files']),9)

    def archive(self,path,entries):
        with tarfile.open(path,'w:gz') as t:
            for name,data in entries:
                i=tarfile.TarInfo(name);i.size=len(data);t.addfile(i,io.BytesIO(data))

    def test_good_manifest_and_no_clobber(self):
        with tempfile.TemporaryDirectory() as temp:
            p=Path(temp);data=b'example\n'
            manifest={'stock/state.dump':dict(size=len(data),sha256=hashlib.sha256(data).hexdigest())}
            self.archive(p/'in.gz',[('stock/state.dump',data),('manifest.json',json.dumps(manifest).encode())])
            result=launch.unpack(p/'in.gz',p/'out');self.assertEqual(result['files'],2)
            with self.assertRaises(FileExistsError):launch.unpack(p/'in.gz',p/'out')

    def test_path_and_hash_rejection(self):
        with tempfile.TemporaryDirectory() as temp:
            p=Path(temp)
            for index,name in enumerate(('../escape','/absolute','C:/drive','foo\\bar')):
                archive=p/(str(index)+'.gz');self.archive(archive,[(name,b'bad')])
                with self.assertRaises(ValueError):launch.unpack(archive,p/('out'+str(index)))
            self.archive(p/'bad.gz',[('stock/a',b'x'),('manifest.json',b'{"stock/a":{"size":1,"sha256":"bad"}}')])
            with self.assertRaises(ValueError):launch.unpack(p/'bad.gz',p/'badout')

    def test_bounded_transport_structure(self):
        tree=ast.parse((launch.HERE/'launch_window.py').read_text())
        calls=[n for n in ast.walk(tree) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr=='Popen']
        self.assertEqual(len(calls),1)
        text=(launch.HERE/'remote_window.py').read_text()
        self.assertNotIn('tar.add(',text)
        self.assertIn("'ConnectionAttempts=1'",(launch.HERE/'launch_window.py').read_text())

if __name__=='__main__':unittest.main(verbosity=2)
