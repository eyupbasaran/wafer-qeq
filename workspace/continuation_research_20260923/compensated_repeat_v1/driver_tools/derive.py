"""Derive repeated-call transport/protocol helpers only; no native build binding."""
import hashlib
import json
from pathlib import Path
HERE=Path(__file__).resolve().parent
OLD=HERE.parents[1]/'parallel_checkpoint_screen_v1/driver'
PINS={'operator_driver.py':'a34c9f2f6852dea1fe1b8cf0331dd58faea14fe4c50ee473e1f439fdd4536582',
      'protocol_validation.py':'55a91e479097619a43a055cf55d9401b5a962e9089ef995353a3a583f7d8f18f',
      'driver.py':'8c7521dd092780b9da296070a425a08b9bfbeb1a03512975cac95c54c9ec2630',
      'audit_capture.py':'aee09a62eba475301257120f2c78c188d0aaabe76ef1ccfb613fd53c838a4b76'}
def sha(raw):return hashlib.sha256(raw).hexdigest()
def need(ok,label):
    if not ok:raise ValueError(label)
def derive():
    parent={n:(OLD/n).read_bytes() for n in PINS}
    need(all(sha(v)==PINS[n] for n,v in parent.items()),'Exact original helpers')
    changes={}
    def edit(name,raw,before,after):
        need(raw.count(before.encode())==1,'Unique replacement '+before[:60])
        changes.setdefault(name,[]).append([before,after]);return raw.replace(before.encode(),after.encode(),1)
    seq="((0, 'q55'), (0, 'q48'), (0, 'q55'))"
    p=edit('protocol_validation.py',parent['protocol_validation.py'],"SEQUENCE = ((0, 'checkpoint_q'),)",'SEQUENCE = '+seq)
    p=edit('protocol_validation.py',p,"epoch == 1, 'Candidate ordinary epoch1 only'","1 <= epoch <= 3, 'Repeat candidate epochs1..3 only'")
    o=edit('operator_driver.py',parent['operator_driver.py'],"PROTOCOL_SHA = '"+PINS['protocol_validation.py']+"'","PROTOCOL_SHA = '"+sha(p)+"'")
    o=edit('operator_driver.py',o,"SEQUENCE = ((0, 'checkpoint_q'),)  # Separate prospective one-call experiment; no Kahan launch.",'SEQUENCE = '+seq+'  # Fixed reset-qualification sequence; mode0 only.')
    o=edit('operator_driver.py',o,"STATUS = 'PASS_CHECKPOINT_Q_ORDINARY_PROTOCOL_ONLY'","STATUS = 'PASS_REPEAT_ORDINARY_PROTOCOL_ONLY'")
    o=edit('operator_driver.py',o,"            row = arrays['global_rhs_bits'].reshape(H, W, 3).copy()","            vector = arrays['global_rhs_bits'][epoch-1]\n            row = vector.reshape(H, W, 3).copy()")
    o=edit('operator_driver.py',o,"            need(read('run_config').tobytes() == config.tobytes(), 'Configuration echo')\n            need(read('row_input_bits').tobytes() == row.tobytes(), 'Row input echo')", "            before = {name: read(name) for name in ('run_config', 'row_input_bits', 'q_column_bits', 'output_bits', 'native_status')}\n            save(f'input-{epoch}', before, True)\n            need(before['run_config'].tobytes() == config.tobytes(), 'Configuration echo')\n            need(before['row_input_bits'].tobytes() == row.tobytes(), 'Row input echo')\n            for name in ('q_column_bits', 'output_bits', 'native_status'):\n                need(np.all(before[name] == POISON), 'Output/status poison echo: '+name)")
    o=edit('operator_driver.py',o,"validate(snapshot, arrays['global_rhs_bits'], arrays['input_local_nnz'], epoch)","validate(snapshot, vector, arrays['input_local_nnz'], epoch)")
    o=edit('operator_driver.py',o,'return dict(status=STATUS, entrypoint_calls=1, runtime_sessions=1','return dict(status=STATUS, entrypoint_calls=3, runtime_sessions=1')
    outputs={'operator_driver.py':o,'protocol_validation.py':p,'input_reader.py':parent['driver.py'],'capture_reader.py':parent['audit_capture.py']}
    for name,raw in outputs.items():compile(raw,name,'exec')
    return outputs,dict(schema='repeat-driver-helper-derivation-v1',parent_sha256=PINS,edits=changes,
        files={n:dict(bytes=len(v),sha256=sha(v)) for n,v in outputs.items()},sequence=[55,48,55],epochs=[1,2,3],
        sdk_sessions=0,compiler_calls=0,native_build_binding=None)
if __name__=='__main__':
    outputs,meta=derive();need(not any((HERE/n).exists() for n in [*outputs,'helpers.json']),'Exclusive helper derivation')
    for name,raw in outputs.items():
        with (HERE/name).open('xb') as f:f.write(raw)
    with (HERE/'helpers.json').open('x') as f:json.dump(meta,f,indent=2)
    print(json.dumps(dict(status='PASS_LOCAL_HELPERS_ONLY',files=meta['files'],native_build_binding=None)))
