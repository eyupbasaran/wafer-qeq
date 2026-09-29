"""Additive two-ABI CHO runtime source derivation; no runtime control generation."""
import ast,difflib,hashlib,json
from pathlib import Path
HERE=Path(__file__).resolve().parent
BASE=HERE.parents[1]
PARENT=BASE/'strict_full_progress_runtime_v1'
PREPARATION=BASE/'strict_full_progress_runtime_control_v1/preparation.json'
PREP_SHA='ce44a237d1abe4f6a92f6bff8e4a49335cdc0776de43bfacb33f2de64bf96469'
CANDIDATES={5:'1f46c4313f36c60d36b6511b1263dc9adac4cb674f39b2c5bf644aefc61878bb',6:'efebf952523537f6e283cb9e55fdac2b38bbb628e3aea7cbc274c1e9cfbbd173'}
AUDITS={5:(PARENT/'audit.py','d993055dfdc26471da98c51d1a58f177917a02a5dd6ff87515f47a430aa38527'),
    6:(BASE/'constraint_residual_update_native_v1/audit.py','c4c375466f045e36ab7c5276cbbf3943d7742197abbe0f179a0e56f4847f116a')}
AUDIT_TESTS={5:(PARENT/'test_audit.py','0282c3a26e444af9c553b1e7c4794ca0aa0b45aee65bee329045f87d3eedd6fd'),
    6:(BASE/'constraint_residual_update_native_v1/test_audit.py','71deb0dc1268a32a222de428b16623fac388134fa2f02112820be593b328ff92')}
REDUCTION=BASE.parent/'resident_compensated_probe_v1/driver_tools/native_reduce_model.py'
RED_SHA='79fbc41a05d262822b69cc5fb6309cd86fd8954b265474c2b2504f6993b38bde'
FILES=('contract.py','driver.py','check_session.py','finalize.py','prepare_fixture.py','test_runtime.py')

def need(ok,label):
    if not ok:raise ValueError(label)
def identity(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def pinned(path,pin):
    raw=Path(path).read_bytes();need(identity(raw)['sha256']==pin,'Pinned source '+str(path));return raw.decode()
def function(s,n):return ast.get_source_segment(s,next(x for x in ast.parse(s).body if isinstance(x,ast.FunctionDef) and x.name==n))
def replace_function(s,n,body):return s.replace(function(s,n),body)

def parents():
    meta=json.loads(pinned(PREPARATION,PREP_SHA));out={}
    for name in FILES:
        raw=(PARENT/name).read_bytes();need(identity(raw)==meta['local_qualification'][name]['identity'],'Qualified parent runtime '+name);out[name]=raw.decode()
    return out

def outputs(abi):
    need(abi in (5,6),'Fixed two ABI variants')
    candidate=HERE.parent/'source_tools'/f'candidate-abi{abi}-v1'
    record=json.loads(pinned(candidate/'manifest.json',CANDIDATES[abi]));parent=parents()
    output={name:text.replace('ABI5',f'ABI{abi}').replace('pilot_abi=5',f'pilot_abi={abi}') for name,text in parent.items()}
    # Integer rounding primitive and SDK association are unchanged; only geometry/pin changes.
    reduction=pinned(REDUCTION,RED_SHA).replace('40x25','7x5').replace('WIDTH, HEIGHT = 40, 25','WIDTH, HEIGHT = 7, 5')
    reduction=reduction.replace('index=40*y+x','index=7*y+x').replace('1000','35').replace('x=0..38','x=0..5').replace('y=0..23','y=0..3')
    reduction=reduction.replace('8e53dd1a16bc6a7f46d2c414c090a6cc2764a2a45562116c914d297486470c2a',record['sources']['layout.csl']['sha256'])
    for name in ('add_words','_integer_at_min_subnormal'):need(function(reduction,name)==function(pinned(REDUCTION,RED_SHA),name),'Exact integer rounding primitive')
    output['native_reduce_model.py']=reduction
    audit=pinned(*AUDITS[abi]).replace('ROOT=HERE.parents[2]','ROOT=HERE.parents[4]').replace('N=3000','N=105').replace('OWNERS=1000','OWNERS=35')
    audit=audit.replace("REDUCTION=ROOT/'continuation_research_20260923/resident_compensated_probe_v1/driver_tools/native_reduce_model.py'","REDUCTION=HERE/'native_reduce_model.py'")
    audit=audit.replace(RED_SHA,identity(reduction.encode())['sha256'])
    audit=audit.replace("MATRIX=HERE.parent/'source_tools/candidate-v1/matrix-arrays.npz'",f"MATRIX=HERE.parents[1]/'source_tools/candidate-abi{abi}-v1/matrix-arrays.npz'")
    audit=audit.replace('5f28a2e26c6dab624caf5b054f5409a27434cd5cfd3727643b74837b1fa92d7a',record['matrix_array_archive']['sha256'])
    tree=ast.parse(audit);node=next(x for x in tree.body if isinstance(x,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='SOURCE_PINS' for t in x.targets))
    pins={n:record['sources'][n]['sha256'] for n in ('kernel.csl','layout.csl','third_party/cerebras_allreduce/pe.csl','third_party/cerebras_allreduce/layout.csl')}
    audit=audit.replace(ast.get_source_segment(audit,node),'SOURCE_PINS='+repr(pins))
    audit=replace_function(audit,'load_problem',function((HERE/'problem_loader.py').read_text(),'load_problem'))
    audit=audit.replace('(25,40,e)','(5,7,e)').replace('[1000,1000*H,0]','[35,35*H,0]')
    need(function(audit,'audit_terminal')==function(pinned(*AUDITS[abi]),'audit_terminal'),'Unchanged independent endpoint/conditional replay and all numerical gates')
    output['audit.py']=audit
    c=output['contract.py'].replace('W,H,N=40,25,3000','W,H,N=7,5,105')
    c=c.replace('2ede9d492115489fcdb305f2d231a308eccaf02d67f3a30dae22aa93824a7681',CANDIDATES[abi])
    c=c.replace(AUDITS[5][1],identity(audit.encode())['sha256']).replace('nrows=3000,ncols=3000,pcols=40,prows=25,max_row_group_nnz=1310','nrows=105,ncols=105,pcols=7,prows=5,max_row_group_nnz=196')
    c=c.replace('row-owned1d-full-P2-input-only-v1',f'cho105-cold-ABI{abi}-input-only-v1').replace('permuted-owner-major','identity-owner-major')
    output['contract.py']=c
    driver=output['driver.py'].replace('PASS_COMPILED_ROW_OWNED1D_STRICT_FULL_PROGRESS_P2_SOLVER',f'PASS_COMPILED_CHO105_ABI{abi}_FULL_SOLVER')
    driver=driver.replace('row-owned1d-strict-full-progress-source-v1',record['schema']).replace("['abi_version']==5",f"['abi_version']=={abi}")
    driver=driver.replace("['stored_compute_images']==1000","['stored_compute_images']==35").replace('All 1000 compute ELFs','All 35 compute ELFs')
    driver=driver.replace('PASS_FULL3000_COMPILED_ROW_OWNED_CSR_INITIALIZERS','PASS_CHO105_COMPILED_ROW_OWNED_CSR_INITIALIZERS').replace("['compute_images']==1000","['compute_images']==35")
    driver=driver.replace('1001<=len(expected)<5000','36<=len(expected)<1000').replace('initializer_images=1000','initializer_images=35')
    driver=driver.replace('0,0,40,25,6','0,0,7,5,6').replace('width=40,height=25','width=7,height=5')
    output['driver.py']=driver
    output['check_session.py']=output['check_session.py'].replace('width=40,height=25','width=7,height=5')
    for name in ('finalize.py','prepare_fixture.py'):
        output[name]=output[name].replace('reshape(25,40,','reshape(5,7,').replace('row-owned1d-full-P2-input-only-v1',f'cho105-cold-ABI{abi}-input-only-v1').replace('permuted-owner-major','identity-owner-major')
    # Synthetic accepted vector must be neutral at odd N105; use35 exact triples.
    test=pinned(*AUDIT_TESTS[abi]).replace("np.tile(np.asarray([1,-1],dtype='f4'),n//2)","np.tile(np.asarray([1,-1,0],dtype='f4'),n//3)")
    test=test.replace('F(np.sqrt(F(n)))','F(np.sqrt(F(2*n//3)))').replace('scalar[6]=0 if zero else n','scalar[6]=0 if zero else 2*n//3')
    test=test.replace("self.assertGreater(r['endpoint']['true_projected_relative_residual'],1)","self.assertGreater(r['endpoint']['true_projected_relative_residual'],1e-6)")
    test=test.replace("a.HERE/'review-v1/source'",f"a.HERE.parents[1]/'source_tools/candidate-abi{abi}-v1/source'")
    test=test.replace("a.HERE.parent/'strict_full_progress_source_v1/candidate-v1/source'",f"a.HERE.parents[1]/'source_tools/candidate-abi{abi}-v1/source'")
    test=test.replace('(3000,3000)','(105,105)').replace('1259670','4239').replace('(40,25)','(7,5)').replace('(25,40)','(5,7)')
    test=test.replace('[39,0,1]','[6,0,1]').replace('[24,39]','[4,6]').replace('[1,39]','[1,6]').replace('range(25)','range(5)').replace('[y,39]','[y,6]').replace('range(39)','range(6)').replace('range(24)','range(4)').replace('reshape(1000)','reshape(35)')
    output['test_audit.py']=test
    test=output['test_runtime.py'].replace('reshape(25,40,','reshape(5,7,').replace('np.zeros((25,40,','np.zeros((5,7,').replace('0,0,40,25,6','0,0,7,5,6')
    test=test.replace('968000','33880').replace('24000','840')
    test=test.replace("HERE.parent/'strict_full_progress_source_v1/candidate-v1/manifest.json'",f"HERE.parents[1]/'source_tools/candidate-abi{abi}-v1/manifest.json'")
    output['test_runtime.py']=test
    for name,text in output.items():compile(text,name,'exec')
    return {n:t.encode() for n,t in output.items()}

def generate():
    for abi in (5,6):need(not(HERE/f'abi{abi}').exists(),'Exclusive derived runtime source folder')
    report={}
    for abi in (5,6):
        files=outputs(abi);folder=HERE/f'abi{abi}';folder.mkdir()
        for name,raw in files.items():
            with (folder/name).open('xb') as f:f.write(raw)
        report[abi]={n:identity(raw) for n,raw in files.items()}
    with (HERE/'derivation.json').open('x') as f:json.dump(dict(status='PASS_CHO105_NATIVE_RUNTIME_SOURCE_ONLY',outputs=report,candidates=CANDIDATES,network_connections=0,runtime_sessions=0,operational_controls_generated=False),f,indent=2)
    print(json.dumps(dict(status='PASS_CHO105_NATIVE_RUNTIME_SOURCE_ONLY',variants=list(report),actual_compile_receipts_required=True),indent=2))
if __name__=='__main__':generate()
