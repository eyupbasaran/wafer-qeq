"""Source-only v4 admission for one preserved malformed metadata field."""
import difflib,hashlib,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;PARENT=HERE.parent/'qualification_v3'
PINS={'prepare_outer.py':'afe6b7cd6fa6ab29a549b0c1c1d02f89e3dc22b930922447fd1bd80a61397372',
    'finalize_outer.py':'e0f1f68d488cdcc9418e889958569449eea8b1e17db7fe79277ffe1e57a85d62'}
CORE=('contract.py','driver.py','check_session.py','audit.py','fixture.py','PLAN.md')
def need(v,s):
    if not v:raise ValueError(s)
def identity(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def once(s,a,b):need(s.count(a)==1,'Exact v4 anchor '+a);return s.replace(a,b,1)
def outputs():
    old={n:(PARENT/n).read_bytes() for n in (*PINS,*CORE)}
    for n,pin in PINS.items():need(identity(old[n])['sha256']==pin,'Pinned previous host source '+n)
    frozen=json.loads((PARENT/'CORE_SOURCE_FREEZE.json').read_bytes())
    for n in CORE:need(identity(old[n])==frozen['files'][n],'Frozen unchanged component core '+n)
    out=dict(old);s=old['prepare_outer.py'].decode()
    s=once(s,'\nimport driver\n','\nimport driver\nimport compile_metadata as metadata\n')
    for a,b in [('runtime_control_v3','runtime_control_v4'),('qeq-cho105-paired-operator-runtime-v3-20260923','qeq-cho105-paired-operator-runtime-v4-20260923'),
        ('qeq-cho105-paired-operator-20260923-runtime-v3','qeq-cho105-paired-operator-20260923-runtime-v4'),('cho105-paired-operator-runtime-v3','cho105-paired-operator-runtime-v4')]:s=s.replace(a,b)
    s=once(s,"FIXTURE=HERE/'fixture-v1'","FIXTURE=HERE.parent/'qualification_v3/fixture-v1'")
    s=once(s,"    exec(code,m.__dict__)\n    return m",'''    code=code.replace("and op['input_arrays_sha256']=='"+metadata.ACTUAL+"'", "and metadata.admit_record(op,expected,c.CANDIDATE_SHA)")
    need('metadata.admit_record' in code and metadata.ACTUAL not in code,'Replace only metadata hash equality')
    code=code.replace('    return result', '    result["preserved_compile_metadata_defect"]=metadata.independent_join(COMPILED,load,read)\\n    return result')
    m.metadata=metadata
    exec(code,m.__dict__)
    return m''')
    anchor="    made['remote_once.py']=remote.encode()"
    insert='''    # This exact recorded field is malformed; never treat it as a matrix SHA.
    old="and operation['input_arrays_sha256'] == '"+metadata.ACTUAL+"'"
    new="and operation['input_arrays_sha256'] == '"+metadata.MALFORMED+"' and COMPILE_RECEIPT_SHA == '"+metadata.RECEIPT+"' and item(files['provenance/operation.json'])['sha256'] == '"+metadata.OP_SHA+"'"
    need(remote.count(old)==1,'One preserved operation metadata check');remote=remote.replace(old,new)
    old="'Qualified original represented matrix'"
    need(remote.count(old)==1,'One metadata scope label');remote=remote.replace(old,"'Exact preserved malformed compile metadata; matrix established independently'")
    old="    return dict(compile_receipt_sha256=COMPILE_RECEIPT_SHA, build_files=len(actual),"
    new="    need(candidate['carried_parent_files']['matrix-arrays.npz']==dict(bytes=14680,sha256='"+metadata.ACTUAL+"'),'Correct matrix identity in exact candidate')\\n"+old
    need(remote.count(old)==1,'Candidate matrix provenance insertion');remote=remote.replace(old,new)
    remote=remote.replace('cold_start=True, pilot_abi=7, geometry=[7,5], full_solver_requested=False,',
        "cold_start=True, pilot_abi=7, geometry=[7,5], full_solver_requested=False, compile_operation_metadata_defect_disclosed=True, recorded_matrix_field_valid_sha256=False,")
'''+anchor
    s=once(s,anchor,insert)
    start=s.index('def qualification_paths():');end=s.index('\ndef prepare(',start)
    s=s[:start]+'''def qualification_paths():
    m=parent();paths={n:HERE/n for n in ('prepare_outer.py','finalize_outer.py','contract.py','fixture.py','driver.py','audit.py',
        'check_session.py','compile_metadata.py','derive.py','test_actual.py','tests-v1/result.json','PLAN.md','METADATA_DEFECT.md','changes.diff')}
    paths.update({'prior-core-freeze':HERE.parent/'qualification_v3/CORE_SOURCE_FREEZE.json',
        'prior-core-tests':HERE.parent/'qualification_v3/core-tests-v1/result.json',
        'prior-outer-tests':HERE.parent/'qualification_v3/outer-tests-v1/result.json',
        'prior-prepare-failure':HERE.parent/'qualification_v3/prepare-bound-v1/result.json',
        'parent-CHO-v3-prepare':PARENT,'parent-detached':DETACHED,'compile-deriver':COMPILE_BASE/'derive.py',
        'paired-candidate':HERE.parent/'candidate-v2/manifest.json','actual-matrix-archive':HERE.parent/'candidate-v2/matrix-arrays.npz',
        'parent-CHO-v3-finalizer':PARENT.parent/'finalize_outer_v3.py','preserved-input-manifest':FIXTURE/'manifest.json',
        'mock-main-helper':PARENT.parent.parent/'mock_remote_preflight.py'})
    for n in m.TEMPLATE_PINS:paths['transport-parent-'+n]=m.TEMPLATES/n
    paths.update(m.detached.qualification_paths());return paths
'''+s[end:]
    out['prepare_outer.py']=s.encode()
    # Finalizer uses current prepare module, which replays and reports the exception.
    for n,raw in out.items():
        if n.endswith('.py'):compile(raw,n,'exec')
    return out,old
def generate():
    out,old=outputs();need(not any((HERE/n).exists() for n in (*out,'changes.diff')),'Fresh v4 sources only')
    for n,raw in out.items():
        with (HERE/n).open('xb') as f:f.write(raw)
    diff=''.join(''.join(difflib.unified_diff(old[n].decode().splitlines(True),raw.decode().splitlines(True),fromfile='qualification_v3/'+n,tofile='qualification_v4/'+n)) for n,raw in out.items())
    with (HERE/'changes.diff').open('x',encoding='utf-8') as f:f.write(diff)
    print(json.dumps(dict(status='PASS_EXACT_METADATA_DEFECT_ADAPTER_SOURCE_ONLY',files={n:identity(v) for n,v in out.items()},remote_operations=0),indent=2))
if __name__=='__main__':generate()
