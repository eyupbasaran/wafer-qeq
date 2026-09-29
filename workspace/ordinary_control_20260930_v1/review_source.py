"""Capture local extension checks and bind the unchanged reviewed parent."""
from datetime import datetime,timezone
import hashlib,json,subprocess,sys
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parent
def ident(p):
    b=p.read_bytes();return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def save(p,x):
    with p.open('x',encoding='utf8') as f:json.dump(x,f,indent=2);f.write('\n')
def main():
    out=H/'source-review-v1';out.mkdir()
    old=R/'continuation_research_20260928/selective_accumulation_review_v1/source-review-v1.json'
    assert ident(old)['sha256']=='a71babaf38811cea398f2726d0ad8771fb08b507fa7d22f1ee8018a3bfb2d64e'
    review=json.loads(old.read_bytes());assert review['status']=='PASS_INDEPENDENT_SOURCE_ONLY'
    assert len(review['checks'])==15 and all(v is True for v in review['checks'].values())
    pm=json.loads((R/'continuation_research_20260928/selective_accumulation_v1/candidate-selective-v1/manifest.json').read_bytes())
    assert review['common_source_inventory']==pm['sources']
    tests={}
    for script,count in [('test_source.py',8),('test_compile_adapter.py',6)]:
        cmd=[sys.executable,'-B',str(H/script)]
        save(out/(script+'.intent.json'),dict(command=cmd,timeout_seconds=60,remote_actions=0))
        with (out/(script+'.stdout')).open('xb') as stdout,(out/(script+'.stderr')).open('xb') as stderr:
            p=subprocess.run(cmd,cwd=R,stdout=stdout,stderr=stderr,timeout=60)
        save(out/(script+'.result.json'),dict(returncode=p.returncode,stdout=ident(out/(script+'.stdout')),stderr=ident(out/(script+'.stderr'))))
        assert p.returncode==0 and f'Ran {count} tests' in (out/(script+'.stderr')).read_text()
        tests[script]=dict(tests_passed=count,source=ident(H/script))
    cm=json.loads((H/'candidate-v1/manifest.json').read_bytes())
    result=dict(schema='cho105-ordinary-source-review-v1',status='PASS_SAME_AUTHOR_EXACT_EXTENSION_REVIEW',abi=32,
        created_utc=datetime.now(timezone.utc).isoformat(),accumulation_policy=2,source_only=True,runtime_admission=False,
        candidate_manifest_sha256=ident(H/'candidate-v1/manifest.json')['sha256'],source_inventory=cm['sources'],
        compiler_params=cm['compiler_params'],parent_independent_source_review=ident(old),tests=tests,
        checks=dict(exact_inverse_allowlist=True,all35_matrices_unchanged=True,transpose_protocol_unchanged=True,
                    recurrence_and_arithmetic_bodies_unchanged=True,selector_truth_tables_verified=True,
                    numerical_thresholds_unchanged=True,physical_mode_zero_unchanged=True,old_policy_Hq_guard_preserved=True,
                    no_new_buffers_exports_or_entrypoints=True),
        limitations=['Same author as implementation; not new external independent review.',
                     'Source tests do not qualify generated instructions, dynamic stack, runtime or numerical endpoint.',
                     'The inherited independent review covers the unchanged ABI30 parent, not ABI32 execution.'])
    save(out/'result.json',result)
    print(json.dumps({k:v for k,v in result.items() if k!='source_inventory'},indent=2))
if __name__=='__main__':main()
