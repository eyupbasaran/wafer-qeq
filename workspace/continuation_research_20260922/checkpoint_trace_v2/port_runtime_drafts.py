"""No-clobber mechanical port of local runtime drafts; no preparation/launch."""
import hashlib
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
PARENT=HERE.parent/'checkpoint_trace_v1'
PINS={'runtime_builder.py':'6c523d30a8374d46c7cba13ea848aef903e1ecb2af1112048768afe06d0b53c5',
      'prepare_runtime.py':'b09826e53e9a07de32fa47e508f3731df8e6588113d9f6341fa1b13f7f011afe',
      'runtime_pipeline.py':'eb3d6ef1fce7a90ad0fbdbd411cb234a80d96babc014ec06a422d2622955356d',
      'trace_evidence.py':'21d4d780f2fd9b4e4665d42e8f69f1f79797a993a2e34f585d327bfe1aa6f2e1'}


def main():
    outputs={}
    for name,pin in PINS.items():
        raw=(PARENT/name).read_bytes()
        assert hashlib.sha256(raw).hexdigest()==pin,name
        if name=='runtime_builder.py':
            raw=raw.replace(b'575b96afa581ffdbb4a206b3ad14ac107a6c7c918381404c75332ad2cadecd7c',
                            b'6fa932e2aa9ed4fce0a408e1eb2b0442663220ab98204576448ef5a9e0b584ff')
            raw=raw.replace(b'qeq-checkpoint-trace-',b'qeq-checkpoint-trace2-')
            raw=raw.replace(b'qeq-checkpoint-progress-trace-source-v1',b'qeq-checkpoint-progress-trace-source-v2')
        if name=='prepare_runtime.py':
            raw=raw.replace(b"tests-v2/result.json",b"tests-v1/result.json")
        compile(raw,name,'exec')
        outputs[name]=raw
    for name,raw in outputs.items():
        with (HERE/name).open('xb') as stream:stream.write(raw)
    with (HERE/'runtime-port-lineage.json').open('x') as stream:
        json.dump(dict(parents=PINS,outputs={n:dict(bytes=len(v),sha256=hashlib.sha256(v).hexdigest())
                  for n,v in outputs.items()},network_connections=0,compiler_invocations=0,
                  runtime_sessions=0,source_only=True),stream,indent=2)
    print(json.dumps(dict(status='PASS_LOCAL_DRAFT_PORT_ONLY',files=list(outputs)),indent=2))


if __name__=='__main__':main()
