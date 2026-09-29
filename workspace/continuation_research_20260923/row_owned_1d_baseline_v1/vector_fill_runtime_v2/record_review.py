"""Record final local source bytes, preserving the initial derivation and failed tests."""
import difflib,json
import derive as d

def main():
    names=('tests-v1','outer-tests-v1','integration-tests-v2','derivation-tests-v2','comparison-tests-v1')
    captures={}
    for name in names:
        path=d.HERE/name/'result.json';raw=path.read_bytes();v=json.loads(raw)
        d.need(v['passed'] is True and v['returncode']==0 and v['known_terminated'] is True and v['failure'] is None,'Passed closed test '+name)
        captures[name]=d.identity(raw)
    made=d.outputs()
    for n,raw in made.items():d.need((d.HERE/n).read_bytes()==raw,'Exact current derivative '+n)
    extra={n:d.identity((d.HERE/n).read_bytes()) for n in ('derive.py','test_derivation.py','READINESS.md','record_review.py')}
    with (d.HERE/'final-source-review-v2.json').open('x') as f:json.dump(dict(status='PASS_LOCAL_RUNTIME_V2_SOURCE_REVIEW',
        outputs={n:d.identity(raw) for n,raw in made.items()},other_sources=extra,test_captures=captures,
        initial_derivation_is_preserved_historical_record=True,failed_test_captures_preserved=True,
        actual_compile_receipt_required=True,operational_controls_generated=False,network_connections=0),f,indent=2)
    diff=''.join(''.join(difflib.unified_diff(d.original(n).decode().splitlines(True),raw.decode().splitlines(True),fromfile='preserved-runtime-v1/'+n,tofile='runtime-v2/'+n)) for n,raw in made.items())
    with (d.HERE/'final-changes-v2.diff').open('x') as f:f.write(diff)
    print(json.dumps({'status':'PASS_LOCAL_RUNTIME_V2_SOURCE_REVIEW','sources':len(made),'tests':captures},indent=2))

if __name__=='__main__':main()
