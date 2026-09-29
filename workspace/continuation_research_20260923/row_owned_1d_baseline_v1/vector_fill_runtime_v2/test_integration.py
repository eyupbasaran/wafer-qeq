"""Exact generated remote main tested only through forbidden-process mocks."""
from pathlib import Path
import hashlib
P=Path(__file__).resolve().parent.parent/'naive_hp_subphase_runtime_v2/test_integration.py'
raw=P.read_bytes()
assert hashlib.sha256(raw).hexdigest()=='735c42334061dc8249a80f0c39e1b4ef9e5e1a49dbceb06fc4f44b205d725086'
s=raw.decode()
old="""            self.assertFalse(p.COMPILE_BASE.joinpath('preparation.json').exists())
            with self.assertRaises(FileNotFoundError) as failure:p.compile_gate('a'*64)
            self.assertEqual(Path(failure.exception.filename),p.COMPILE_BASE/'preparation.json')"""
new="""            absent=p.BASE/'__synthetic_missing_vector_compile__'
            self.assertFalse(absent.exists())
            with mock.patch.object(p,'COMPILE_BASE',absent),mock.patch.object(p,'COMPILED',absent/'attempt-v1/retrieved'):
                with self.assertRaises(FileNotFoundError) as failure:p.compile_gate('a'*64)
            self.assertEqual(Path(failure.exception.filename),absent/'preparation.json')"""
assert s.count(old)==1
exec(compile(s.replace(old,new),str(P)+'#queue-independent-test','exec'),globals())
