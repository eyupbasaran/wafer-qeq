"""Synthetic ELF/parser and source-binding tests; no all-build audit/runtime."""
import hashlib
import importlib.util
import json
from pathlib import Path
import struct
from unittest import mock

HERE=Path(__file__).resolve().parent


def need(ok,message):
    if not ok:raise AssertionError(message)


def reject(fn):
    try:fn()
    except (ValueError,KeyError,TypeError):return
    raise AssertionError('Expected closed failure')


def synthetic(nobits=False):
    b=bytearray(1024)
    b[:16]=b'\x7fELF\x02\x01\x01'+bytes(9)
    struct.pack_into('<HHIQQQIHHHHHH',b,16,2,0,1,0,64,512,0,64,56,1,64,5,4)
    struct.pack_into('<IIQQQQQQ',b,64,1,6,256,4096,4096,0 if nobits else 32,32,4)
    names=b'\0.data\0.symtab\0.strtab\0.shstrtab\0'
    b[432:432+len(names)]=names
    strings=b'\0arith_status\0';b[400:400+len(strings)]=strings
    rows=[(0,0,0,0,0,0,0,0,0,0),
          (1,8 if nobits else 1,3,4096,256,32,0,0,4,0),
          (7,2,0,0,320,48,3,0,8,24),
          (15,3,0,0,400,len(strings),0,0,1,0),
          (23,3,0,0,432,len(names),0,0,1,0)]
    for i,row in enumerate(rows):struct.pack_into('<IIQQQQIIQQ',b,512+64*i,*row)
    struct.pack_into('<IBBHQQ',b,344,1,1,0,1,4096,32)
    return b


def main():
    spec=importlib.util.spec_from_file_location('selective_static_under_test',HERE/'audit_elf.py')
    a=importlib.util.module_from_spec(spec);spec.loader.exec_module(a)
    checks=[]
    for bad in (True,False,'0',0.0,-1,2,None):reject(lambda bad=bad:a.configure(bad))
    for policy in (0,1):
        a.configure(policy)
        manifest=json.loads(a.raw(a.CANDIDATE/'manifest.json'))
        need(a.ident(a.raw(a.CANDIDATE/'manifest.json'))['sha256']==a.MANIFEST_SHA,'Pinned policy candidate')
        need(manifest['compiler_params']==a.PARAMS,'Policy compiler geometry')
        inv=a.inventory(a.CANDIDATE/'source')
        a.verify_review(inv)
        bad=dict(inv);bad['kernel.csl']=dict(bytes=1,sha256='0'*64)
        reject(lambda:a.verify_review(bad))
    checks.append('both exact frozen source-review joins; typed policy and source mutation rejected')
    for nobits in (False,True):
        d=synthetic(nobits);obj=a.zero_object(bytes(d))
        need(obj['bytes']==32 and obj['address']==4096 and obj['all_zero'] is True,'Exact zero object')
        need(obj['initialization']==('PT_LOAD_zero_fill' if nobits else 'file_backed_zero_bytes'),'Initialization provenance')
        reject(lambda:a.zero_object(bytes(d),expected_bytes=36))
        changed=bytearray(d);struct.pack_into('<Q',changed,344+16,28)
        reject(lambda:a.zero_object(bytes(changed)))
        changed=bytearray(d);struct.pack_into('<Q',changed,64+40,31)
        reject(lambda:a.zero_object(bytes(changed)))
        changed=bytearray(d);struct.pack_into('<H',changed,344+6,0)
        reject(lambda:a.zero_object(bytes(changed)))
        changed=bytearray(d);changed[320+48:320+72]=changed[344:368];struct.pack_into('<Q',changed,512+64*2+32,72)
        reject(lambda:a.zero_object(bytes(changed)))
        changed=bytearray(d);struct.pack_into('<Q',changed,512+64+16,4)
        reject(lambda:a.zero_object(bytes(changed)))
        checks.append(('NOBITS' if nobits else 'PROGBITS')+'32-byte zero positive; wrong extent/load/undefined/duplicate/flags rejected')
    changed=synthetic();changed[256]=1;reject(lambda:a.zero_object(bytes(changed)))
    changed=synthetic(True);struct.pack_into('<Q',changed,64+32,32)
    reject(lambda:a.zero_object(bytes(changed)))
    for length in (0,6,63,100,800):reject(lambda length=length:a.zero_object(bytes(synthetic()[:length])))
    checks.append('nonzero data, file-backed NOBITS ambiguity and truncated tables rejected')

    # Same parser against one authenticated prior real ELF object, without any
    # new actual-build acceptance. ABI29 has pilot_status[24] in zero-filled BSS.
    old=a.ROOT/'continuation_research_20260928/cho105_review_v1/elf-audit-v2/result.json'
    need(a.ident(a.raw(old))['sha256']=='d7f78f96fa876fbe8efadd9791a45e56570170a8ca2a6652035409d8c3029fad','Prior audit pin')
    image=json.loads(a.raw(old))['images'][0]
    path=a.ROOT/'continuation_research_20260928/cho105_compile_v1/retrieval-v1/retrieved/build'/image['file']
    data=a.raw(path);need(a.ident(data)=={k:image[k] for k in ('bytes','sha256')},'Actual prior ELF identity')
    obj=a.zero_object(data,'pilot_status',96)
    need(obj['all_zero'] is True,'Actual ELF zero-fill representation')
    reject(lambda:a.zero_object(data))
    checks.append('same parser recognizes actual prior96-byte status; old ELF lacks new arith_status and is rejected')

    rpc=[dict(id=i+1,name='dummy%d'%i,kind='Var',immutable=0,sym_name='x',type='[*]u32') for i in range(43)]
    rpc[0]=dict(id=1,name='arith_status',kind='Var',immutable=0,sym_name='arith_status_ptr',type='[*]u32')
    with mock.patch.object(a,'raw',lambda _:json.dumps({'rpc_symbols':rpc}).encode()):a.verify_rpc(HERE)
    for field,value in (('id',True),('immutable',False),('sym_name','wrong'),('type','[*]f32')):
        altered=[dict(r) for r in rpc];altered[0][field]=value
        with mock.patch.object(a,'raw',lambda _,altered=altered:json.dumps({'rpc_symbols':altered}).encode()):reject(lambda:a.verify_rpc(HERE))
    checks.append('RPC43 census and exact arithmetic export type reject boolean/name/type changes')
    print(json.dumps(dict(status='PASS_STATIC_AUDITOR_SOURCE_AND_SYNTHETIC_TESTS',checks=checks,
                         actual_ABI30_builds_audited=0,compiler_invocations=0,runtime_invocations=0,
                         auditor_sha256=hashlib.sha256((HERE/'audit_elf.py').read_bytes()).hexdigest()),indent=2))


if __name__=='__main__':main()
