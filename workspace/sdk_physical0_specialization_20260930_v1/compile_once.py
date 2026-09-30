"""One full-size physical0 compile; bounded custody, no runtime admission."""
import hashlib
from pathlib import Path
import types

H = Path(__file__).resolve().parent
R = H.parent
CANDIDATE_SHA = 'c77b7995db2d84fbe3d45e6d20241cee379dc55ace4f1811c5706791e6854162'


def once(s, old, new, count=1):
    assert s.count(old) == count, old
    return s.replace(old, new)


def derived_source():
    p = R / 'fsai_native_compile_20260929_v1/compile_once.py'
    raw = p.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == 'e364696a00bca204693344cb0c0e22e1392cd8eea006161d5a59b6e22b16e94c'
    s = raw.decode().rsplit("\nif __name__=='__main__':", 1)[0]
    for old, new, count in [
        ('2026-09-29T22:57:57+00:00', '2026-09-30T01:30:00+00:00', 1),
        ('2026-09-29T21:42:57+00:00', '2026-09-30T00:10:00+00:00', 1),
        ('continuation_research_20260928/selective_compile_selective_v1/retrieval-v1/retrieved/remote_compile.py',
         'continuation_research_20260928/sdk_pruned_compile_v2/retrieval-v1/retrieved/remote_compile.py', 1),
        ('0b2dffd759a772635ce447b0edd921d6a2474a29afc6fdf566d94c698a6eb44f',
         '1e274f18b55a8b8bca672962e4d2a4f986efcd1740212c45240bf69c7f09636a', 1),
        ('fsai-cho-qualification-source-v1', 'sdk-physical0-specialized-source-v1', 2),
        ("cm['abi']==31 and cm['policy_id']==1", "cm['abi']==28", 1),
        ('len(actual)==80', 'len(actual)==1009', 1),
        ('source_files=80', 'source_files=1009', 1),
        ('fsai-cho-qualification-compile-v1', 'sdk-physical0-specialized-compile-v1', 2),
        ("arm='sdk',accumulation_policy=1", "arm='sdk'", 1),
        ('/home/ubuntu/qeq-fsai-cho105-abi31-20260929-compile-v1',
         '/home/ubuntu/qeq-sdk3000-physical0-20260930-compile-v1', 1),
        ('qeq-fsai-cho105-abi31-compile-v1-20260929', 'qeq-sdk3000-physical0-compile-v1-20260930', 1),
        ("    for name in ('ABI.json','FACTOR_PAYLOAD.json'):files[name]=c.regular(CAND/name)\n", '', 1),
        ('len(packed)<2*1048576 and sum(map(len,files.values()))<4*1048576',
         'len(packed)<32*1048576 and sum(map(len,files.values()))<80*1048576', 1),
        ("raw=(CAND/'manifest.json').read_bytes();cm=json.loads(raw)",
         "raw=(CAND/'manifest.json').read_bytes();assert hashlib.sha256(raw).hexdigest()=='" + CANDIDATE_SHA + "';cm=json.loads(raw)", 1),
    ]:
        s = once(s, old, new, count)
    old = '''    remote=replace(remote,"m['schema']=='cho105-policy-compile-v1'","m['schema']=='sdk-physical0-specialized-compile-v1'")
    remote=replace(remote,"candidate['schema']=='cho105-sdk-resident-accumulation-policy-source-v1' and candidate['abi']==30","candidate['schema']=='sdk-physical0-specialized-source-v1' and candidate['abi']==31")'''
    new = '''    remote=replace(remote,"m['schema']=='operator3000-compile-v1'","m['schema']=='sdk-physical0-specialized-compile-v1'")
    remote=replace(remote,"        candidate=json.loads((ROOT/'candidate-manifest.json').read_bytes())",
        "        candidate=json.loads((ROOT/'candidate-manifest.json').read_bytes())\\n"
        "        need(candidate['schema']=='sdk-physical0-specialized-source-v1' and candidate['abi']==28,'Specialized source identity')\\n"
        "        need(ident(ROOT/'candidate-manifest.json')['sha256']==m['candidate_manifest_sha256'],'Exact candidate pin')")'''
    s = once(s, old, new)
    s = once(s, "        value=c.launch(OUT)",
        "        observed=json.loads((H/'prelaunch-v1/summary.json').read_text())\n"
        "        assert 0<=time.time()-observed['observed_epoch']<120,'Fresh prelaunch observation'\n"
        "        value=c.launch(OUT)")
    compile(s, str(Path(__file__).resolve())+'::derived', 'exec')
    return s


def derive():
    m = types.ModuleType('sdk_physical0_one_shot_compiler')
    m.__file__ = str(Path(__file__).resolve())
    exec(compile(derived_source(), m.__file__+'::derived', 'exec'), m.__dict__)
    return m


if __name__ == '__main__':
    derive().main()
