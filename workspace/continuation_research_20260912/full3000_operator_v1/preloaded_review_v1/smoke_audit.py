"""Independent local raw replay of the already captured two-PE static smoke."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import numpy as np

HERE=Path(__file__).resolve().parent
BASE=HERE.parent
sys.path.insert(0,str(BASE))
from audit_runtime import authenticate,read,sha,need
RECEIPT='d765aa1c066efbd2b5fa6d79ff9e3a74130187e63a06e9eb6bd2cd3f410b5ecd'


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    need(a.output.resolve().parent==HERE,'Exclusive output under review directory');a.output.mkdir(exist_ok=False)
    result=dict(status='FAIL_INDEPENDENT_STATIC_SMOKE_REVIEW')
    try:
        root,transport,package=authenticate(BASE/'static-init-smoke-v1')
        need(transport['receipt_sha256']==RECEIPT,'Exact static smoke receipt')
        fixture=read(root/'fixture.json');cap=read(root/'output/capture.json');driver=read(root/'output/result.json')
        need(driver['status']=='PASS_PUBLIC_CSL_STATIC_INITIALIZATION_AND_MUTABILITY','Smoke driver pass')
        need(cap['primary_error'] is None and cap['stop_error'] is None and cap['entrypoint_calls']==0,'Clean no-entrypoint session')
        expected_ops=[dict(operation=op,stage=stage,symbol=name,complete=True)
                      for op,stage in [('d2h','initial'),('h2d','mutate'),('d2h','rewritten')]
                      for name in ('initialized_f32','initialized_u16')]
        need(cap['operations']==expected_ops,'Read initial bytes before first host write')
        paths=['raw/'+stage+'-'+name+'.npz' for stage in ('initial','rewritten')
               for name in ('initialized_f32','initialized_u16')]
        need([r['path'] for r in cap['records']]==paths,'Four fixed raw records')
        checked=0
        for item in cap['records']:
            rawpath=root/'output'/item['path'];need(sha(rawpath)==item['sha256'] and item['complete'],'Complete authenticated raw array')
            key=('written_' if 'rewritten-' in item['path'] else '')+('f32_bits' if 'f32' in item['path'] else 'u16')
            kind='u4' if 'f32' in item['path'] else 'u2';extent=4 if kind=='u4' else 6
            expected=np.zeros((1,2,extent),dtype=kind)
            for tile in fixture['tiles']:expected[tile['y'],tile['x']]=tile[key]
            with np.load(rawpath,allow_pickle=False) as z:
                need(set(z.files)=={'actual','expected'},'Closed raw inventory')
                actual=z['actual'].copy()
            need(actual.shape==expected.shape,'Exact raw geometry')
            if kind=='u4':need(actual.dtype==np.dtype('f4') and actual.view('u4').tobytes()==expected.tobytes(),'Independent FP32 bit equality')
            else:need(actual.dtype==np.dtype('u4') and np.array_equal(actual&65535,expected.astype('u4')),'Independent low16 equality')
            checked+=expected.size
        for stage in ('compile','runtime'):
            custody=read(root/f'logs/{stage}.status.json')
            need(custody['known_terminated'] is True and custody['returncode']==0,'Successful terminated '+stage)
        result.update(status='PASS_INDEPENDENT_STATIC_SMOKE_REVIEW',receipt_sha256=RECEIPT,
                      actual_words_checked=checked,initial_words=20,rewritten_words=20,
                      entrypoints=0,scientific_operator_qualified=False,
                      conclusion='Two-PE initial per-tile bits and subsequent mutability verified; full matrix/operator remain separate.')
    except Exception as exc:result['error']=repr(exc)
    with (a.output/'result.json').open('x') as f:json.dump(result,f,indent=2)
    print(json.dumps(result,indent=2));return 0 if result['status'].startswith('PASS_') else 2


if __name__=='__main__':raise SystemExit(main())
