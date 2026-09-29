"""Thin source-only adaptation of the completed compensated q55 controls."""
import hashlib
import json
from pathlib import Path
HERE=Path(__file__).resolve().parent
PARENT=HERE.parent/'compensated_checkpoint_screen_v1'
PINS={'derive.py':'054827acd3f9766bf6c27826261acbcb44ca06733b2f5b58b36c91119f5948bb',
 'prepare_runtime.py':'6f88883d7e6b9a29c1b1e58fca4878d72d96dc8f5dfd01894a4396cc74ddf69d',
 'finalize.py':'cdeb75c8a4ea808b59a7d7d56c5406936d7057bb860e130a488007c65d9daa61',
 'test_derivation.py':'bb54d4027a420034ac13e3b1fcbebac60063c9ce58cd73d792340064877d6862',
 'test_runtime_controls.py':'82fd2deaf0cd726ecc2873bfa69145f908fef8b98318f07da64d062da65dbb5a',
 'test_driver_custody.py':'56d1b1b8ded9bc7daebae3a46568f5f1c2e2172267042e57ad8ec4aedd8d5112'}
def need(ok,label):
    if not ok:raise ValueError(label)
def ident(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def adapt():
    outputs={};edits={}
    for name,pin in PINS.items():
        raw=(PARENT/name).read_bytes();need(ident(raw)['sha256']==pin,'Pinned completed parent '+name);text=raw.decode();edits[name]=[]
        def replace(before,after,count=None):
            nonlocal text
            actual=text.count(before);need(actual>0 and (count is None or actual==count),'Exact adapter anchor '+before[:70])
            edits[name].append(dict(before=before,after=after,count=actual));text=text.replace(before,after)
        for before,after in [('compensated_spmv_compile_v1','matched_ordinary_compile_v1'),
            ('qeq-compensated-checkpoint55','qeq-matched-ordinary-checkpoint55'),
            ('qeq-compensated-spmv','qeq-matched-ordinary-spmv'),
            ('PASS_COMPILED_COMPENSATED_ORDINARY_OPERATOR','PASS_COMPILED_MATCHED_ORDINARY_OPERATOR')]:
            if before in text:replace(before,after)
        if name=='derive.py':
            replace('import re\n','import re\nfrom compile_evidence import require_completed_compile\n',1)
            replace('    args = parser.parse_args()','    args = parser.parse_args()\n    require_completed_compile(args.compile_receipt_sha256)',1)
            replace('The compensated\\n40x25','The matched ordinary\\n40x25',1)
            replace('compensated-checkpoint-screen-derivation-v1','matched-ordinary-checkpoint-screen-derivation-v1',1)
        elif name=='prepare_runtime.py':
            replace('def prepare():','def prepare(expected_receipt_sha):\n    d.require_completed_compile(expected_receipt_sha)',1)
            replace("receipt_sha = d.sha(receipt_raw)","receipt_sha = d.sha(receipt_raw)\n    d.need(receipt_sha == expected_receipt_sha, 'Explicit preparation compile binding')",1)
            replace("control-tests-v2/result.json","control-tests-v1/result.json",1)
            replace("'derive.py': HERE / 'derive.py', 'derivation.json': HERE / 'derivation.json',",
                "'derive.py': HERE / 'derive.py', 'derivation.json': HERE / 'derivation.json',\n        'adapter': HERE / 'adapt.py', 'adapter-lineage': HERE / 'adapter-lineage.json',\n        'compile-evidence': HERE / 'compile_evidence.py',\n        'adapter-tests': HERE / 'adapter-tests-v1/result.json',",1)
            replace("if __name__ == '__main__':\n    prepare()","if __name__ == '__main__':\n    import argparse\n    parser = argparse.ArgumentParser(); parser.add_argument('--compile-receipt-sha256', required=True)\n    prepare(parser.parse_args().compile_receipt_sha256)",1)
        elif name=='finalize.py':
            replace('PASS_COMPENSATED_Q55_SCREEN_ONLY','PASS_MATCHED_ORDINARY_Q55_SCREEN_ONLY',1)
            replace('COMPLETE_COMPENSATED_Q55_NOT_ACCEPTED','COMPLETE_MATCHED_ORDINARY_Q55_NOT_ACCEPTED',1)
            replace('One compensated native Hq','One matched ordinary native Hq',1)
        compile(text,name,'exec');outputs[name]=text.encode()
    return outputs,dict(schema='matched-ordinary-screen-control-adapter-v1',parent_sha256=PINS,edits=edits,
        outputs={n:ident(v) for n,v in outputs.items()},compile_receipt_sha256=None,actual_runtime_prepared=False,
        network_connections=0,numerical_gates_unchanged=True)
if __name__=='__main__':
    outputs,manifest=adapt();need(not any((HERE/n).exists() for n in [*outputs,'adapter-lineage.json']),'Fresh source-only adapter output')
    for name,raw in outputs.items():
        with (HERE/name).open('xb') as f:f.write(raw)
    with (HERE/'adapter-lineage.json').open('x') as f:json.dump(manifest,f,indent=2)
    print(json.dumps(dict(status='PASS_LOCAL_RUNTIME_CONTROL_ADAPTER_ONLY',actual_compile_binding=None,outputs=manifest['outputs'])))
