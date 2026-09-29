"""Fresh E3e one-shot compile control, adapted from exact preserved E3b source."""
import hashlib,types
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parent
P=R/'fsai_native_compile_20260929_v1/compile_once.py'
CANDIDATE_SHA='0cf7dacdef2e7db3cac7db07711a40ba8bd2af08b2765ca5478ca36de8ea578b'

def change(s,a,b,count=1):
    assert s.count(a)==count,a
    return s.replace(a,b)

def derive():
    raw=P.read_bytes()
    assert hashlib.sha256(raw).hexdigest()=='e364696a00bca204693344cb0c0e22e1392cd8eea006161d5a59b6e22b16e94c'
    s=raw.decode().rsplit("\nif __name__=='__main__':",1)[0]
    replacements=[
      ("OUT=H/'compile-v1';CAND=H/'candidate-v1'","OUT=H/'compile-v1';CAND=R/'fsai_compact_control_design_20260929_v1/candidate-v1'"),
      ('2026-09-29T22:57:57+00:00','2026-09-29T23:41:57+00:00'),
      ('2026-09-29T21:42:57+00:00','2026-09-29T22:28:57+00:00'),
      ("str(H/'test_source.py')","str(R/'fsai_compact_control_design_20260929_v1/test_design.py')"),
      ("raw=(CAND/'manifest.json').read_bytes();cm=json.loads(raw)",
       "raw=(CAND/'manifest.json').read_bytes();assert hashlib.sha256(raw).hexdigest()=='"+CANDIDATE_SHA+"';cm=json.loads(raw)"),
      ('/home/ubuntu/qeq-fsai-cho105-abi31-20260929-compile-v1','/home/ubuntu/qeq-fsai-cho105-abi31-20260929-compact-compile-v1'),
      ('qeq-fsai-cho105-abi31-compile-v1-20260929','qeq-fsai-cho105-abi31-compact-compile-v1-20260929')]
    for a,b in replacements:s=change(s,a,b)
    s=change(s,"    files['remote_compile.py']=remote.encode()",
        "    remote=replace(remote,\"'--max-parallelism=2']\",\"'--max-parallelism=2','--verbose']\")\n"
        "    files['remote_compile.py']=remote.encode()")
    s=change(s,"    code='manifest='+repr(manifest)",
        "    boot=replace(boot,\"temporary=name.startswith('tmp/') or any('simfab_traces' in v for v in PurePosixPath(name).parts)\",\"temporary=any('simfab_traces' in v for v in PurePosixPath(name).parts)\")\n"
        "    code='manifest='+repr(manifest)")
    s=change(s,"        value=c.launch(OUT)",
        "        observed=json.loads((H/'prelaunch-v1/summary.json').read_text())\n"
        "        assert 0<=time.time()-observed['observed_epoch']<120,'Fresh prelaunch observation'\n"
        "        value=c.launch(OUT)")
    m=types.ModuleType('e3e_compile_control');m.__file__=str(Path(__file__).resolve())
    exec(compile(s,str(Path(__file__).resolve())+'::derived','exec'),m.__dict__)
    return m

if __name__=='__main__':derive().main()
