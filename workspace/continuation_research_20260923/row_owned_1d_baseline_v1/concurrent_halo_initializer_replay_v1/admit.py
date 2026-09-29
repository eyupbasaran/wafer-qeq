"""Saved-only exact failed-receipt admission; no status rewriting or compilation."""
import argparse,hashlib,importlib.util,json,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
BASE=HERE.parent
COMPILE=BASE/'concurrent_halo_compile_v2'
CANDIDATE=BASE/'concurrent_halo_native_v2/review-v1'
RECEIPT='2290b3db41813e110f462a6283590eaf52742da17e6479e92ae0d277bd6d1110'
CANDIDATE_SHA='76f50f2891c211ad6e4d8403966518ffb7b535310d048cfb0a9ef2da457fffd0'
def need(ok,label):
    if not ok:raise ValueError(label)
def ident(b):return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def read(p):return json.loads(Path(p).read_bytes())
def load(p,name):
    s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);sys.modules[name]=m;s.loader.exec_module(m);return m
def evaluate():
    need(ident((COMPILE/'derive.py').read_bytes())['sha256']=='0fa8f5eae258f63a3c587e961c8ffbbd919a8c1974e04dd1bd46d5690e4a9ba7','Frozen corrected compiler deriver')
    d=load(COMPILE/'derive.py','replay_compiler_deriver');c=load(COMPILE/'control.py','replay_compiler_control')
    with d.bind('derive',d):files,_=c.payload()
    intent=read(COMPILE/'attempt-v1/intent.json')['manifest'];need(intent['files']=={n:ident(b) for n,b in files.items()},'Original exact package')
    got=c.t.verify_return(COMPILE/'attempt-v1/retrieved',intent,d.JOB,dict(job=d.JOB,returncode=2,guard_phase='awaiting_results',shutdown_armed=False))
    need(got['receipt_sha256']==RECEIPT and got['operation_returncode']==2 and got['operation']['status']=='FAIL_INITIALIZERS'
        and got['operation']['error']=="ValueError('NOBITS fully inside PT_LOAD zero-fill tail')",'Exact preserved format-check failure')
    ack=read(COMPILE/'acknowledgement-v1/result.json')
    expected=dict(status='PASS_EXACT_RECEIPT_ACKNOWLEDGED',receipt_sha256=RECEIPT,job=d.JOB,acknowledged_operation_status='FAIL_INITIALIZERS',
        acknowledged_operation_returncode=2,acknowledged_runtime_sessions=0,returncode=0,ssh_known_terminated=True,remote_completion_confirmed=True,
        all_jobs_received=True,shutdown_timer_cancelled=True,final_shutdown_requested=False,final_deadline_uptime=None,live_compiler_linker_container_simulator=[])
    for n,v in expected.items():need(type(ack.get(n)) is type(v) and ack[n]==v,'Actual failure ACK '+n)
    root=COMPILE/'attempt-v1/retrieved';receipt=read(root/'retrieval-manifest.json')
    need(ident((CANDIDATE/'manifest.json').read_bytes())['sha256']==CANDIDATE_SHA,'Frozen candidate')
    cm=read(CANDIDATE/'manifest.json');need(receipt['files']['candidate-manifest.json']==ident((CANDIDATE/'manifest.json').read_bytes()),'Candidate receipt join')
    memory=read(root/'memory.json');need(ident((root/'memory.json').read_bytes())==receipt['files']['memory.json'],'Preserved passing memory record')
    need(memory['status']=='PASS_STORED_ELF_STATIC_MEMORY_AND_PARAMETER_ECHO' and memory['stored_compute_images']==12 and memory['max_low_memory_end']<=48128,'Every-image static reserve')
    compiler=read(root/'logs/compile.status.json');need(compiler['known_terminated'] is True and compiler['returncode']==0 and compiler['status']=='PASS_COMMAND','Actual compiler returned successfully')
    derive=load(HERE/'derive.py','exact_inspector_correction');_,expected_source=derive.source();need((HERE/'elf_metadata.py').read_bytes()==expected_source,'Exactly reviewed inspector correction')
    e=load(HERE/'elf_metadata.py','corrected_initializer_inspector');proof=e.inspect_build(root/'build',read(CANDIDATE/'initializer-manifest.json'))
    objects=[o for image in proof['images'] for o in image['objects'].values()];stored=[o for o in objects if o['initialization_origin']=='NOBITS_explicit_PT_LOAD_file_bytes']
    need(len(stored)==16 and sum(o['bytes'] for o in stored)==144,'Actual diagnosed format census')
    compute_ends=[max((s['address']+s['bytes'] for s in x['allocated_low_sections']),default=0) for x in memory['images'] if x['file'].startswith('bin/')]
    return dict(status='PASS_ADDITIVE_SAVED_ELF_INITIALIZER_REPLAY',original_operation_status='FAIL_INITIALIZERS',original_operation_returncode=2,
        original_receipt_sha256=RECEIPT,original_operation=ident((root/'operation.json').read_bytes()),original_ACK=ident((COMPILE/'acknowledgement-v1/result.json').read_bytes()),
        candidate_manifest_sha256=CANDIDATE_SHA,inspector_source=ident(expected_source),compiler=compiler,initializer_proof=proof,
        actual_file_backed_NOBITS_objects=16,actual_file_backed_NOBITS_bytes=144,all_images_max_low_end=memory['max_low_memory_end'],
        compute_images_max_low_end=max(compute_ends),preserved_failure_relabelled=False,no_recompile=True,
        runtime_all_metadata_prestart_required=True,static_metadata_bytes_verified=True,runtime_placement_verified=False,native_transport_qualified=False,
        solver_qualified=False,performance_claimed=False)
def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args();result=evaluate()
    with a.output.open('x') as f:json.dump(result,f,indent=2,allow_nan=False)
    print(json.dumps({k:v for k,v in result.items() if k not in ('compiler','initializer_proof')},indent=2))
if __name__=='__main__':main()
