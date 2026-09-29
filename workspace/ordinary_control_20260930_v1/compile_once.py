"""One bounded full ABI32 ordinary-control compilation; no runtime admission."""
import hashlib,types
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parent
CANDIDATE_SHA='844c131129c9c3aa19f7a752ecb8a4b2aca15fda7e3e06277d7deb3b5fd01344'
def once(s,a,b,n=1):
    assert s.count(a)==n,a
    return s.replace(a,b)
def derive():
    p=R/'fsai_native_compile_20260929_v1/compile_once.py';raw=p.read_bytes()
    assert hashlib.sha256(raw).hexdigest()=='e364696a00bca204693344cb0c0e22e1392cd8eea006161d5a59b6e22b16e94c'
    s=raw.decode().rsplit("\nif __name__=='__main__':",1)[0]
    for a,b,n in [
        ('2026-09-29T22:57:57+00:00','2026-09-30T00:15:00+00:00',1),
        ('2026-09-29T21:42:57+00:00','2026-09-29T23:02:00+00:00',1),
        ('fsai-cho-qualification-source-v1','cho105-sdk-ordinary-control-source-v1',2),
        ("cm['abi']==31 and cm['policy_id']==1","cm['abi']==32 and cm['policy_id']==2",1),
        ("candidate['abi']==31","candidate['abi']==32",1),
        ('len(actual)==80','len(actual)==44',1),('source_files=80','source_files=44',1),
        ('fsai-cho-qualification-compile-v1','cho105-ordinary-control-compile-v1',2),
        ("arm='sdk',accumulation_policy=1","arm='sdk',accumulation_policy=2",1),
        ('/home/ubuntu/qeq-fsai-cho105-abi31-20260929-compile-v1','/home/ubuntu/qeq-cho105-ordinary-abi32-20260930-compile-v1',1),
        ('qeq-fsai-cho105-abi31-compile-v1-20260929','qeq-cho105-ordinary-abi32-compile-v1-20260930',1),
        ("    for name in ('ABI.json','FACTOR_PAYLOAD.json'):files[name]=c.regular(CAND/name)\n",'',1),
        ("raw=(CAND/'manifest.json').read_bytes();cm=json.loads(raw)",
         "raw=(CAND/'manifest.json').read_bytes();assert hashlib.sha256(raw).hexdigest()=='"+CANDIDATE_SHA+"';cm=json.loads(raw)",1),
    ]:s=once(s,a,b,n)
    s=once(s,"    files['remote_compile.py']=remote.encode()",
        "    remote=replace(remote,\"'accumulation_policy': 1\",\"'accumulation_policy': 2\")\n"
        "    remote=replace(remote,\"candidate['policy_id']==m['accumulation_policy']==1\",\"candidate['policy_id']==m['accumulation_policy']==2\")\n"
        "    files['remote_compile.py']=remote.encode()")
    s=once(s,"        value=c.launch(OUT)",
        "        observed=json.loads((H/'prelaunch-v1/summary.json').read_text())\n"
        "        assert 0<=time.time()-observed['observed_epoch']<120,'Fresh prelaunch observation'\n"
        "        value=c.launch(OUT)")
    m=types.ModuleType('ordinary_one_shot_compiler');m.__file__=str(Path(__file__).resolve())
    exec(compile(s,str(Path(__file__).resolve())+'::derived','exec'),m.__dict__)
    return m
if __name__=='__main__':derive().main()
