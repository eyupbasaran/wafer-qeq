"""Record final reviewed local source after preserved harness-only test correction."""
import difflib,json
import derive as d
def main():
    old,out=d.derive()
    for n,raw in out.items():
        if (d.HERE/n).read_bytes()!=raw:raise ValueError('Exact deterministic source '+n)
    for n in ('tests-v1/result.json','control-tests-v2/result.json'):
        v=json.loads((d.HERE/n).read_bytes())
        if not(v['passed'] is True and v['known_terminated'] is True and v['returncode']==0 and v['failure'] is None):raise ValueError('Bounded tests '+n)
    names=sorted(set(out)|{'compile_admission.py','derive.py','adapter_parts.py','test_control.py','PROTOCOL.md','freeze.py','tests-v1/result.json','control-tests-v2/result.json'})
    value=dict(status='PASS_DEFERRED_RUNTIME_SOURCE_REGRESSION_ONLY',actual_compile_receipt_required=True,operational_controls_created=False,
        native_execution=False,source_candidate_sha256=d.CANDIDATE_SHA,fatal_supervisor_sha256=d.FATAL_SHA,
        preserved_failed_test_capture='control-tests-v1',qualification_capture='control-tests-v2',
        files={n:dict(bytes=(d.HERE/n).stat().st_size,sha256=d.sha((d.HERE/n).read_bytes())) for n in names})
    diff=''.join(''.join(difflib.unified_diff(old[n].decode().splitlines(True),raw.decode().splitlines(True),fromfile='preserved-v3/'+n,tofile='final-v4/'+n)) for n,raw in out.items() if n.endswith(('.py','.json')))
    with (d.HERE/'final-changes-v2.diff').open('x') as f:f.write(diff)
    with (d.HERE/'final-sources-v2.json').open('x') as f:json.dump(value,f,indent=2)
    print(json.dumps(value,indent=2))
if __name__=='__main__':main()
