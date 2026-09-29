"""Real derived host boundary, fourteen TOY cases; no production descriptors."""
import contextlib,copy,hashlib,importlib.util,io,json,sys,tempfile,types,unittest
from pathlib import Path
from unittest import mock
import numpy as np
import contract as c
import derive as d
import prepare_inputs as prep
PACK=d.PACK

def load(path,name):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m);return m
def module(raw,name):
    m=types.ModuleType(name);m.__file__=str(d.HERE/(name+'.py'));exec(compile(raw,m.__file__,'exec'),m.__dict__);return m
assert c.ident((PACK/'traces.py').read_bytes())['sha256']=='47904c5e61a82a20e0bc1c434861eec30ba45fc3ebeab87390a05fd6d13603a9'
T=load(PACK/'traces.py','descriptor_toy_traces')
def toy_items():
    cases=json.loads((PACK/'fixture-v1/manifest.json').read_bytes())['cases'];items=[];oracle={}
    for case in cases:
        local=np.zeros((25,4),dtype='<u4');far=np.zeros((26,4),dtype='<u4');y,x=divmod(case['owner'],40)
        def put(a,sy,j):a[sy,j//32]|=np.uint32(1<<(j%32))
        for j in sorted(set((0,1,2,31,32,63,64,95,96,119,3*x,3*x+1,3*x+2))):put(local,y,j)
        for sy in (0,3,24):
            if sy==y:continue
            for j in (0,1,32,64,96,119):put(local,sy,j)
            for j in (1,2,32,63,95,119):put(far,sy,j)
        if y<24:
            for j in (0,1,31,64,119):put(far,y,j)
        if y>0:
            for j in (1,32,96):put(far,25,j)
        prefix=np.r_[0,np.cumsum(T.bits(local).sum(axis=1))].astype('<u2')
        inp,expected=T.construct(local,far,prefix,case['owner'],case['rhs'],case['epoch']);oracle[case['case_id']]=expected
        incoming=(T.bits(local)|T.bits(far[:25])).sum(axis=1).astype('<u4');incoming[y]=0
        u=dict(local_masks=local.reshape(-1),farther_masks=far.reshape(-1),rank_prefix=prefix.astype('<u4'),
            incoming_counts=incoming,outgoing_counts=T.bits(far).sum(axis=1).astype('<u4'),row_bits=inp['own_row_bits'].reshape(-1))
        items.append(dict(case=case,inputs=inp,upload=u))
    return cases,items,oracle
def synthetic_fixture(root):
    cases,items,oracle=toy_items();cap,arrays=prep.encode_items(items);root.mkdir();(root/'scalar').mkdir()
    for name in ('manifest.json','inputs.npz'):(root/'scalar'/name).write_bytes(b'SYNTHETIC_BASE_LOADER_STANDIN_ONLY')
    with (root/'descriptors.npz').open('xb') as f:np.savez_compressed(f,**arrays)
    oracle_path=root.parent/'toy-oracle-local-only.npz'
    with oracle_path.open('xb') as f:np.savez_compressed(f,**{key+'__'+n:a for key,v in oracle.items() for n,a in v.items()})
    oid=c.ident(oracle_path.read_bytes());meta=dict(schema='descriptor-packing-input-v1',status='PASS_FROZEN_INPUT_ONLY_DESCRIPTORS',abi=2,
        cases=cases,descriptor_capacity=cap,descriptor_archive=c.ident((root/'descriptors.npz').read_bytes()),
        scalar_fixture_sha256=c.SCALAR_FIXTURE_SHA,scalar_input_sha256=c.INPUT_SHA,host_only_oracle=oid)
    c.save(root/'manifest.json',meta);scalar_meta=dict(cases=cases,host_only_oracle=oid)
    return meta,items,oracle,oracle_path,lambda folder:(scalar_meta,copy.deepcopy(items))
class Enum:
    MEMCPY_16BIT=16;MEMCPY_32BIT=32;COL_MAJOR='COL_MAJOR'
class SDK:
    instances=[];items=[];oracle={};corrupt_descriptor_echo=False
    def __init__(self,*a,**k):self.memory={n:np.zeros(shape,dtype='<u4') for n,shape in c.SHAPES.items()};self.events=[];self.stopped=0;SDK.instances.append(self)
    def load(self):self.events.append(('load',))
    def run(self):self.events.append(('run',))
    def stop(self):self.stopped+=1
    def get_id(self,name):return name
    def memcpy_h2d(self,name,value,*args,**kw):
        assert kw['data_type']==(16 if name in c.DESCRIPTORS else 32)
        self.events.append(('h2d',name,kw['data_type']));self.memory[name]=value.copy()
    def memcpy_d2h(self,value,name,*args,**kw):
        assert kw['data_type']==(16 if name in c.DESCRIPTORS or name=='time_words' else 32)
        self.events.append(('d2h',name,kw['data_type']));value[:]=self.memory[name]
        if kw['data_type']==16:value|=np.uint32(0xbeef0000)
        if SDK.corrupt_descriptor_echo and name=='descriptor_words':value[0]^=np.uint32(1)
    def launch(self,entry,nonblock=False):
        self.events.append(('launch',entry));cfg=self.memory['run_config'];item=SDK.items[int(cfg[0])-1];case=item['case'];step=int(cfg[4]);y=case['owner']//40
        expected=SDK.oracle[case['case_id']];self.memory['status']=c.expected_status(item,step)
        self.memory['tx0']=np.full(241,c.POISON,dtype='<u4');self.memory['tx1']=np.full(241,c.POISON,dtype='<u4')
        if step==0:self.memory['tx0']=expected['forward_bits'][y].copy();self.memory['tx1']=expected['forward_bits'][25].copy()
        else:self.memory['tx0']=expected['forward_bits'][int(cfg[5])].copy()
        clocks=np.zeros(30,dtype='<u4')
        for j in range(5 if step==0 else 3):clocks[6*j]=100*j;clocks[6*j+3]=100*j+10
        self.memory['time_words']=clocks
        compact=np.full((1276,2),c.POISON,dtype='<u4');compact[:len(expected['compact_bits'])]=expected['compact_bits'];self.memory['compact_bits']=compact.reshape(-1)
        valid=np.zeros(40,dtype='<u4');valid[:len(expected['valid_bits'])]=expected['valid_bits'];self.memory['valid_bits']=valid

class Tests(unittest.TestCase):
    def setUp(self):SDK.instances=[];SDK.corrupt_descriptor_echo=False
    def test_encoder_and_independent_decoder_all53roles(self):
        _,items,_=toy_items();cap,arrays=prep.encode_items(items)
        for item in items:
            key=item['case']['case_id'];words=arrays[key+'__descriptor_words'];offsets=arrays[key+'__descriptor_offsets']
            self.assertTrue(c.validate_descriptors(item,words,offsets,cap))
            bad=words.copy();bad[0,0]+=1
            with self.assertRaisesRegex(ValueError,'pair map'):c.validate_descriptors(item,bad,offsets,cap)
        self.assertLess(cap,6120)
    def test_padding_offsets_dtype_and_capacity_rejected(self):
        _,items,_=toy_items();cap,a=prep.encode_items(items);item=items[0];key=item['case']['case_id'];w=a[key+'__descriptor_words'];o=a[key+'__descriptor_offsets']
        padded=np.vstack((w,np.zeros((1,3),dtype='<u2')));self.assertTrue(c.validate_descriptors(item,padded,o,cap+1));padded[-1,0]=1
        with self.assertRaisesRegex(ValueError,'unused'):c.validate_descriptors(item,padded,o,cap+1)
        bad=o.copy();bad[1]=65535
        with self.assertRaises(ValueError):c.validate_descriptors(item,w,bad,cap)
        with self.assertRaises(ValueError):c.validate_descriptors(item,w.astype('u4'),o,cap)
    def test_wire16_high_bits_ignored_only_for_descriptors(self):
        value=np.array([1,65535,0],dtype='<u2');raw=value.astype('<u4')|np.uint32(0xbeef0000)
        self.assertTrue(c.wire_same('descriptor_words',raw,value));raw[0]^=1;self.assertFalse(c.wire_same('descriptor_words',raw,value))
        self.assertFalse(c.wire_same('local_masks',raw,value.astype('<u4')))
    def test_real_derived_driver_and_raw_audit_all350toy_entries(self):
        sources=d.sources();driver=module(sources['driver.py'],'ABI2_test_driver');audit=module(sources['audit_saved.py'],'ABI2_test_auditor')
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);meta,items,oracle,oracle_path,base_loader=synthetic_fixture(root/'fixture')
            fixture_sha=c.ident((root/'fixture/manifest.json').read_bytes())['sha256'];SDK.items=items;SDK.oracle=oracle
            build=root/'build';build.mkdir();c.save(build/'out.json',dict(params=dict(cases=14,capacity=1276,descriptor_capacity=meta['descriptor_capacity'])))
            with mock.patch.object(c.base,'load_fixture',base_loader),contextlib.redirect_stderr(io.StringIO()):
                result=driver.run(build,root/'fixture',root/'capture',fixture_sha,lambda:(SDK,Enum,Enum))
                self.assertEqual(result['status'],c.STATUS);self.assertEqual((result['completed_cases'],result['completed_calls'],result['abi']),(14,350,2))
                sdk=SDK.instances[0];self.assertEqual(len(SDK.instances),1);self.assertEqual(sdk.stopped,1)
                self.assertEqual(sum(e[0]=='h2d' for e in sdk.events),798);self.assertEqual(sum(e[0]=='d2h' for e in sdk.events),2352)
                audit.ORACLE_SHA=c.ident(oracle_path.read_bytes())['sha256'] # Synthetic-only oracle, never production substitution.
                got=audit.audit(root/'capture',root/'fixture',c.ident((root/'capture/result.json').read_bytes())['sha256'],fixture_sha,oracle_path)
                self.assertEqual(got['status'],'PASS_ALL_ABI2_DESCRIPTOR_PACKING_RAW_WORDS_AND_LOCAL_CLOCKS')
                self.assertEqual(got['entries_audited'],350);self.assertEqual(len(got['cases']),14)
                self.assertTrue(all(r['local_processing_cycles']==270 for r in got['cases']))
    def test_echo_or_compiled_capacity_fault_blocks_launch(self):
        driver=module(d.sources()['driver.py'],'ABI2_negative_driver')
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);meta,items,oracle,_,loader=synthetic_fixture(root/'fixture');sha=c.ident((root/'fixture/manifest.json').read_bytes())['sha256'];SDK.items=items;SDK.oracle=oracle
            build=root/'build';build.mkdir();c.save(build/'out.json',dict(params=dict(cases=14,capacity=1276,descriptor_capacity=meta['descriptor_capacity'])))
            SDK.corrupt_descriptor_echo=True
            with mock.patch.object(c.base,'load_fixture',loader),contextlib.redirect_stderr(io.StringIO()):r=driver.run(build,root/'fixture',root/'bad-echo',sha,lambda:(SDK,Enum,Enum))
            self.assertEqual(r['completed_calls'],0);self.assertEqual(SDK.instances[0].stopped,1)
            SDK.instances=[];SDK.corrupt_descriptor_echo=False
            (build/'out.json').write_text(json.dumps(dict(params=dict(cases=14,capacity=1276,descriptor_capacity=meta['descriptor_capacity']+1))))
            with mock.patch.object(c.base,'load_fixture',loader),contextlib.redirect_stderr(io.StringIO()):r=driver.run(build,root/'fixture',root/'bad-params',sha,lambda:(SDK,Enum,Enum))
            self.assertEqual(r['completed_calls'],0);self.assertEqual(SDK.instances,[])
    def test_manifest_and_descriptor_archive_tampering(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);meta,_,_,_,loader=synthetic_fixture(root/'fixture');sha=c.ident((root/'fixture/manifest.json').read_bytes())['sha256']
            with mock.patch.object(c.base,'load_fixture',loader):
                self.assertEqual(len(c.load_fixture(root/'fixture',sha)[1]),14)
                with self.assertRaisesRegex(ValueError,'fixture SHA'):c.load_fixture(root/'fixture','0'*64)
                (root/'fixture/descriptors.npz').write_bytes(b'bad')
                with self.assertRaisesRegex(ValueError,'archive'):c.load_fixture(root/'fixture',sha)
    def test_portable_sources_and_old_clock_tasks_untouched(self):
        got=d.sources();self.assertEqual(got['scalar_contract.py'],(PACK/'candidate-v1/contract.py').read_bytes())
        self.assertNotIn('oracle-local-only',got['driver.py'].decode());self.assertNotIn('oracle-local-only',got['contract.py'].decode())
        self.assertIn('MEMCPY_16BIT if name in c.DESCRIPTORS',got['driver.py'].decode())
        for name,sha in prep.SOURCE_PINS.items():self.assertEqual(c.ident((d.HERE.parent/name).read_bytes())['sha256'],sha)

if __name__=='__main__':unittest.main()
