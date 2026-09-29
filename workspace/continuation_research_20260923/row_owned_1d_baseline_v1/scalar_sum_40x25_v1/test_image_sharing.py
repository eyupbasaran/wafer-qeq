"""Tiny shared-image admission cases; no ELF, compiler or SDK execution."""
import importlib.util,json,tempfile,types,unittest
from pathlib import Path
import image_sharing as p
import contract

class Tests(unittest.TestCase):
    def test_only_three_admission_edits_reversible(self):
        files=p.packet();parent=json.loads((p.PARENT/'manifest.json').read_text());m=json.loads(files['manifest.json'])
        text=files['driver.py'].decode()
        for a,b in reversed(p.EDITS):self.assertEqual(text.count(b),1);text=text.replace(b,a,1)
        self.assertEqual(text.encode(),(p.PARENT/'driver.py').read_bytes())
        self.assertEqual(m['sources'],parent['sources'])
        for n in files:
            if n not in ('manifest.json','driver.py'):self.assertEqual(files[n],(p.PARENT/n).read_bytes())
    def test_shared_one_and_full_images_allowed_zero_overflow_rejected(self):
        files=p.packet();mod=types.ModuleType('shared_driver');exec(compile(files['driver.py'],'shared','exec'),mod.__dict__)
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);build=root/'build';build.mkdir();(build/'out.json').write_text(json.dumps({'params':{'pcols':40,'prows':25}}))
            (build/'shared.elf').write_bytes(b'synthetic ELF identity only, external compiler gate required')
            candidate=root/'candidate.json';candidate.write_bytes(files['manifest.json']);m=json.loads(files['manifest.json'])
            for count in (1,8,1000,0,1001):
                op=dict(status=mod.COMPILE_STATUS,compile_invocations=1,runtime_sessions_requested=0,candidate_manifest_sha256=p.item(files['manifest.json'])['sha256'])
                memory=dict(stored_compute_images=count,max_low_memory_end=20000)
                (root/'operation.json').write_text(json.dumps(op));(root/'memory.json').write_text(json.dumps(memory))
                records={n:p.item((root/n).read_bytes()) for n in ('operation.json','memory.json')}
                records.update({'build/'+x.name:p.item(x.read_bytes()) for x in build.iterdir()})
                records.update({'source/'+n:w for n,w in m['sources'].items()});records['candidate-manifest.json']=p.item(files['manifest.json'])
                receipt=root/'receipt.json';receipt.write_text(json.dumps(dict(returncode=0,files=records)))
                args=(build,candidate,p.item(files['manifest.json'])['sha256'],receipt,p.item(receipt.read_bytes())['sha256'])
                if 1<=count<=1000:self.assertFalse(mod.preflight(*args)['native_execution_proven'])
                else:
                    with self.assertRaises(ValueError):mod.preflight(*args)
    def test_all_PE_array_auditor_unchanged(self):
        files=p.packet();self.assertEqual(files['contract.py'],(p.PARENT/'contract.py').read_bytes())
        self.assertEqual(files['source/kernel.csl'],(p.PARENT/'source/kernel.csl').read_bytes())
if __name__=='__main__':unittest.main(verbosity=2)
