"""Exact preserved compile-record defect, independently verified real matrix/ELFs."""
import hashlib,json
from pathlib import Path
HERE=Path(__file__).resolve().parent
RECEIPT='5c9c5c307c30b42731aafd9a1ebf34d460aeeca41203af0a6a1ec81409e07779'
OP_SHA='29c5a0eea06d9bdcbd45ddd00515033c75bb98cac5736c5f67c0840d923e89f3'
CANDIDATE_SHA='9b0fb1812b3e11478edfd2344c4ffd295f9d6947c60f24584c75fdaad2c9ba02'
MALFORMED='1b2b987fe9490cf89bcfc578a32d57b98937cae4eb5ee4f2a5e2d811e856fd'
ACTUAL='1b2b987fe9490cf89bcfc578a32d57b98937cae4eb5ee4f2a5e2e2d811e856fd'
INIT_SHA='ae043d75190b022aea6f6cf77da8693cd2947ddbf6241404807924329248e887'
HELPER_SHA='af710d6d791d173edd4d07eae94702b45d02d6f55ec1715e18fccd5df9135239'
def need(v,s):
    if not bool(v):raise ValueError(s)
def identity(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def admit_record(op,receipt,candidate):
    need(receipt==RECEIPT and candidate==CANDIDATE_SHA,'Only the actual recorded defective compile')
    need(len(MALFORMED)==62 and len(ACTUAL)==64 and MALFORMED!=ACTUAL,'Malformed field is not a SHA-256')
    need(op['input_arrays_sha256']==MALFORMED and op['candidate_manifest_sha256']==candidate,'Exact disclosed metadata defect only')
    return True
def independent_join(compiled,load,read):
    compiled=Path(compiled);candidate=HERE.parent/'candidate-v2';seen={}
    def raw(path,pin=None):
        path=Path(path);need(path.is_file() and not path.is_symlink(),'Regular evidence '+str(path))
        data=path.read_bytes();digest=identity(data);seen[str(path.resolve())]=digest
        if pin:need(digest['sha256']==pin,'Exact metadata exception evidence '+str(path))
        return data
    receipt=json.loads(raw(compiled/'retrieval-manifest.json',RECEIPT))
    opbytes=raw(compiled/'operation.json',OP_SHA);op=json.loads(opbytes)
    cmbytes=raw(candidate/'manifest.json',CANDIDATE_SHA);cm=json.loads(cmbytes)
    need(raw(compiled/'candidate-manifest.json')==cmbytes,'Compiled exact candidate bytes')
    need(receipt['files']['operation.json']==identity(opbytes),'Closed receipt operation join')
    admit_record(op,RECEIPT,CANDIDATE_SHA)
    archive=raw(candidate/'matrix-arrays.npz',ACTUAL)
    need(cm['carried_parent_files']['matrix-arrays.npz']==identity(archive),'Actual matrix archive is correctly identified by candidate')
    for n,pin in cm['carried_parent_files'].items():need(identity(raw(candidate/n))==pin,'Every unchanged carried matrix input '+n)
    initbytes=raw(compiled/'initializer-manifest.json',INIT_SHA)
    need(initbytes==raw(candidate/'initializer-manifest.json'),'Original initializer manifest unchanged')
    for n in ('memory.json','initialized-memory.json','elf_gate.py','elf_initializers.py'):
        need(identity(raw(compiled/n))==receipt['files'][n],'Receipt authenticated verifier/proof '+n)
    raw(compiled/'elf_initializers.py',HELPER_SHA)
    gate=load(compiled/'elf_gate.py','metadata_exception_elf_gate')
    helper=load(compiled/'elf_initializers.py','metadata_exception_initializer_gate')
    params=dict(nrows=105,ncols=105,pcols=7,prows=5,max_row_group_nnz=196)
    memory=gate.inspect_build(compiled/'build',params,fabric_width=14,offset_x=4,offset_y=1)
    initialized=helper.inspect_build(compiled/'build',json.loads(initbytes))
    need(memory==read(compiled/'memory.json') and initialized==read(compiled/'initialized-memory.json'),'Independent full ELF and CSR proof replay')
    need(memory['stored_compute_images']==35 and memory['max_low_memory_end']==35952<=48128,'Actual unchanged static fit')
    need(initialized['compute_images']==35 and initialized['logical_elements_checked']==13860 and initialized['matrix_bytes_checked']==41720,'Every matrix initializer checked')
    for path,pin in seen.items():need(identity(Path(path).read_bytes())==pin,'Evidence unchanged after independent replay')
    return dict(status='PASS_EXACT_COMPILE_METADATA_DEFECT_INDEPENDENTLY_JOINED',compile_receipt_sha256=RECEIPT,
        preserved_operation_sha256=OP_SHA,recorded_input_arrays_field=MALFORMED,recorded_field_is_valid_sha256=False,
        actual_matrix_archive_sha256=ACTUAL,candidate_manifest_sha256=CANDIDATE_SHA,independent_compute_images=35,
        independent_initializer_elements=13860,independent_initializer_bytes=41720,all_evidence_preserved=True,
        compile_evidence_modified=False,metadata_field_reinterpreted_as_valid_hash=False,new_compile_calls=0,new_runtime_sessions=0)
