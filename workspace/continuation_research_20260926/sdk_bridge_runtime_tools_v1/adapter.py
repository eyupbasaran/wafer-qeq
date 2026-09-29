"""SDK bridge runtime custody: authenticated, minimal adaptation of v2 controls.

Source-only implementation. Root alone may prepare, launch, retrieve or ACK.
The SDK-specific prospective limit is 3600 s; the paired operators stay 5400 s.
"""
import hashlib
import importlib.util
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
WINDOW=HERE.parent
BASE=WINDOW/'runtime_control_tools_v2'
DEPENDENCIES={
    'runtime_control_tools_v2/adapter.py':'8de3276a22b9ccb0e294b92c626b00e0784b4ae1fab580c25c26a35ff464fb8b',
    'runtime_control_tools_v2/remote_runtime.py':'bd29d0ae7872785b2a526656355bc9b8ca278b3fbe83e7ba4a456f884a68f4fc',
    'experiment_control_v1/control.py':'01ef65f544101119c9c877e20f67000a0c50d8bec3768b9c92de920ba5300dfa',
    'experiment_control_v1/bootstrap.py':'2918037c9204842ce9c7b477ed5bd82117498caf3a268f0c40c75e5968264de5',
    'experiment_control_v1/acknowledge.py':'2ae0ce36aeba73a26b9c21173343b39e7c55da9a5782ebfdefff4c3f9268ffc2',
    'sdk_bridge_compile_tools_v2/adapter.py':'b241e5207e80e50e709ed4984d058c7a4916c2cb862bcef03d0dfa2d9d7c04d1'}

def authenticated_dependencies():
    for name,digest in DEPENDENCIES.items():
        path=WINDOW/name
        if not path.is_file() or path.is_symlink() or hashlib.sha256(path.read_bytes()).hexdigest()!=digest:
            raise ValueError('Authenticated runtime dependency changed: '+name)

def once(text,before,after):
    if text.count(before)!=1:raise ValueError('Nonunique runtime adaptation anchor: '+before)
    return text.replace(before,after,1)

def adapted_source():
    authenticated_dependencies()
    source=(BASE/'adapter.py').read_text()
    changes=[
      ("freeze=json.loads(c.regular(harness/'FREEZE.json'))", "freeze_raw=c.regular(harness/'FREEZE.json')\n    c.need(c.ident(freeze_raw)['sha256']==p.HARNESS_FREEZE_SHA,'Exact reviewed SDK harness freeze document')\n    freeze=json.loads(freeze_raw)['portable']"),
      ('runtime_seconds != 5400','runtime_seconds != 3600'),
      ('Frozen same-arm 5400 second runtime limit required','Frozen SDK-only 3600 second runtime limit required'),
      ("arm in ('dense','sparse')","arm == 'sdk'"),
      ("choices=('dense','sparse')","choices=('sdk',)"),
      ('choices=(5400,)','choices=(3600,)'),
      ("'fixture/initialization.npz':fixture/'initialization.npz'","'fixture/matrix.npz':WORKSPACE/'continuation_research_20260912/full3000_operator_v1/partition_candidate_v1/input-v1/arrays.npz'"),
      ("namespace=f'/home/ubuntu/qeq-operator3000-20260926-{arm}-runtime-{version}'","namespace=f'/home/ubuntu/qeq-sdkbridge3000-20260926-runtime-{version}'"),
      ("job=f'qeq-operator3000-{arm}-runtime-{version}-20260926'","job=f'qeq-sdkbridge3000-runtime-{version}-20260926'"),
      ("schema='matched-operator3000-runtime-v1'","schema='sdk-bridge3000-runtime-v1'"),
      ("params=dict(pcols=40,prows=25)","params=dict(p.PARAMS)"),
      ("operation['status']=='PASS_MATCHED3000_TWO_H_READBACK_ONLY'","operation['status']=='PASS_SDK_BRIDGE3000_TWO_H_READBACK_ONLY'"),
      ("runtime.verify_session(json.loads(c.regular(target/'output/result.json')),m['arm'])","runtime.verify_session(json.loads(c.regular(target/'output/result.json')),contract_path=target/'contract.py',admission_path=target/'admission.json')"),
    ]
    for old,new in changes:source=once(source,old,new)
    source=once(source,"if __name__=='__main__':\n    try:main()\n    except Exception as exc:print('FAIL_CLOSED: '+repr(exc),file=sys.stderr);sys.exit(2)", '')
    return source

# Running the authenticated source with this file as __file__ keeps all fresh
# outputs and portable dependencies in this SDK-only directory. Main is removed
# above; import can never dispatch or prepare an operation.
exec(compile(adapted_source(),str(Path(__file__).resolve())+'::base','exec'),globals())

def compile_verifier(compile_control):
    authenticated_dependencies()
    path=WINDOW/'sdk_bridge_compile_tools_v2/adapter.py'
    sdk=load(path,'sdk_bridge_runtime_compile_verifier')
    controller,ack=sdk.dependencies()
    sdk.prepared(controller,Path(compile_control))
    return ack,dict(name='sdk_bridge_compile_tools_v2',**c.ident(c.regular(path)))

_base_prepared=prepared
def prepared(output):
    authenticated_dependencies()
    value=_base_prepared(output)
    m=value['manifest']
    c.need(m['schema']=='sdk-bridge3000-runtime-v1' and m['arm']=='sdk' and m['params']==p.PARAMS,'Exact SDK runtime scope')
    c.need(re.fullmatch('/home/ubuntu/qeq-sdkbridge3000-20260926-runtime-v[1-9][0-9]*',m['namespace']),'Separate SDK runtime namespace')
    c.need(m['compile_invocations']==0 and m['runtime_sessions']==1 and m['start_entrypoints_max']==1 and
           m['H_applications_max']==2 and m['input_H2D_max']==2 and m['automatic_retry'] is False,'Exact SDK operation counts')
    return value

if __name__=='__main__':
    try:main()
    except Exception as exc:print('FAIL_CLOSED: '+repr(exc),file=sys.stderr);sys.exit(2)
