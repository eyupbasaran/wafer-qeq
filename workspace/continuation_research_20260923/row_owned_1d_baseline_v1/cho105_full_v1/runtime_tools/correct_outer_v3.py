"""Additive field-qualified CHO geometry adaptation; Unix UID stays1000."""
import difflib,hashlib,json
from pathlib import Path
HERE=Path(__file__).resolve().parent
PINS={5:{'prepare_outer_v2.py':'4f3a0ddf2f1c2c9eaa6a5aa048f5e419a04609c7761772b31fdc408cf87a5238','finalize_outer_v2.py':'841a9022abeeb98345a4d7438e93b471adb09c474e683e19711ca83dbe3bb39c'},6:{'prepare_outer_v2.py':'93e7a1ec299fe19ca8c7c37befc4eecf90a0d5a7405308569f23112109aeef47','finalize_outer_v2.py':'b07d2444f2f50f0c2504bc3b24898d0e15ebff13f3e04f365b35649a7ac5b725'}}
def need(ok,text):
    if not ok:raise ValueError(text)
def identity(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def once(s,a,b):need(s.count(a)==1,'Exact field/source anchor '+a[:100]);return s.replace(a,b,1)
def outputs(abi):
    original={}
    for name,pin in PINS[abi].items():
        raw=(HERE/f'abi{abi}'/name).read_bytes();need(identity(raw)['sha256']==pin,'Preserved v2 '+name);original[name]=raw.decode()
    s=original['prepare_outer_v2.py']
    for a,b in [(f"'runtime_control_abi{abi}_v2'",f"'runtime_control_abi{abi}_v3'"),(f"'qeq-cho105-abi{abi}-full-runtime-v2-20260923'",f"'qeq-cho105-abi{abi}-full-runtime-v3-20260923'"),(f"'/home/ubuntu/qeq-cho105-abi{abi}-full-20260923-runtime-v2'",f"'/home/ubuntu/qeq-cho105-abi{abi}-full-20260923-runtime-v3'"),(f"SCHEMA='cho105-abi{abi}-full-runtime-v2'",f"SCHEMA='cho105-abi{abi}-full-runtime-v3'"),(f"b'cho105-abi{abi}-full-runtime-v2'",f"b'cho105-abi{abi}-full-runtime-v3'")]:s=once(s,a,b)
    # Each numeric transformation is tied to a named scientific record field.
    s=once(s,"('>= 1000','>= 35'),('== 1000','== 35'),",'''("len(actual) >= 1000","len(actual) >= 35"),
        ("operation['stored_compute_images'] == 1000","operation['stored_compute_images'] == 35"),
        ("memory['stored_compute_images'] == 1000","memory['stored_compute_images'] == 35"),
        ("initialized['compute_images'] == 1000","initialized['compute_images'] == 35"),''')
    s=once(s,"('==1004','==39'),('== 2624000','== 13860'),('== 7876000','== 41720'),",'''("len(candidate['sources'])==1004","len(candidate['sources'])==39"),
        ("initialized['logical_elements_checked'] == 2624000","initialized['logical_elements_checked'] == 13860"),
        ("initialized['matrix_bytes_checked'] == 7876000","initialized['matrix_bytes_checked'] == 41720"),''')
    s=once(s,"[('==1000','==35'),('stored_compute_images=1000','stored_compute_images=35'),\n        ('==1009','==39'),('==3108000','==13860'),('==8976000','==41720'),",'''[("operation['stored_compute_images']==1000","operation['stored_compute_images']==35"),
        ("memory['stored_compute_images']==1000","memory['stored_compute_images']==35"),
        ("initialized['compute_images']==1000","initialized['compute_images']==35"),
        ('stored_compute_images=1000','stored_compute_images=35'),
        ("len(candidate['sources'])==1009","len(candidate['sources'])==39"),
        ("initialized['logical_elements_checked']==3108000","initialized['logical_elements_checked']==13860"),
        ("initialized['matrix_bytes_checked']==8976000","initialized['matrix_bytes_checked']==41720"),''')
    s=once(s,"        need(old in text,'Exact CHO admission anchor '+old);text=text.replace(old,new)","        need(text.count(old)==1,'Exact CHO admission field '+old);text=text.replace(old,new,1)")
    s=once(s,"    out['remote_once.py']=s\n    s=out['launch_once.py'].replace", "    need(s.count('os.getuid() == 1000')==1 and 'os.getuid() == 35' not in s,'Unix UID1000 remains separate from35 compute PEs')\n    out['remote_once.py']=s\n    s=out['launch_once.py'].replace")
    s=once(s,"names=('prepare_outer_v2.py','finalize_outer_v2.py',","names=('prepare_outer_v3.py','finalize_outer_v3.py',")
    s=once(s,"    for n in TEMPLATE_PINS:qp", "    qp.update({'cho-v3-field-correction':HERE.parent/'correct_outer_v3.py',\n        'cho-v3-preflight-test-source':HERE.parent/'test_outer_v3.py',\n        'cho-v3-preflight-model':HERE.parent/'mock_remote_preflight.py',\n        'cho-v3-preflight-tests':HERE.parent/'outer-v3-tests-v1/result.json'})\n    for n in TEMPLATE_PINS:qp")
    f=once(original['finalize_outer_v2.py'],'import prepare_outer_v2 as p','import prepare_outer_v3 as p')
    f=once(f,f"'abi{abi}-native-final-audit-v2'",f"'abi{abi}-native-final-audit-v3'")
    out={'prepare_outer_v3.py':s.encode(),'finalize_outer_v3.py':f.encode()}
    for name,raw in out.items():compile(raw,name,'exec')
    return out
def generate():
    made={abi:outputs(abi) for abi in (5,6)};diff=[]
    for abi,files in made.items():
        for name in files:need(not(HERE/f'abi{abi}'/name).exists(),'Exclusive v3 source')
    for abi,files in made.items():
        for name,raw in files.items():
            with(HERE/f'abi{abi}'/name).open('xb') as f:f.write(raw)
            parent=name.replace('_v3.py','_v2.py')
            diff.extend(difflib.unified_diff((HERE/f'abi{abi}'/parent).read_text().splitlines(True),raw.decode().splitlines(True),fromfile=f'abi{abi}/{parent}',tofile=f'abi{abi}/{name}'))
    with(HERE/'outer-v3-changes.diff').open('x') as f:f.write(''.join(diff))
    report=dict(status='PASS_SOURCE_ONLY_FIELD_QUALIFIED_GEOMETRY',files={f'abi{abi}/{n}':identity(v) for abi,x in made.items() for n,v in x.items()},network_connections=0,runtime_sessions=0)
    with(HERE/'outer-v3-source.json').open('x') as f:json.dump(report,f,indent=2)
    print(json.dumps(report,indent=2))
if __name__=='__main__':generate()
