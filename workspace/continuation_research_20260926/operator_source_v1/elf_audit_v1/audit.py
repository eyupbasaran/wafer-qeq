"""Read-only all-owner ELF initializer replay, using the retained strict parser."""
import argparse, hashlib, json, re, struct, sys, types
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
PARSER=ROOT/'continuation_research_20260923/row_owned_1d_baseline_v1/concurrent_halo_initializer_replay_v1/elf_metadata.py'
PARSER_SHA='6469be27235e969c7ee21443a29dcc7d7c7d7d2ceaec4bea5a7c10f675dcc26d'
COMMON={'csr_values':(1327,'<f4'),'csr_columns':(1327,'<u2'),'csr_rowptr':(4,'<u4'),'owner_tag':(1,'<u4')}
SPARSE={'local_masks':(100,'<u4'),'farther_masks':(104,'<u4'),'rank_prefix':(26,'<u2'),
 'incoming_counts':(24,'<u2'),'outgoing_counts':(26,'<u2'),'descriptor_words':(609,'<u2'),'descriptor_offsets':(54,'<u2')}
DTYPES={'float32':'<f4','uint16':'<u2','uint32':'<u4','<f4':'<f4','<u2':'<u2','<u4':'<u4'}

def need(ok,label):
    if not bool(ok):raise ValueError(label)
def ident(raw):return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
def read(path,limit=64*1024**2):
    p=Path(path);need(p.is_file() and not p.is_symlink(),'Regular non-symlink file')
    a=p.stat();need(a.st_size<=limit,'Bounded read');raw=p.read_bytes();b=p.stat()
    need((a.st_size,a.st_mtime_ns)==(b.st_size,b.st_mtime_ns) and len(raw)==a.st_size,'Stable read');return raw
def parser(objects):
    raw=read(PARSER);need(ident(raw)['sha256']==PARSER_SHA,'Pinned preserved ELF parser')
    m=types.ModuleType('preserved_initialized_objects');m.__file__=str(PARSER)
    exec(compile(raw,str(PARSER),'exec'),m.__dict__)
    m.OBJECTS=dict(objects)
    return m

def expected(manifest):
    need(manifest['schema']=='matched-full3000-operator-source-v1' and manifest['arm'] in ('dense','sparse'),'Exact source schema and arm')
    need(manifest['params']=={'pcols':40,'prows':25} and manifest['RHS']==1 and manifest['operator_entries']==2,'Exact full3000 R1 two-entry scope')
    objects=dict(COMMON)
    if manifest['arm']=='sparse':objects.update(SPARSE)
    owners={o:{} for o in range(1000)}
    need(len(manifest['initializers'])==1000*len(objects),'Closed initializer record census')
    for item in manifest['initializers']:
        o=item['owner'];name=item['symbol']
        need(type(o) is int and 0<=o<1000 and (item['x'],item['y'])==(o%40,o//40),'All logical owner coordinates')
        need(name in objects and name not in owners[o],'Closed unique per-owner object set')
        count,dtype=objects[name]
        need(item['shape']==[count] and DTYPES.get(item['dtype'])==dtype and item['bytes']==count*int(dtype[-1]),'Exact source object ABI')
        need(re.fullmatch('[0-9a-f]{64}',item['sha256']) is not None,'Exact object digest')
        need(item['initializer_name']==('local_rank_prefix' if name=='rank_prefix' else name),'Exact initializer/native symbol join')
        if name=='owner_tag':need(item['sha256']==ident(struct.pack('<I',o))['sha256'],'Exact owner-tag payload')
        owners[o][name]={**item,'dtype':dtype}
    need(all(set(v)==set(objects) for v in owners.values()),'Every expected object on every owner')
    return objects,owners

def load_consistency(raw,parsed):
    """Also rule out conflicting aliases over PROGBITS bytes, beyond old parser."""
    h=struct.unpack_from('<HHIQQQIHHHHHH',raw,16)
    loads=[struct.unpack_from('<IIQQQQQQ',raw,h[4]+h[8]*i) for i in range(h[9])]
    for obj in parsed['objects'].values():
        address,size=obj['address'],obj['bytes'];pos=obj['file_offset']
        payload=bytes(size) if pos is None else raw[pos:pos+size]
        for p in loads:
            if p[0]!=1:continue
            lo=max(address,p[3]);hi=min(address+size,p[3]+p[5])
            if lo<hi:need(raw[p[2]+lo-p[3]:p[2]+hi-p[3]]==payload[lo-address:hi-address],'Every overlapping PT_LOAD file payload agrees')
            lo=max(address,p[3]+p[5]);hi=min(address+size,p[3]+p[6])
            if lo<hi:need(payload[lo-address:hi-address]==bytes(hi-lo),'Every overlapping PT_LOAD zero tail agrees')

def replay_one(raw,reader,expected_owner):
    parsed=reader.initialized_objects(raw);load_consistency(raw,parsed)
    owner=parsed['owner'];need(owner in expected_owner,'Owner tag in exact logical range')
    for name,obj in parsed['objects'].items():
        want=expected_owner[owner][name]
        need(all(obj[k]==want[k] for k in ('bytes','shape','dtype','sha256')),'Exact linked initializer '+str(owner)+'/'+name)
    parsed.pop('candidate_fabric_coordinates',None)
    return parsed

def inspect_build(build,manifest):
    objects,owners=expected(manifest);reader=parser(objects);build=Path(build)
    need(build.is_dir() and not build.is_symlink() and (build/'bin').is_dir(),'Existing compiler build directory')
    tree=list((build/'bin').rglob('*'));need(not any(p.is_symlink() for p in tree),'No symlinks in compute image directory')
    paths=sorted(p for p in tree if p.is_file() and p.suffix.lower()=='.elf')
    need(len(paths)==1000 and all(p.parent==build/'bin' and p.suffix=='.elf' for p in paths),'Exactly1000 closed top-level compute ELFs')
    seen=set();records=[];total=0;elements=0
    for path in paths:
        raw=read(path,16*1024**2);parsed=replay_one(raw,reader,owners);o=parsed['owner']
        need(o not in seen,'One ELF per exact owner tag');seen.add(o)
        total+=sum(item['bytes'] for item in parsed['objects'].values())
        elements+=sum(item['shape'][0] for item in parsed['objects'].values())
        records.append({'file':path.relative_to(build).as_posix(),**ident(raw),**parsed})
    need(seen==set(range(1000)),'All1000 logical owners covered')
    for record in records:need(ident(read(build/record['file']))=={k:record[k] for k in ('bytes','sha256')},'ELF stable after complete replay')
    return {'status':'PASS_ALL1000_EXACT_OPERATOR_ELF_INITIALIZERS','arm':manifest['arm'],'compute_images':1000,
      'initialized_objects_checked':1000*len(objects),'initialized_bytes_checked':total,'logical_elements_checked':elements,
      'parser_sha256':PARSER_SHA,'images':records,'owner_attribution':'Exact initialized owner_tag plus all CSR and arm metadata bytes',
      'runtime_placement_verified':False,'authoritative_paddr_coordinate_encoding_verified':False,
      'total_image_memory_fit_verified':False,'transport_liveness_verified':False,'numerical_operator_qualified':False,
      'compiler_or_transport_custody_verified':False,'performance_claimed':False}

def run(build,manifest_path,manifest_sha,output):
    output=Path(output);need(not output.exists(),'Fresh audit namespace');output.mkdir(parents=True)
    raw=read(manifest_path);need(ident(raw)['sha256']==manifest_sha,'Exact caller-pinned candidate manifest')
    manifest=json.loads(raw);candidate=Path(manifest_path).parent
    before={}
    for name,pin in manifest['sources'].items():
        need(not Path(name).is_absolute() and '..' not in Path(name).parts,'Source namespace confinement')
        current=ident(read(candidate/'source'/name));need(current==pin,'Frozen candidate source '+name);before[name]=current
    need(len(before)==1004,'Closed1000initializers+kernel+layout+2libraries')
    result={'status':'FAIL_OPERATOR_ELF_INITIALIZER_REPLAY'}
    try:
        result=inspect_build(build,manifest)
        for name,pin in before.items():need(ident(read(candidate/'source'/name))==pin,'Sources unchanged through ELF replay')
        need(read(manifest_path)==raw,'Manifest unchanged through replay')
    except Exception as exc:result={'status':'FAIL_OPERATOR_ELF_INITIALIZER_REPLAY','error':repr(exc)}
    result['candidate_manifest']={'path':str(Path(manifest_path).resolve()),**ident(raw)}
    with (output/'result.json').open('x',encoding='utf8') as f:json.dump(result,f,indent=2,allow_nan=False);f.write('\n')
    print(json.dumps({k:result[k] for k in ('status','error','compute_images','initialized_objects_checked','initialized_bytes_checked') if k in result}))
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--build',type=Path,required=True);p.add_argument('--manifest',type=Path,required=True)
    p.add_argument('--manifest-sha256',required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    r=run(a.build,a.manifest,a.manifest_sha256,a.output);raise SystemExit(0 if r['status'].startswith('PASS_') else 2)
