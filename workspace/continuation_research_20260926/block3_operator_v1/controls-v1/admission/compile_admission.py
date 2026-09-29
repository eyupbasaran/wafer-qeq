"""Assemble runtime admission only from actual received compile and ELF evidence.

Read-only except for one exclusive output JSON. No SSH, SDK, compile, or runtime.
"""
import argparse
import json
from pathlib import Path, PurePosixPath
import struct
import contract as c

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
REPLAY_SOURCE=HERE.parents[2]/'operator_source_v1/elf_audit_v1/audit.py'
REPLAY_SOURCE_SHA='44dd2082f4fea8ddc1fa91677bf5d6c14c6a61218f6921a97021ec3d455e71c8'
REPLAY_TESTS=REPLAY_SOURCE.parent/'tests-v1/result.json'
REPLAY_TESTS_SHA='93d5ee92bac6831ce3bc3d404dcd6843c03d21335a008b710bb00c8dc5d4785e'
PARSER=ROOT/'continuation_research_20260923/row_owned_1d_baseline_v1/concurrent_halo_initializer_replay_v1/elf_metadata.py'
PARSER_SHA='6469be27235e969c7ee21443a29dcc7d7c7d7d2ceaec4bea5a7c10f675dcc26d'

def safe(name):
    p=PurePosixPath(name)
    c.need(name and name!='.' and not p.is_absolute() and '..' not in p.parts and '\\' not in name and ':' not in name and p.as_posix()==name,'Canonical evidence path')
    return name
def read_json(path):return c.closed_json(c.read(path))
def pin(path):return c.identity(c.read(path))
def inventory(root):
    root=Path(root);c.need(root.is_dir() and not root.is_symlink(),'Regular evidence tree')
    out={}
    for path in root.rglob('*'):
        c.need(not path.is_symlink(),'No evidence links')
        if path.is_file():out[safe(path.relative_to(root).as_posix())]=pin(path)
    return out
def pt_load(raw):
    c.need(len(raw)>=64 and raw[:7]==b'\x7fELF\x02\x01\x01','ELF64 little-endian')
    header=struct.unpack_from('<HHIQQQIHHHHHH',raw,16)
    offset,size,count=header[4],header[8],header[9]
    c.need(size==56 and 0<count<4096 and offset+size*count<=len(raw),'Bounded program-header table')
    ends=[]
    for i in range(count):
        kind,flags,file_offset,vaddr,paddr,file_size,mem_size,align=struct.unpack_from('<IIQQQQQQ',raw,offset+size*i)
        if kind==1:
            c.need(file_size<=mem_size and file_offset+file_size<=len(raw),'PT_LOAD file extent')
            if vaddr<49152:ends.append(vaddr+mem_size)
    c.need(ends and max(ends)<=48128,'Actual ELF PT_LOAD reserves1024 bytes')
    return max(ends)

def assemble(compile_root,replay_path,replay_sha,receipt_sha,ack_sha,output):
    compile_root=Path(compile_root).resolve();retrieved=compile_root/'retrieval-v1/retrieved'
    evidence={}
    def record(path):
        path=Path(path).resolve();raw=c.read(path);evidence[str(path)]=c.identity(raw);return raw
    preparation=c.closed_json(record(compile_root/'preparation.json'));package=preparation['manifest']
    c.need(package['schema']=='operator3000-compile-v1' and package['kind']=='compile' and
        package['arm'] in ('dense','sparse') and package['params']==dict(pcols=40,prows=25) and
        package['automatic_retry'] is False,'Fixed compile package scope')
    raw=record(retrieved/'retrieval-manifest.json');c.need(c.identity(raw)['sha256']==receipt_sha,'Explicit actual receipt SHA')
    receipt=c.closed_json(raw);files=receipt['files']
    actual=inventory(retrieved)
    c.need(actual=={**files,'retrieval-manifest.json':c.identity(raw)},'Closed received evidence inventory')
    c.need(receipt['job']==package['job'] and receipt['returncode']==0,'Successful exact compile receipt')
    retrieval=c.closed_json(record(compile_root/'retrieval-v1/result.json'))
    c.need(retrieval['status']=='PASS_COMPLETE_RETRIEVAL' and retrieval['receipt_sha256']==receipt_sha and
        retrieval['job']==package['job'] and retrieval['operation_returncode']==0,'Actual collection result')
    stored_package=c.closed_json(record(retrieved/'package-manifest.json'));c.need(stored_package==package,'Prepared/received package unchanged')
    for name,value in package['files'].items():c.need(files[name]==value,'All original packaged bytes retained '+name)
    operation=c.closed_json(record(retrieved/'operation.json'))
    c.need(operation==retrieval['operation'] and operation['status']=='PASS_COMPILED_OPERATOR_STATIC_MEMORY_ONLY' and
        operation['compile_invocations']==1 and operation['runtime_sessions_requested']==0 and
        operation['automatic_retry'] is False and operation['cleanup'] is False,'One compile-only successful operation')
    command=c.closed_json(record(retrieved/'logs/compile.status.json'))
    c.need(command['status']=='PASS_COMMAND' and command['returncode']==0 and command['known_terminated'] is True,'Compiler actual terminal success')
    raw=record(compile_root/'acknowledgement-v1/result.json');c.need(c.identity(raw)['sha256']==ack_sha,'Explicit actual ACK SHA')
    ack=c.closed_json(raw)
    c.need(ack==c.closed_json(record(compile_root/'acknowledgement-v1/stdout.txt')),'ACK exact captured remote output')
    transport=c.closed_json(record(compile_root/'acknowledgement-v1/transport-result.json'))
    c.need(transport['returncode']==0 and transport['ssh_known_terminated'] is True and transport['ssh_processes_requested']==1 and transport['automatic_retry'] is False,'Known terminal ACK transport')
    c.need(ack['status']=='PASS_EXACT_RECEIPT_ACKNOWLEDGED' and ack['receipt_sha256']==receipt_sha and
        ack['job']==package['job'] and ack['all_jobs_received'] is True and ack['remote_evidence_modified'] is False and
        ack['shutdown_requested'] is False and ack['deadline_uptime'] is None,'Exact received transition and VM kept on')
    candidate_raw=record(retrieved/'candidate-manifest.json');candidate=c.closed_json(candidate_raw)
    candidate_sha=c.identity(candidate_raw)['sha256']
    c.need(candidate_sha==package['candidate_manifest_sha256'] and candidate['schema']=='matched-full3000-operator-source-v1' and
        candidate['arm']==package['arm'] and candidate['params']==package['params'] and
        candidate['fixture']['sha256']==c.INITIALIZER_SHA and candidate['RHS']==1 and candidate['operator_entries']==2,'Authenticated exact source candidate')
    source_inventory={name[7:]:value for name,value in files.items() if name.startswith('source/')}
    c.need(source_inventory==candidate['sources'] and len(source_inventory)==1004,'Every candidate source joined to actual compile')
    source_tree=Path(preparation['candidate_path'])/'source'
    c.need(inventory(source_tree)==source_inventory,'Local candidate source remains unchanged')
    c.need(pin(source_tree.parent/'manifest.json')==c.identity(candidate_raw),'Local candidate manifest unchanged')
    build_inventory={name[6:]:value for name,value in files.items() if name.startswith('build/')}
    compiled=c.closed_json(record(retrieved/'compiled-inventory.json'))
    c.need(compiled=={'build/'+name:value for name,value in build_inventory.items()} and
        inventory(retrieved/'build')==build_inventory,'Complete actual compiled tree identity')
    params=read_json(retrieved/'build/out.json')['params'];c.need({k:int(v) for k,v in params.items()}==dict(pcols=40,prows=25),'Actual compiled geometry')
    memory=c.closed_json(record(retrieved/'memory.json'));headroom=c.closed_json(record(retrieved/'load-headroom.json'))
    c.need(memory['stored_compute_images']==operation['stored_compute_images']==1000 and
        memory['max_low_memory_end']==operation['static_memory_end']<=48128,'All1000 allocated-image fit')
    loads={name:pt_load(c.read(retrieved/'build'/name)) for name in build_inventory if name.endswith('.elf')}
    reported={row['file']:row['max_low_load_end'] for row in headroom['images']}
    c.need(len(reported)==len(headroom['images']) and loads==reported and
        max(loads.values())==headroom['max_low_load_end']==operation['max_low_load_end']<=48128 and
        headroom['reserve_bytes']==operation['static_reserve_bytes']==1024,'Independent actual PT_LOAD headroom replay')
    replay_raw=record(replay_path);c.need(c.identity(replay_raw)['sha256']==replay_sha,'Explicit independent initializer replay SHA')
    replay=c.closed_json(replay_raw)
    c.need(replay['status']=='PASS_ALL1000_EXACT_OPERATOR_ELF_INITIALIZERS' and replay['arm']==package['arm'],'Full-owner independent ELF initializer pass')
    c.need({k:replay['candidate_manifest'][k] for k in ('bytes','sha256')}==c.identity(candidate_raw) and
        pin(Path(replay['candidate_manifest']['path']))==c.identity(candidate_raw),'Replay exact candidate byte join')
    c.need(replay['compute_images']==1000 and replay['parser_sha256']==PARSER_SHA,'Exact all1000 parser replay')
    expected_objects=4000 if package['arm']=='dense' else 11000
    c.need(replay['initialized_objects_checked']==expected_objects,'Complete native symbol/object count')
    for path,sha in ((REPLAY_SOURCE,REPLAY_SOURCE_SHA),(REPLAY_TESTS,REPLAY_TESTS_SHA),(PARSER,PARSER_SHA)):
        c.need(c.identity(record(path))['sha256']==sha,'Independently qualified replay source/test/parser bytes')
    tests=read_json(REPLAY_TESTS)
    c.need(tests['passed'] is True and tests['known_terminated'] is True and tests['returncode']==0 and tests['failure'] is None,'Independent replay negative tests passed')
    _,initializer_data,_=c.load_inputs(HERE.parents[1]/'candidate-v1/fixture')
    expected_static=c.static_arrays(initializer_data,package['arm'])
    source_records={(r['owner'],r['symbol']):r for r in candidate['initializers']}
    c.need(len(source_records)==len(candidate['initializers'])==expected_objects,'Closed unique candidate initializer records')
    images=replay['images'];c.need(len(images)==1000 and sorted(r['owner'] for r in images)==list(range(1000)),'Independent owner-tag bijection')
    observed_files=set();object_count=byte_count=0
    for image in images:
        name=safe(image['file']);owner=image['owner'];c.need(name.startswith('bin/') and name.endswith('.elf') and name not in observed_files,'Unique exact compute image')
        observed_files.add(name)
        c.need({k:image[k] for k in ('bytes','sha256')}==build_inventory[name],'Replay exact ELF byte join')
        c.need(set(image['objects'])==set(expected_static),'All expected per-owner symbols')
        for symbol,obj in image['objects'].items():
            expected=expected_static[symbol].reshape(1000,-1)[owner]
            value=c.identity(expected.tobytes());recorded=source_records[(owner,symbol)]
            c.need({k:obj[k] for k in ('bytes','sha256')}==value=={k:recorded[k] for k in ('bytes','sha256')},'Compiled initializer equals actual fixture bytes')
            dtype='<f4' if symbol=='csr_values' else expected.dtype.str
            c.need(obj['shape']==[len(expected)] and obj['dtype']==dtype and 0<=obj['address'] and obj['address']+obj['bytes']<=48128,'Exact object ABI and bounded address')
            object_count+=1;byte_count+=obj['bytes']
    c.need(observed_files=={name for name in build_inventory if name.startswith('bin/') and name.endswith('.elf')},'Every actual compute ELF replayed exactly once')
    c.need(object_count==expected_objects and byte_count==replay['initialized_bytes_checked'],'All compiled initialized bytes denominator')
    fixture=HERE.parents[1]/'candidate-v1/fixture'
    fixture_raw=record(fixture/'manifest.json');c.need(c.identity(fixture_raw)['sha256']==c.FIXTURE_SHA,'Fixture manifest unchanged')
    fixture_audit_raw=record(HERE.parents[1]/'fixture-audit-v1.json')
    c.need(c.identity(fixture_audit_raw)['sha256']=='a6a9a3ed46fc9ecb96bf252d186c5b2b18eb75a59eec38cca750af6910ec9d31','Exact independent block3 fixture audit')
    fixture_audit=c.closed_json(fixture_audit_raw)
    c.need(fixture_audit['status']=='PASS_INDEPENDENT_BLOCK3_FIXTURE_AUDIT' and
        fixture_audit['manifest_sha256']==c.FIXTURE_SHA and fixture_audit['numerical_output_words']==6000 and
        fixture_audit['coefficient_terms_per_product']==1259670 and fixture_audit['descriptor_groups']==53000,'Independent full fixture audit')
    result=dict(schema='matched-geometric-two-H-compile-admission-v1',status='PASS_ACTUAL_COMPILE_ADMISSION',arm=package['arm'],
        fixture_manifest_sha256=c.FIXTURE_SHA,initializer_archive_sha256=c.INITIALIZER_SHA,
        source_manifest_sha256=candidate_sha,source_inventory=source_inventory,build_inventory=build_inventory,
        stored_compute_images=1000,max_low_memory_end=memory['max_low_memory_end'],max_low_load_end=max(loads.values()),
        all_initializers_verified=True,owner_tags_verified=1000,initialized_objects_verified=expected_objects,
        compile_ack_verified=True,compile_receipt_sha256=receipt_sha,compile_ack_sha256=ack_sha,
        compile_job=package['job'],compile_namespace=package['namespace'],initializer_replay_sha256=replay_sha,
        initializer_replay_result_sha256=replay_sha,initializer_replay_status=replay['status'],
        evidence_files=evidence,assembler_source=c.identity(c.read(__file__)),runtime_sessions_requested=0,
        numerical_execution_proven=False,performance_claimed=False)
    for name,value in evidence.items():c.need(pin(Path(name))==value,'All admission evidence unchanged')
    with Path(output).open('x',encoding='utf8') as stream:json.dump(result,stream,indent=2,sort_keys=True,allow_nan=False)
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for name in ('compile-root','replay','output'):p.add_argument('--'+name,type=Path,required=True)
    for name in ('replay-sha256','receipt-sha256','ack-sha256'):p.add_argument('--'+name,required=True)
    a=p.parse_args();result=assemble(a.compile_root,a.replay,a.replay_sha256,a.receipt_sha256,a.ack_sha256,a.output)
    print(json.dumps(dict(status=result['status'],arm=result['arm'],output_sha256=pin(a.output)['sha256'])))
