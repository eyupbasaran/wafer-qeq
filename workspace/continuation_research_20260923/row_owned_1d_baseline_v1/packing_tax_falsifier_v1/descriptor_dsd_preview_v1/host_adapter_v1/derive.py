"""In-memory portable ABI2 driver/auditor source; never emits a candidate."""
import ast,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent;PACK=HERE.parents[1]
PINS={'driver.py':'59b73c7b8a01296bab3f48316b7bc2f2a0478d122ea71989571b05c5bdcb1fcd',
      'contract.py':'34d2b22005fa0e17e971d5256cad749504b92c26dbf3c41d2a1e80e953d22004'}
def need(value,label):
    if not value:raise ValueError(label)
def once(source,before,after):need(source.count(before)==1,'Exact one source anchor '+before);return source.replace(before,after,1)
def sources():
    originals={n:(PACK/'candidate-v1'/n).read_bytes() for n in PINS}
    for name,raw in originals.items():need(hashlib.sha256(raw).hexdigest()==PINS[name],'Frozen parent '+name)
    s=originals['driver.py'].decode()
    changes=[('def run(build,fixture,output,sdk_loader=None):','def run(build,fixture,output,fixture_sha256,sdk_loader=None):'),
        ('c.load_fixture(fixture)','c.load_fixture(fixture,fixture_sha256)'),
        ('data_type=MemcpyDataType.MEMCPY_32BIT,order=MemcpyOrder.COL_MAJOR,nonblock=False)',
         'data_type=MemcpyDataType.MEMCPY_16BIT if name in c.DESCRIPTORS else MemcpyDataType.MEMCPY_32BIT,order=MemcpyOrder.COL_MAJOR,nonblock=False)'),
        ("if name=='time_words' else", "if name=='time_words' or name in c.DESCRIPTORS else"),
        ("c.need(str(params.get('cases'))=='14' and str(params.get('capacity'))=='1276','Compiled dimensions')",
         "c.need({k:int(v) for k,v in params.items()}==dict(cases=14,capacity=1276,descriptor_capacity=meta['descriptor_capacity']),'Exact ABI2 compiled dimensions')"),
        ("c.same(pre[name],value)","c.wire_same(name,pre[name],value)"),
        ("c.same(end[name],value)","c.wire_same(name,end[name],value)"),
        ('fixture_sha256=c.FIXTURE_SHA,input_sha256=c.INPUT_SHA,','fixture_sha256=fixture_sha256,input_sha256=c.INPUT_SHA,descriptor_archive_sha256=meta[\'descriptor_archive\'][\'sha256\'],abi=2,'),
        ("a=p.parse_args();r=run(a.build,a.fixture,a.output);", "p.add_argument('--fixture-manifest-sha256',required=True)\n    a=p.parse_args();r=run(a.build,a.fixture,a.output,a.fixture_manifest_sha256);")]
    for before,after in changes:s=once(s,before,after)
    auditor=(PACK/'native_preview/audit_saved.py').read_bytes();need(hashlib.sha256(auditor).hexdigest()=='d0b5f59eb68df429a5ed8e9ee15c4e857f53cd23c152b7254e2f079e8f47b5a8','Pinned scalar raw auditor')
    a=auditor.decode()
    a=once(a,'PASS_ALL_PACKING_TAX_RAW_WORDS_AND_LOCAL_CLOCKS','PASS_ALL_ABI2_DESCRIPTOR_PACKING_RAW_WORDS_AND_LOCAL_CLOCKS')
    for before,after in [('def audit(folder,fixture,result_sha):','def audit(folder,fixture,result_sha,fixture_sha,oracle_path):'),
        ('result[\'fixture_sha256\']==c.FIXTURE_SHA',"result['fixture_sha256']==fixture_sha and result['abi']==2"),
        ('c.load_fixture(fixture)','c.load_fixture(fixture,fixture_sha)'),
        ("for name in ('manifest.json','inputs.npz'):get(fixture/name)","for name in ('manifest.json','descriptors.npz','scalar/manifest.json','scalar/inputs.npz'):get(fixture/name)\n    c.need(result['descriptor_archive_sha256']==meta['descriptor_archive']['sha256'],'Result descriptor archive')"),
        ("get(fixture/'oracle-local-only.npz')","get(oracle_path)"),
        ("c.same(pre[n],v)","c.wire_same(n,pre[n],v)"),("c.same(end[n],v)","c.wire_same(n,end[n],v)"),
        ("a=p.parse_args();r=audit(a.capture,a.fixture,a.result_sha256);", "p.add_argument('--fixture-manifest-sha256',required=True);p.add_argument('--oracle-local-only',type=Path,required=True)\n    a=p.parse_args();r=audit(a.capture,a.fixture,a.result_sha256,a.fixture_manifest_sha256,a.oracle_local_only);")]:a=once(a,before,after)
    outputs={'driver.py':s.encode(),'contract.py':(HERE/'contract.py').read_bytes(),'scalar_contract.py':originals['contract.py'],'audit_saved.py':a.encode()}
    for name,raw in outputs.items():compile(raw,name,'exec')
    return outputs
