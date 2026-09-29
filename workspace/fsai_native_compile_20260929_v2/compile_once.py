"""Fresh E3c controller derived from frozen E3b functions, never its main/job."""
import hashlib,json,sys,types
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
PREVIOUS=ROOT/'fsai_native_compile_20260929_v1'
ADAPTER_SHA='e364696a00bca204693344cb0c0e22e1392cd8eea006161d5a59b6e22b16e94c'
CANDIDATE_SHA='97f1dbb049228654399d5101dbadc393f8a1909f076187dfc4185342e4a13dba'
def derive():
    raw=(PREVIOUS/'compile_once.py').read_bytes()
    assert hashlib.sha256(raw).hexdigest()==ADAPTER_SHA
    src=raw.decode().rsplit("\nif __name__=='__main__':",1)[0]
    changes=[
        ("OUT=H/'compile-v1';CAND=H/'candidate-v1'", "OUT=H/'compile-v1';CAND=R/'fsai_native_compile_20260929_v1/candidate-v2'"),
        ('2026-09-29T22:57:57+00:00','2026-09-29T23:02:15+00:00'),
        ('2026-09-29T21:42:57+00:00','2026-09-29T21:49:15+00:00'),
        ("str(H/'test_source.py')", "str(R/'fsai_native_compile_20260929_v1/test_pointer_candidate_v2.py')"),
        ("raw=(CAND/'manifest.json').read_bytes();cm=json.loads(raw)",
         "raw=(CAND/'manifest.json').read_bytes();assert hashlib.sha256(raw).hexdigest()=='"+CANDIDATE_SHA+"';cm=json.loads(raw)"),
        ('/home/ubuntu/qeq-fsai-cho105-abi31-20260929-compile-v1','/home/ubuntu/qeq-fsai-cho105-abi31-20260929-compile-v2'),
        ('qeq-fsai-cho105-abi31-compile-v1-20260929','qeq-fsai-cho105-abi31-compile-v2-20260929')]
    for a,b in changes:
        assert src.count(a)==1,a
        src=src.replace(a,b)
    m=types.ModuleType('e3c_controller');m.__file__=str(Path(__file__).resolve())
    exec(compile(src,str(Path(__file__).resolve())+'::adapted','exec'),m.__dict__)
    return m
if __name__=='__main__':derive().main()
