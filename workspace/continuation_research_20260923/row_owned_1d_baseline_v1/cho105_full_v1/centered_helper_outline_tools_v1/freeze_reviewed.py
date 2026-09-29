"""Additive freezer admission after the preserved Windows test-fixture failure.

No source transform changes. The reviewed previews and original qualification
remain immutable; only successful corrected freezer tests admit a candidate.
"""
import argparse,json
from pathlib import Path
import derive as d

HERE=Path(__file__).resolve().parent
CORRECTED_TEST='freezer-tests-v2/result.json'

def read(path):return d.read(path)

def contents(variant,preview_sha):
    result,files,carried=d.candidate_contents(variant,preview_sha)
    old_key='../'+HERE.name+'/freezer-tests-v1/result.json'
    old_pin=result['local_qualification_files'].pop(old_key)
    old=json.loads(read(HERE/'freezer-tests-v1/result.json'))
    d.need(old['passed'] is False and old['known_terminated'] is True and old['returncode']==1,
           'Preserved failed freezer-test capture is not a successful admission')
    result['preserved_failed_freezer_test']={
        'path':old_key,**old_pin,'reason':'Windows-only mock path separator mismatch; no candidate was written',
        'admission_evidence':False}
    for name in ('freeze_reviewed.py','test_freezer_v2.py',CORRECTED_TEST):
        result['local_qualification_files']['../'+HERE.name+'/'+name]=d.identity(read(HERE/name))
    result['freezer_admission_test']=CORRECTED_TEST
    return result,files,carried

def freeze(variant,preview_sha):
    d.passed(HERE/'tests-v1/result.json')
    d.passed(HERE/CORRECTED_TEST)
    result,files,carried=contents(variant,preview_sha)
    out=d.CHO/d.VARIANTS[variant]['directory']/'candidate-v1'
    d.need(not out.exists(),'Exclusive candidate; root-reviewed preview required')
    out.mkdir();(out/'source').mkdir()
    for name,raw in files.items():
        path=out/'source'/name;path.parent.mkdir(parents=True,exist_ok=True)
        with path.open('xb') as stream:stream.write(raw)
    for name,raw in carried.items():
        with (out/name).open('xb') as stream:stream.write(raw)
    with (out/'manifest.json').open('x') as stream:json.dump(result,stream,indent=2,sort_keys=True)
    d.source()
    d.need({name:d.identity(read(out/'source'/name)) for name in files}==result['sources'],'Written complete source inventory')
    d.need({name:d.identity(read(out/name)) for name in carried}==result['carried_parent_files'],'Written matrix inventory')
    print(json.dumps(dict(status=result['status'],variant=variant,manifest=d.identity(read(out/'manifest.json'))),indent=2))

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--variant',choices=d.VARIANTS,required=True)
    parser.add_argument('--reviewed-preview-sha256',required=True)
    args=parser.parse_args();freeze(args.variant,args.reviewed_preview_sha256)
