"""Independent actual generic SpMV check; all file hashes stream in4MiB chunks."""
from pathlib import Path
import importlib.util
import hashlib
import json
import struct
import tarfile
import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
EVIDENCE=ROOT/'device-evidence-v1'
REFERENCE=ROOT/'review/independent_reference.py'
spec=importlib.util.spec_from_file_location('independent_source_reference',REFERENCE)
reference=importlib.util.module_from_spec(spec);spec.loader.exec_module(reference)
CHUNK=4*1024*1024

def digest(path):
    h=hashlib.sha256()
    with path.open('rb') as handle:
        for block in iter(lambda:handle.read(CHUNK),b''):h.update(block)
    return h.hexdigest()

def small_json(path):
    if path.stat().st_size>16*1024*1024:raise ValueError('Unexpected large JSON')
    with path.open('r',encoding='utf8') as handle:return json.load(handle)

def require(ok,message):
    if not ok:raise ValueError(message)

def sections(path):
    require(path.stat().st_size<4*1024*1024,'Unexpected large ELF')
    data=path.read_bytes()
    require(data[:6]==b'\x7fELF\x02\x01','ELF format')
    at=struct.unpack_from('<Q',data,40)[0]
    size,count,string_index=struct.unpack_from('<HHH',data,58)
    rows=[struct.unpack_from('<IIQQQQIIQQ',data,at+i*size) for i in range(count)]
    sr=rows[string_index];strings=data[sr[4]:sr[4]+sr[5]]
    result=[]
    for row in rows:
        if row[2]&2 and row[3]<49152 and row[5]:
            name=strings[row[0]:].split(b'\0',1)[0].decode()
            result.append(dict(name=name,address=row[3],bytes=row[5]))
    require(any(x['name']=='.text' for x in result),'Missing text')
    ordered=sorted(result,key=lambda item:item['address'])
    for item in result:require(item['address']+item['bytes']<=49152,'Low section beyond memory')
    for a,b in zip(ordered,ordered[1:]):require(a['address']+a['bytes']<=b['address'],'Overlapping low sections')
    return result

record={'status':'FAIL','scope':'CPU-only independent source/ABI/rational-numerical and actual readback audit; no SDK/SSH/runtime invocation.'}
try:
    identity=small_json(ROOT/'package-v1/identity.json')
    require(identity['sha256']=='9a700d750b08561261ad25653593e53238d737f4c59a912044e389409b9da3a8','Expected package identity')
    package=ROOT/'package-v1/package.tar.gz'
    require(digest(package)==identity['sha256'] and package.stat().st_size==identity['bytes'],'Package changed')
    manifest=small_json(ROOT/'package-v1/manifest.json')['files']
    with tarfile.open(package,'r:gz') as archive:
        for name,item in manifest.items():
            require(item['bytes']<4*1024*1024,'Unexpected large packaged source')
            wire=archive.extractfile(name).read()
            require(len(wire)==item['bytes'] and hashlib.sha256(wire).hexdigest()==item['sha256'],'Packaged source mismatch:'+name)
            path=EVIDENCE/name
            require(path.stat().st_size==item['bytes'] and digest(path)==item['sha256'],'Retrieved source mismatch:'+name)
    retrieval=small_json(EVIDENCE/'retrieval_manifest.json')
    large=[]
    for name,item in retrieval.items():
        path=EVIDENCE/name
        require(path.stat().st_size==item['bytes'] and digest(path)==item['sha256'],'Retrieval hash mismatch:'+name)
        if item['bytes']>100*1024*1024:large.append(dict(file=name,bytes=item['bytes'],sha256=item['sha256']))
    fixture_path=EVIDENCE/'fixture.json'
    require(digest(fixture_path)=='f4f9190ace3a9fc47f34797eb0b522d962a180a96c13d3d36f1407a554861766','Frozen fixture hash')
    fixture=small_json(fixture_path)
    expected,inputs,inventory=reference.build(fixture)
    with np.load(EVIDENCE/'runtime-output/raw.npz',allow_pickle=False) as data:
        raw={name:data[name].copy() for name in data.files}
    require(set(raw)==set(expected) and len(raw)==13,'Raw output symbols')
    field_results=[]
    for name,value in raw.items():
        target=expected[name]
        require(value.shape==target.shape and value.dtype==target.dtype,'Actual dtype/shape:'+name)
        mismatches=int(np.count_nonzero(value.view(np.uint32)!=target.view(np.uint32)))
        require(mismatches==0,'Independent exact raw mismatch:'+name)
        field_results.append(dict(field=name,shape=list(value.shape),words=value.size,bit_mismatches=mismatches))
    numerical=[]
    for name in reference.FIELDS:
        actual=raw[name].astype(np.float64)
        ref=np.asarray(fixture['spmv_reference']['fp64_reference'][name],dtype=np.float64)
        bound=np.asarray(fixture['spmv_reference']['absolute_error_bound'][name],dtype=np.float64)
        violations=int(np.count_nonzero(~np.isfinite(actual)|(np.abs(actual-ref)>bound)))
        require(violations==0,'Actual FP64 bound violation:'+name)
        numerical.append(dict(field=name,scalars=actual.size,bound_violations=violations))
    operation=small_json(EVIDENCE/'operation.json')
    require(operation==dict(status='PASS_GENERIC_PAIRED_SPMV',compile_invocations=1,runtime_sessions_requested=1),'Operation status/counts')
    statuses={}
    for name in ('compile','runtime'):
        status=small_json(EVIDENCE/f'logs/{name}.status.json')
        require(status['returncode']==0 and status['timeout'] is False,'Process failed/timeout:'+name)
        statuses[name]=dict(returncode=0,timeout=False)
    require(small_json(ROOT/'launch-v1/status.json')['returncode']==0,'SSH process status')
    memory=small_json(EVIDENCE/'memory.json')
    require(memory['status']=='PASS_64_ELF_STATIC_SECTIONS' and len(memory['records'])==64,'ELF count/status')
    ends=[]
    for item in memory['records']:
        path=EVIDENCE/item['file']
        require(digest(path)==item['sha256'],'ELF digest')
        actual=sections(path)
        require(actual==item['sections'],'ELF sections differ from record')
        end=max(x['address']+x['bytes'] for x in actual)
        require(end==item['low_memory_end'],'Static endpoint differs')
        ends.append(end)
    require(sum(a.size for a in raw.values())==20032,'Output count')
    record.update(status='PASS_INDEPENDENT_ACTUAL_GENERIC_RECHECK',package_sha256=identity['sha256'],
                  package_files_verified=len(manifest),retrieval_files_verified=len(retrieval),
                  retrieval_total_bytes=sum(x['bytes'] for x in retrieval.values()),
                  large_files_stream_hashed=large,hash_chunk_bytes=CHUNK,
                  fixture_sha256=digest(fixture_path),raw_sha256=digest(EVIDENCE/'runtime-output/raw.npz'),
                  independent_reference_sha256=digest(REFERENCE),review_script_sha256=digest(Path(__file__)),
                  fields=field_results,numerical=numerical,numerical_scalars=1536,
                  arrays=13,output_words=20032,output_bytes=80128,inventory=inventory,
                  split_vs_ordered_word_differences=int(np.count_nonzero(raw['combined_history'].view(np.uint32)!=raw['csr_order_history'].view(np.uint32))),
                  operation=operation,process_statuses=statuses,elf_count=len(ends),
                  min_static_end=min(ends),max_static_end=max(ends),
                  caveats=['Static ELF low sections are not a stack certificate or full3000 fit.',
                           'One induced192row FP32SpMV is not a physical192atom QEq system or full solve.',
                           'Trace byte volume and orchestration durations are not device speed measurements.'],
                  driver_validate_called=False)
except Exception as error:record['error']=repr(error)
with (HERE/'result-corrected.json').open('x',encoding='utf8') as handle:json.dump(record,handle,indent=2,allow_nan=False)
print(json.dumps(record,indent=2))
raise SystemExit(0 if record['status'].startswith('PASS') else 1)
