"""One reviewed ABI2 descriptor candidate; input encoding remains a separate step."""
import argparse,contextlib,hashlib,importlib.util,json,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;PACK=HERE.parent;ROW=PACK.parent
PREVIEW=PACK/'descriptor_dsd_preview_v1';HOST=PREVIEW/'host_adapter_v1'
FIXTURE=HOST/'inputs-v1';OUT=PACK/'candidate-descriptor-v1'
SCALAR_FINAL=ROW/'packing-tax-final-audit-v2/result.json'
SCALAR_FINAL_SHA='2666390be80587f2a9317eb4c0aafc36c6c26b62b3d967e7e2ccb70f0670bea8'
SCALAR_RECEIPT='71cc2252cfa13a5bb92e3885c7078a10ceb28d912d3b6d27516c18d7bc3afe63'
PINS={PREVIEW/'derive.py':'b8f1924ce2bde551894c1e082e27b8d592500bd3bcc5460821b384606d8b05ac',
 PREVIEW/'descriptor_copy.csl':'33e6705903294005fee45daf31ef378c8f2a70fc750fbf06d4bff3f5fd56b90a',
 HOST/'derive.py':'38e30e3205a2e501c526a8790a728d252c0ef67a718daf5e56a9a59197099d80',
 HOST/'contract.py':'95512091baa54d9aae03279d7e76c5c9c310b93ad725a40a220890d897f866e0'}
def need(v,s):
    if not v:raise ValueError(s)
def ident(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def read(p):return json.loads(Path(p).read_bytes())
def load(path,name):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def scalar_gate():
    raw=SCALAR_FINAL.read_bytes();need(ident(raw)['sha256']==SCALAR_FINAL_SHA,'Exact complete scalar native result')
    v=json.loads(raw);need(v['status']=='PASS_NATIVE_ISOLATED_PACKING_MICROKERNEL' and v['native_execution_proven'] is True
      and v['all_results_acknowledged'] is True and v['runtime_receipt_sha256']==SCALAR_RECEIPT,'Complete acknowledged scalar qualification')
    local=v['local'];need(local['status']=='PASS_ALL_PACKING_TAX_RAW_WORDS_AND_LOCAL_CLOCKS'
      and local['complete_case_denominator']==14 and local['entries_audited']==350 and len(local['cases'])==14,'No selected scalar subset')
    for path,pin in local['input_files'].items():need(ident(Path(path).read_bytes())==pin,'Retained scalar evidence '+path)
    control=ROW/'packing_tax_runtime_control_v2';receipt=control/'runtime-v1/retrieved/retrieval-manifest.json'
    need(ident(receipt.read_bytes())['sha256']==SCALAR_RECEIPT,'Exact canonical scalar receipt')
    ack=read(control/'acknowledgement-v1/result.json')
    need(ack['receipt_sha256']==SCALAR_RECEIPT and ack['status']=='PASS_EXACT_RECEIPT_ACKNOWLEDGED'
      and ack['all_jobs_received'] is True and ack['shutdown_timer_cancelled'] is True
      and ack['final_shutdown_requested'] is False and ack['final_deadline_uptime'] is None,'Scalar received/unarmed')
    return dict(final_result_sha256=SCALAR_FINAL_SHA,runtime_receipt_sha256=SCALAR_RECEIPT,
      complete_cases=14,complete_entries=350,scalar_integrated_qualification=False)
def source_files():
    for path,sha in PINS.items():need(ident(path.read_bytes())['sha256']==sha,'Reviewed source '+str(path))
    source=load(PREVIEW/'derive.py','descriptor_source').derive()
    host=load(HOST/'derive.py','descriptor_host').sources()
    return {'source/kernel.csl':source['kernel'].encode(),'source/layout.csl':source['layout'].encode(),
      **{n:host[n] for n in ('driver.py','contract.py','scalar_contract.py')},'audit_saved.py':host['audit_saved.py']}
def manifest(files,fixture,fixture_sha,gate,qualifications):
    cap=fixture['descriptor_capacity'];need(type(cap) is int and 1<=cap<=6120,'Explicit actual descriptor capacity')
    old=read(PACK/'candidate-v1/manifest.json');exports=dict(old['exports'])
    exports.update(descriptor_words=[cap*3],descriptor_offsets=[54])
    return dict(schema='descriptor-dsd-packing-microkernel-source-v1',status='PASS_FROZEN_SOURCE_ONLY',abi_version=2,
      params=dict(cases=14,capacity=1276,descriptor_capacity=cap),geometry=dict(width=1,height=1),
      source_files={n:ident(files[n]) for n in ('source/kernel.csl','source/layout.csl')},
      host_files={n:ident(files[n]) for n in ('driver.py','contract.py','scalar_contract.py')},
      local_auditor=ident(files['audit_saved.py']),qualification=qualifications,scalar_qualification=gate,
      fixture=dict(manifest_sha256=fixture_sha,descriptor_archive_sha256=fixture['descriptor_archive']['sha256'],
        scalar_manifest_sha256=fixture['scalar_fixture_sha256'],scalar_input_sha256=fixture['scalar_input_sha256']),
      exports=exports,export_types={n:('u16' if n in ('descriptor_words','descriptor_offsets','time_words') else 'u32') for n in exports},
      entrypoints=['begin_case','step_band'],SDK_calls=350,SDK_sessions=1,H2D_calls=798,D2H_calls=2352,
      source_metadata_initializers='zero allocation only; actual descriptor inputs loaded and fully echoed at runtime',
      maximum_RHS=2,storage_stride=2,added_PE_payload_bytes=6*cap+108,
      oracle_remote=False,native_execution=False,compile_qualified=False,full_solver_fit=False,performance_qualified=False)
def prepare(fixture_sha):
    need(not OUT.exists(),'Exclusive one candidate');gate=scalar_gate();files=source_files()
    raw=(FIXTURE/'manifest.json').read_bytes();need(ident(raw)['sha256']==fixture_sha,'Explicit actual descriptor fixture')
    contract=load(HOST/'contract.py','descriptor_fixture_contract');fixture,items=contract.load_fixture(FIXTURE,fixture_sha)
    need(len(items)==14,'Full fixed input denominator')
    qp={str(path):ident(path.read_bytes()) for path in (*PINS,HERE/'prepare.py',HERE/'test_prepare.py',HERE/'PROTOCOL.md',
      HERE/'tests-v1/result.json',PREVIEW/'tests-v2/result.json',HOST/'tests-v2/result.json',FIXTURE/'manifest.json')}
    for path in (HERE/'tests-v1/result.json',PREVIEW/'tests-v2/result.json',HOST/'tests-v2/result.json'):
        v=read(path);need(v['passed'] is True and v['known_terminated'] is True and v['returncode']==0 and v['failure'] is None,'Passed bounded tests '+str(path))
    value=manifest(files,fixture,fixture_sha,gate,qp)
    OUT.mkdir()
    for n,raw in files.items():
        path=OUT/n;path.parent.mkdir(parents=True,exist_ok=True)
        with path.open('xb') as f:f.write(raw)
    with (OUT/'manifest.json').open('x') as f:json.dump(value,f,indent=2,allow_nan=False)
    return dict(status='PASS_LOCAL_DESCRIPTOR_CANDIDATE_ONLY',candidate_manifest_sha256=ident((OUT/'manifest.json').read_bytes())['sha256'],
      descriptor_capacity=fixture['descriptor_capacity'],added_PE_payload_bytes=value['added_PE_payload_bytes'],native_execution=False)
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--fixture-sha256',required=True)
    print(json.dumps(prepare(ap.parse_args().fixture_sha256),indent=2))
