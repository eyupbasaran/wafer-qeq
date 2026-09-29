"""Source-reversibility and abstract-clock controls; no runtime or actual capture."""
import hashlib
import io
import json
from pathlib import Path
import re
import unittest
import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
OLD=ROOT.parent/'scalar_custom_timing_v2/device'
OLD_PINS={'pe_halo.csl':'f5d6dabdb7f5b35bf8777ce36600aea833e87e8547ca3cab1cba5fdb8f79f5c5',
          'layout_halo.csl':'90b817af3fbafe024d8abeef0159dfeb1d9aac076e7336cf0e4a9b31f379d4c6',
          'third_party/cerebras_allreduce/pe.csl':'46594ffe75f5768b4cfb262e540d0a5c169afc5c0e809fa95366992f12ce7c35',
          'third_party/cerebras_allreduce/layout.csl':'c8cfc8e1ac6dbdffd35fb59d8b615f007ba7988a8e8958bb9dbe44957a0af6d3'}


def check(ok,message):
    if not bool(ok):raise ValueError(message)


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def strip_profile(data):
    output=[];block=None;names=[]
    for line in data.splitlines(keepends=True):
        begin=re.fullmatch(rb'\s*// PROFILE_BEGIN (\w+)',line.rstrip(b'\r\n'))
        end=re.fullmatch(rb'\s*// PROFILE_END (\w+)',line.rstrip(b'\r\n'))
        if begin:
            check(block is None,'Nested profile block')
            block=begin[1];check(block not in names,'Duplicate profile block');names.append(block)
        elif end:
            check(block==end[1],'Mismatched profile block');block=None
        elif block is None:output.append(line)
    check(block is None,'Unclosed profile block')
    return b''.join(output),[n.decode() for n in names]


def encode(value):
    check(0<=value<2**48,'Timestamp range')
    return np.asarray([(value>>(16*j))&65535 for j in range(3)],dtype='u4')


def decode(words):
    check(words.shape==(3,) and words.dtype==np.dtype('u4') and np.all(words<=65535),'Timestamp ABI')
    return sum(int(x)<<(16*j) for j,x in enumerate(words))


def validate_profile(fields,time_words,mode):
    check(set(fields)=={'root_phase_time_words','arithmetic_time_words','profile_status'},'Field inventory')
    for name,n in [('root_phase_time_words',45),('arithmetic_time_words',12),('profile_status',3)]:
        check(fields[name].shape==(8,8,n) and fields[name].dtype==np.dtype('u4'),'Field ABI')
    check(time_words.shape==(8,8,6) and time_words.dtype==np.dtype('u4'),'Wrapper clock ABI')
    active=list(range(15)) if mode else [0,1,14]
    mask=sum(1<<i for i in active)
    root=fields['root_phase_time_words'];arith=fields['arithmetic_time_words'];status=fields['profile_status']
    check(not np.any(status[:,:,2]),'Profile errors')
    check(not np.any(root[:7]) and not np.any(root[7,:7]),'Nonroot root words')
    check(not np.any(status[:7,:,0]) and not np.any(status[7,:7,0]),'Nonroot root mask')
    check(int(status[7,7,0])==mask,'Root mask')
    check(np.array_equal(root[7,7,:3],time_words[7,7,:3]) and
          np.array_equal(root[7,7,42:],time_words[7,7,3:]),'Wrapper endpoint reuse')
    stamps=[decode(root[7,7,3*i:3*i+3]) for i in active]
    check(stamps[0]>0 and all(a<b for a,b in zip(stamps,stamps[1:])),'Root ordering')
    for event in set(range(15))-set(active):check(not np.any(root[7,7,3*event:3*event+3]),'Inactive root slot')
    deltas=[b-a for a,b in zip(stamps,stamps[1:])]
    check(sum(deltas)==decode(time_words[7,7,3:])-decode(time_words[7,7,:3]),'Telescoping endpoints')
    check(np.all(status[:,:,1]==(15 if mode else 0)),'Arithmetic masks')
    durations=[]
    if mode:
        for y in range(8):
            for x in range(8):
                a=[decode(arith[y,x,3*j:3*j+3]) for j in range(4)]
                check(0<a[0]<a[1]<a[2]<a[3],'Within-PE arithmetic ordering')
                durations.append((a[1]-a[0],a[3]-a[2]))
        a=[decode(arith[7,7,3*j:3*j+3]) for j in range(4)]
        check(stamps[1]<a[0]<a[1]<stamps[2] and stamps[12]<a[2]<a[3]<stamps[13],'Root arithmetic brackets')
    else:check(not np.any(arith),'No-op arithmetic residue')
    return dict(root_interval_deltas=deltas,instrumented_total=sum(deltas),arithmetic_durations=durations)


def fixture(mode,epoch=1):
    fields={name:np.zeros((8,8,n),dtype='u4') for name,n in [('root_phase_time_words',45),('arithmetic_time_words',12),('profile_status',3)]}
    active=list(range(15)) if mode else [0,1,14]
    stamps=[50000*epoch+1000*(j+1) for j in range(15)]
    for event in active:fields['root_phase_time_words'][7,7,3*event:3*event+3]=encode(stamps[event])
    fields['profile_status'][7,7,0]=sum(1<<i for i in active)
    old=np.zeros((8,8,6),dtype='u4');old[7,7,:3]=encode(stamps[0]);old[7,7,3:]=encode(stamps[-1])
    if mode:
        fields['profile_status'][:,:,1]=15
        for y in range(8):
            for x in range(8):
                # Deliberately arbitrary per-PE offsets: no root-clock alignment.
                offset=(x+8*y)*1000000 if (x,y)!=(7,7) else 0
                times=[stamps[1]+100+offset,stamps[1]+300+offset,stamps[12]+100+offset,stamps[12]+400+offset]
                fields['arithmetic_time_words'][y,x]=np.concatenate([encode(t) for t in times])
    return fields,old


class Tests(unittest.TestCase):
    def test_exact_original_bytes_recovered_after_strip(self):
        ledger={}
        for name,pin in OLD_PINS.items():
            self.assertEqual(sha(OLD/name),pin)
            new=(ROOT/'device'/name).read_bytes();stripped,blocks=strip_profile(new)
            self.assertEqual(stripped,(OLD/name).read_bytes(),name)
            ledger[name]=dict(sha256=hashlib.sha256(new).hexdigest(),recovered_sha256=hashlib.sha256(stripped).hexdigest(),blocks=blocks)
        self.__class__.source_ledger=ledger

    def test_source_hooks_resources_masks_and_memory(self):
        pe=(ROOT/'device/pe_halo.csl').read_text()
        self.assertEqual(pe.count('timestamp.enable_tsc()'),1)
        self.assertEqual(pe.count('timestamp.get_timestamp('),5)
        self.assertNotIn('reset_tsc_counter',pe)
        root_helper=pe.split('fn capture_wrapper_profile_endpoints() void {',1)[1].split('// PROFILE_END helpers',1)[0]
        self.assertNotIn('timestamp.get_timestamp',root_helper)
        self.assertEqual(pe.count('begin_arithmetic_profile();'),2)
        self.assertEqual(pe.count('end_arithmetic_profile(0);'),1)
        self.assertEqual(pe.count('end_arithmetic_profile(6);'),1)
        self.assertIn('if (wrapper_phase == INIT) { capture_root_phase(1); }',pe)
        self.assertIn('capture_root_phase(2 + source_phase)',pe)
        done=pe.split('if (wrapper_phase == DONE) {',2)[-1]
        self.assertLess(done.index('time_words[j] ='),done.index('capture_wrapper_profile_endpoints();'))
        self.assertLess(done.index('capture_wrapper_profile_endpoints();'),done.index('sys_mod.unblock_cmd_stream();'))
        start=pe.split('fn start() void {',1)[1]
        self.assertLess(start.index('profile_status[j] = 0'),start.index('timestamp.enable_tsc()'))
        helper=pe.split('// PROFILE_BEGIN helpers',1)[1].split('// PROFILE_END helpers',1)[0]
        for bad in ('record_error(', 'reduce_mod.', '@activate', '@get_dsd','@load_to_dsr'):
            self.assertNotIn(bad,helper)
        self.assertIsNone(re.search(r'\bmp\.',helper))
        new_arrays=re.findall(r'var (\w+) = @zeros\(\[(\d+)\](u32|u16)\);',pe.split('// PROFILE_BEGIN fields',1)[1].split('// PROFILE_END fields',1)[0])
        self.assertEqual({n:(int(k),t) for n,k,t in new_arrays},{
            'root_phase_time_words':(45,'u32'),'arithmetic_time_words':(12,'u32'),'profile_status':(3,'u32'),
            'phase_profile_scratch':(3,'u16'),'arithmetic_profile_start':(3,'u16'),'arithmetic_profile_end':(3,'u16')})
        self.assertEqual(sum(int(k)*(4 if t=='u32' else 2) for _,k,t in new_arrays),258)

    def test_valid_six_calls_and_unchanged_coordinate_independence(self):
        for epoch,mode in enumerate((0,1,1,1,1,0),1):
            f,t=fixture(mode,epoch);result=validate_profile(f,t,mode)
            self.assertEqual(result['instrumented_total'],14000)
            if mode:self.assertEqual(result['arithmetic_durations'],[(200,300)]*64)

    def test_missing_duplicate_masks_and_error_counter(self):
        for field,index,value in [('profile_status',(7,7,0),0x7ffe),('profile_status',(7,7,2),1),('profile_status',(0,0,1),3)]:
            f,t=fixture(1);f[field][index]=value
            with self.assertRaises(ValueError):validate_profile(f,t,1)

    def test_invalid_timestamp_words_order_and_root_locations(self):
        for field,index,value in [('root_phase_time_words',(7,7,3),65536),('root_phase_time_words',(0,0,0),1),
                                  ('root_phase_time_words',(7,7,6),1),('arithmetic_time_words',(0,0,3),0)]:
            f,t=fixture(1);f[field][index]=value
            with self.assertRaises(ValueError):validate_profile(f,t,1)

    def test_inactive_noop_and_stale_full_call_rejected(self):
        f,t=fixture(0);f['root_phase_time_words'][7,7,6]=1
        with self.assertRaises(ValueError):validate_profile(f,t,0)
        f,t=fixture(1)
        with self.assertRaises(ValueError):validate_profile(f,t,0)
        f,t=fixture(0);f['arithmetic_time_words'][0,0,0]=1
        with self.assertRaises(ValueError):validate_profile(f,t,0)

    def test_abi_missing_field_and_signed_type(self):
        f,t=fixture(1);del f['profile_status']
        with self.assertRaises(ValueError):validate_profile(f,t,1)
        f,t=fixture(1);f['profile_status']=f['profile_status'].astype('i4')
        with self.assertRaises(ValueError):validate_profile(f,t,1)

    def test_wrapper_endpoint_reuse_and_root_local_brackets(self):
        f,t=fixture(1);t[7,7,0]+=1
        with self.assertRaises(ValueError):validate_profile(f,t,1)
        f,t=fixture(1);f['arithmetic_time_words'][7,7,:3]=encode(50001)
        with self.assertRaisesRegex(ValueError,'brackets'):validate_profile(f,t,1)

    def test_record_indices_and_duplicate_saturation_model(self):
        root=np.zeros(45,dtype='u4');mask=0;errors=0
        for event in [1]+list(range(2,14)):
            bit=1<<event;self.assertEqual(mask&bit,0);root[3*event:3*event+3]=encode(1000+event);mask|=bit
        before=root.copy()
        for event in [1]*70000:
            if mask&(1<<event):errors=min(65535,errors+1)
        self.assertEqual(errors,65535);np.testing.assert_array_equal(root,before)
        self.assertEqual(mask|0x4001,0x7fff)
        self.assertEqual((1<<1)|0x4001,0x4003)


def main():
    out=HERE/'tests-v2';out.mkdir(exist_ok=False)
    log=io.StringIO();result=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests))
    record=dict(status='PASS_LOCAL_PROFILE_SOURCE_AND_ABSTRACT_CLOCK_TESTS' if result.wasSuccessful() else 'FAIL_LOCAL_PROFILE_SOURCE_AND_ABSTRACT_CLOCK_TESTS',
                tests=result.testsRun,failures=len(result.failures),errors=len(result.errors),source_ledger=getattr(Tests,'source_ledger',{}),
                source_array_bytes_added=258,source_array_total_bytes=3154,test_sha256=sha(Path(__file__)),
                scope='Local source-strip and synthetic timestamp tests only; no compiler/runtime or timing evidence.')
    with (out/'tests.txt').open('x') as f:f.write(log.getvalue())
    with (out/'result.json').open('x') as f:json.dump(record,f,indent=2)
    print(log.getvalue());print(json.dumps(record,indent=2))
    return 0 if result.wasSuccessful() else 2


if __name__=='__main__':raise SystemExit(main())
