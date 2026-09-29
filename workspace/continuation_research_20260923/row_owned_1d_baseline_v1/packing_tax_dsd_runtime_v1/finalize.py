"""ABI2 full raw-word/clock audit joined to actual receipt+ACK; no speed assertion."""
import json
from pathlib import Path
import prepare as p
PARENT=p.BASE/'packing_tax_runtime_v2/finalize.py'
PARENT_SHA='a45d0c377e4ff250b59959b8a98c862b66e61f6de49edd817e3946eeff8d3f45'
p.pin(PARENT,PARENT_SHA)
with p.bind('prepare',p):old=p.load(PARENT,'packing_dsd_final_parent')
def clean_runtime(value):
    old.clean_runtime(value)
    p.need('simulator_fatal' in value and value['simulator_fatal'] is None,'No explicit simulator fatal')
def raw_audit(output):
    p.host();p.pin(p.AUDITOR,p.AUDITOR_SHA);auditor=p.load(p.AUDITOR,'descriptor_final_raw_audit')
    return auditor.audit(output,p.FIXTURE,p.item((Path(output)/'result.json').read_bytes())['sha256'],p.FIXTURE_SHA,p.ORACLE)
def final_join():
    source=p.parent().function(PARENT.read_text(),'final_join')
    source=p.parent().once(source,'PASS_ALL_PACKING_TAX_RAW_WORDS_AND_LOCAL_CLOCKS','PASS_ALL_ABI2_DESCRIPTOR_PACKING_RAW_WORDS_AND_LOCAL_CLOCKS')
    source=p.parent().once(source,'PASS_NATIVE_ISOLATED_PACKING_MICROKERNEL','PASS_NATIVE_ISOLATED_DESCRIPTOR_PACKING_MICROKERNEL')
    scope=dict(p=p,Path=Path,clean_runtime=clean_runtime,raw_audit=raw_audit)
    exec(compile(source,str(PARENT)+'#ABI2-custody','exec'),scope)
    result=scope['final_join']()
    result.update(abi=2,scalar_comparison_is_separate=True,performance_improvement_claimed=False,
        complete_H2D_calls=798,complete_D2H_calls=2352,complete_entrypoint_calls=350)
    return result
def finalize():
    target=p.BASE/'packing-tax-dsd-final-audit-v1';p.need(not target.exists(),'Exclusive final audit');target.mkdir()
    try:
        result=final_join();p.write(target/'raw-audit.json',result['local'])
        result['standalone_raw_audit']=p.item((target/'raw-audit.json').read_bytes())
    except Exception as exc:
        result=dict(status='FAIL_DESCRIPTOR_PACKING_CUSTODY_OR_RAW_AUDIT',error=repr(exc),native_execution_proven=False,
            NoC_measured=False,whole_halo_speedup=False,solver_qualified=False)
    p.write(target/'result.json',result);print(json.dumps(result,indent=2));return result
if __name__=='__main__':raise SystemExit(0 if finalize()['status']=='PASS_NATIVE_ISOLATED_DESCRIPTOR_PACKING_MICROKERNEL' else 2)
