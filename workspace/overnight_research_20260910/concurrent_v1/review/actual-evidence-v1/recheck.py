"""Independent read-only check of the concurrent prototype's actual evidence."""
from pathlib import Path
import hashlib
import importlib.util
import json
import struct
import tarfile
import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
WORKSPACE=ROOT.parents[1]
EVIDENCE=ROOT/'device-evidence-v1'
OLD=WORKSPACE/'halo_transport_prototype_20260909/paired_spmv_v1'
REVIEW=ROOT/'review/test_concurrent_outputs.py'
spec=importlib.util.spec_from_file_location('independent_concurrent_reference',REVIEW)
reference=importlib.util.module_from_spec(spec);spec.loader.exec_module(reference)

def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def require(ok,message):
    if not ok:raise ValueError(message)

def elf_sections(path):
    data=path.read_bytes()
    require(data[:6]==b'\x7fELF\x02\x01','Expected ELF64 little-endian')
    at=struct.unpack_from('<Q',data,40)[0]
    size,count,strings=struct.unpack_from('<HHH',data,58)
    rows=[struct.unpack_from('<IIQQQQIIQQ',data,at+i*size) for i in range(count)]
    stringrow=rows[strings]
    text=data[stringrow[4]:stringrow[4]+stringrow[5]]
    result=[]
    for row in rows:
        name=text[row[0]:].split(b'\0',1)[0].decode()
        if row[2]&2 and row[3]<49152 and row[5]:
            result.append({'name':name,'address':row[3],'bytes':row[5]})
    for item in result:require(item['address']+item['bytes']<=49152,'Section exceeds local static range')
    ordered=sorted(result,key=lambda item:item['address'])
    for left,right in zip(ordered,ordered[1:]):
        require(left['address']+left['bytes']<=right['address'],'Overlapping static ELF sections')
    require(any(item['name']=='.text' for item in result),'Missing core text')
    return result

record={'status':'FAIL','scope':'CPU-only recheck of captured simulator arrays and custody; no driver.validate, SSH, compile or runtime.'}
try:
    package=ROOT/'package-v1/package.tar.gz'
    identity=json.loads((ROOT/'package-v1/identity.json').read_bytes())
    require(identity['sha256']=='b39512a9dfd30b8f17d7ddc0c0db8db8253f39dc93be76063fa159e8ac20ef51','Expected package identity')
    require(digest(package)==identity['sha256'] and package.stat().st_size==identity['bytes'],'Package changed')
    manifest=json.loads((ROOT/'package-v1/manifest.json').read_bytes())['files']
    with tarfile.open(package,'r:gz') as archive:
        for name,item in manifest.items():
            wire=archive.extractfile(name).read()
            require(len(wire)==item['bytes'] and hashlib.sha256(wire).hexdigest()==item['sha256'],'Packaged file mismatch: '+name)
            path=EVIDENCE/name
            require(path.stat().st_size==item['bytes'] and digest(path)==item['sha256'],'Retrieved source mismatch: '+name)
    retrieval=json.loads((EVIDENCE/'retrieval_manifest.json').read_bytes())
    for name,item in retrieval.items():
        path=EVIDENCE/name
        require(path.stat().st_size==item['bytes'] and digest(path)==item['sha256'],'Retrieval mismatch: '+name)
    fixture_path=EVIDENCE/'toy-fixture.json'
    require(digest(fixture_path)=='88955cfd9a9ef0f88491ccddddf06daa555c70706b42c908121b8d08348129db','Frozen fixture changed')
    fixture=json.loads(fixture_path.read_bytes())
    expected=reference.independent_raw(fixture)
    test=reference.numerical.ActualOutputTests('test_all_fp64_references_and_bounds_against_exact_graph_products')
    test.fixture=fixture;test.test_all_fp64_references_and_bounds_against_exact_graph_products()
    with np.load(EVIDENCE/'runtime-output/raw.npz',allow_pickle=False) as loaded:
        raw={name:loaded[name].copy() for name in loaded.files}
    with np.load(OLD/'device-evidence-v1/runtime-output/raw.npz',allow_pickle=False) as loaded:
        baseline={name:loaded[name].copy() for name in loaded.files}
    require(set(raw)==set(expected) and len(raw)==16,'Raw output fieldset')
    require(len(baseline)==13 and sum(array.size for array in baseline.values())==1772,'Baseline size')
    for name,array in raw.items():
        target=expected[name]
        require(array.shape==target.shape and array.dtype==target.dtype,'Output dtype/shape: '+name)
    for name,array in baseline.items():
        require(np.array_equal(raw[name].view(np.uint32),array.view(np.uint32)),'Baseline mismatch: '+name)
        require(np.array_equal(raw[name].view(np.uint32),expected[name].view(np.uint32)),'Independent exact mismatch: '+name)
    require(np.array_equal(raw['phase_history'],expected['phase_history']),'Phase role/mask/completion mismatch')
    arrivals=raw['arrival_history'].reshape(4,3,4,2,9)
    sources=raw['arrival_source'].reshape(4,3,4,2)
    orders=[]
    for epoch_index,epoch in enumerate(fixture['epochs']):
        packets={(packet['source_owner'],packet['destination_owner']):packet['words'] for packet in epoch['packets']}
        for phase,edges in enumerate(reference.PHASES):
            for owner in range(4):
                needed={s for s,d in edges if d==owner}
                live=[int(word) for word in sources[owner,epoch_index,phase,:len(needed)]]
                require(set(live)==needed and len(live)==len(set(live)),'Arrival source set/uniqueness')
                require(np.all(sources[owner,epoch_index,phase,len(needed):]==0xffffffff),'Unused source sentinel')
                for arrival in range(2):
                    target=np.full(9,0xdeadbeef,dtype=np.uint32)
                    if arrival<len(live):
                        words=packets[live[arrival],owner]
                        target[:len(words)]=words
                        for index in range(0,len(words),3):
                            tag=words[index]
                            require(tag>>16==epoch_index+1,'Packet epoch')
                            slot=tag&65535
                            require(fixture['owners'][owner]['device_arrays']['expected_source'][slot]==live[arrival],'Source from destination slot')
                    require(np.array_equal(arrivals[owner,epoch_index,phase,arrival],target),'Arrival payload/poison mismatch')
                if live:orders.append({'epoch':epoch_index+1,'phase':phase,'destination_owner':owner,'source_order':live})
    numerical=[]
    for name in reference.numerical.FIELDS:
        actual=raw[name].astype(np.float64)
        fp64=np.asarray(fixture['spmv_reference']['fp64_reference'][name],dtype=np.float64)
        bounds=np.asarray(fixture['spmv_reference']['absolute_error_bound'][name],dtype=np.float64)
        violations=int(np.count_nonzero(~np.isfinite(actual)|(np.abs(actual-fp64)>bounds)))
        require(violations==0,'FP64 bound violation: '+name)
        numerical.append({'field':name,'scalar_results':actual.size,'bit_mismatches':0,'bound_violations':violations})
    operation=json.loads((EVIDENCE/'operation.json').read_bytes())
    require(operation=={'status':'PASS_TINY_CONCURRENT_PAIRED_SPMV','compile_invocations':1,'runtime_sessions_requested':1},'Operation status/counts')
    statuses={}
    for name in ('compile','runtime'):
        status=json.loads((EVIDENCE/f'logs/{name}.status.json').read_bytes())
        require(status['returncode']==0 and status['timeout'] is False,'Process failed or timed out: '+name)
        statuses[name]={'returncode':status['returncode'],'timeout':status['timeout']}
    require(json.loads((ROOT/'launch-v1/status.json').read_bytes())['returncode']==0,'Transport exit')
    memory=json.loads((EVIDENCE/'memory.json').read_bytes())
    require(memory['status']=='PASS_FOUR_TINY_ELF_STATIC_SECTIONS' and len(memory['records'])==4,'Static memory record')
    ends=[]
    for item in memory['records']:
        path=EVIDENCE/item['file']
        require(digest(path)==item['sha256'],'ELF identity')
        sections=elf_sections(path)
        require(sections==item['sections'],'ELF sections differ from recorded memory')
        end=max(section['address']+section['bytes'] for section in sections)
        require(end==item['low_memory_end'],'ELF static endpoint mismatch')
        ends.append(end)
    words=sum(array.size for array in raw.values())
    require(words==3020,'Actual output word count')
    record.update(status='PASS_INDEPENDENT_ACTUAL_CONCURRENT_RECHECK',
                  package_sha256=identity['sha256'],package_files_verified=len(manifest),retrieval_files_verified=len(retrieval),
                  raw_sha256=digest(EVIDENCE/'runtime-output/raw.npz'),fixture_sha256=digest(fixture_path),
                  review_script_sha256=digest(Path(__file__)),independent_reference_sha256=digest(REVIEW),
                  raw_arrays=16,raw_u32_words=words,raw_bytes=words*4,
                  baseline_arrays_exact=13,baseline_u32_words_exact=1772,
                  numerical=numerical,numerical_scalars=288,arrival_orders=orders,
                  operation=operation,process_statuses=statuses,elf_static_ends=ends,max_elf_static_end=max(ends),
                  memory_caveat='Static low-address sections only; no stack certificate or scaled-workload fit.',
                  concurrency_caveat='Source orders record actual arrival order; no cycle-level overlap or speedup is inferred.',
                  driver_validate_called=False)
except Exception as error:record['error']=repr(error)
with (HERE/'result.json').open('x',encoding='utf8') as handle:json.dump(record,handle,indent=2,allow_nan=False)
print(json.dumps(record,indent=2))
raise SystemExit(0 if record['status'].startswith('PASS') else 1)
