"""Local terminal prelaunch qualification; this script cannot contact the VM."""
import hashlib,importlib.util,json,time
from datetime import datetime,timezone
from pathlib import Path
H=Path(__file__).resolve().parent
def ident(b):return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def main():
    spec=importlib.util.spec_from_file_location('ordinary_final_prelaunch_adapter',H/'runtime-tools-v1/adapter.py')
    a=importlib.util.module_from_spec(spec);spec.loader.exec_module(a)
    prepared=a.prepared(H/'runtime-v1');tests=json.loads((H/'runtime-tests-v2/result.json').read_bytes())
    assert tests['status']=='PASS_ABI32_RUNTIME_CUSTODY_MUTATION_TESTS' and tests['count']==57
    assert tests['test_source']==ident((H/'test_runtime_tools.py').read_bytes())
    assert tests['prepared_package']==prepared['package'] and tests['prepared_bootstrap']==prepared['bootstrap'] and tests['adapter']==prepared['adapter']
    review=json.loads((H/'binding-v1/review.json').read_bytes())
    for name,pin in review['files'].items():assert ident((H/name).read_bytes())==pin,name
    assert not (H/'runtime-v1/launch-v1').exists() and time.time()+6600<a.DEADLINE
    result=dict(status='PASS_LOCAL_ABI32_SINGLE_RUNTIME_ADMISSION',created_utc=datetime.now(timezone.utc).isoformat(),
        deadline_utc='2026-09-30T05:00:00Z',deadline_epoch=a.DEADLINE,admitted_total_seconds=6600,
        runtime_seconds=3600,custody_seconds=4800,local_audit_publication_seconds=1800,latest_launch_epoch=a.DEADLINE-6600,
        max_runtime_sessions=1,max_native_start_entrypoints=1,max_input_H2D=1,max_H_products=400,max_updates=200,
        readbacks=85,network_connections=0,automatic_retry=False,physical_WSE=False,
        namespace=prepared['manifest']['namespace'],job=prepared['manifest']['job'],
        tests=ident((H/'runtime-tests-v2/result.json').read_bytes()),binding=ident((H/'binding-v1/binding.json').read_bytes()),
        preparation=ident((H/'runtime-v1/preparation.json').read_bytes()),package=prepared['package'],bootstrap=prepared['bootstrap'],
        source_review_scope='same-author exact extension; inherited independent parent review is not an ABI32 independent review',
        comparison_scope='exposed CHO105 frame0 development control, not holdout; historical accurate/selective timings, not a new simultaneous matched replicate',
        outcome_decision='Failed numeric gate/cap is inadmissible as speedup denominator; accepted faster ordinary defeats best-selective claim on this input.',
        thresholds_changed=False,observed_ordinary_outcome=False,numerical_acceptance=False,performance_claimed=False,
        pending='Fresh pinned boot/process/guard census and explicit root-only one-shot launch')
    with (H/'runtime-v1/admission.json').open('x',encoding='utf8') as f:json.dump(result,f,indent=2,allow_nan=False)
    print(json.dumps(result,indent=2))
if __name__=='__main__':main()
