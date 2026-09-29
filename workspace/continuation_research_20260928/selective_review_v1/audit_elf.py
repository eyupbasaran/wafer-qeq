"""ABI30 local all-image static audit derived from the authenticated ABI29 audit.

Same315 matrix objects and35 compute+14 I/O images. Adds policy/source-review
binding and exact32-byte arith_status zero-initialization in every compute ELF.
No compilation, runtime, remote access, receipt acknowledgement or cleanup.
"""
import hashlib
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PARENT = ROOT/'continuation_research_20260928/cho105_review_v1'
PARENT_V1_SHA = 'cbbb3d7faba4c70ad4f2a39a9216b193a895cbcbe1d05e9c6b8431297e874dcc'
PARENT_V2_SHA = 'fcb376d3855b1085f33bf2b96a74d6c6e6deef6b9db0b0a68c0489788593921d'
REVIEW = ROOT/'continuation_research_20260928/selective_accumulation_review_v1/source-review-v1.json'
REVIEW_SHA = 'a71babaf38811cea398f2726d0ad8771fb08b507fa7d22f1ee8018a3bfb2d64e'
MANIFEST_PINS = {
    0:'41a74ad6e31f2936263ad69838aec0be3c266dbb1afa3f095031bc374c3d1f33',
    1:'fbdc3a3cccf67fbbc19196d3992386eb51b8fbad73efb9591d2f80133da93d18',
}


def adapted_source():
    first=(PARENT/'audit_elf.py').read_bytes()
    second=(PARENT/'audit_elf_v2.py').read_bytes()
    if hashlib.sha256(first).hexdigest()!=PARENT_V1_SHA or hashlib.sha256(second).hexdigest()!=PARENT_V2_SHA:
        raise ValueError('Authenticated parent static auditors changed')
    # Execute only the pinned v2 string derivation, stopping before its final
    # exec of the parent auditor. No parent audit/main is called here.
    marker="exec(compile(source,str(HERE/'audit_elf.py')"
    prefix=second.decode().split(marker)
    if len(prefix)!=2:raise ValueError('Unique pinned v2 adapter boundary')
    ns={'__file__':str(PARENT/'audit_elf_v2.py'),'__name__':'selective_static_parent_strings'}
    exec(compile(prefix[0],str(PARENT/'audit_elf_v2.py')+'::derive-only','exec'),ns)
    source=ns['source'].split("\nif __name__=='__main__':",1)[0]
    changes=[
        ("m['compiler_params']==PARAMS and m['abi']==29", "m['compiler_params']==PARAMS and all(type(v) is int for v in m['compiler_params'].values()) and m['abi']==30 and type(m['policy_id']) is int and m['policy_id']==ACCUMULATION_POLICY"),
        ("    initializer=parser()", "    initializer=parser()\n    rpc=verify_rpc(build)"),
        ("        records.append(dict(file=name,**ident(data),owner=owner,authored_x=owner%5,authored_y=owner//5,", "        arithmetic=zero_object(data)\n        records.append(dict(file=name,**ident(data),owner=owner,authored_x=owner%5,authored_y=owner//5,\n                            arith_status_object=arithmetic,"),
        ("    review_path=HERE/'source-review-v1.json';review=json.loads(raw(review_path))\n    need(review['status']=='PASS_INDEPENDENT_ABI29_SOURCE_COMPILE_ONLY_REVIEW' and review['candidate_manifest_sha256']==MANIFEST_SHA,'Independent source-plan join')", "    review_path=REVIEW; review=verify_review(source_before)"),
        ("result=dict(status='PASS_LOCAL_CHO105_ALL35_INITIALIZED_ELF_STATIC_AUDIT',abi=29,", "result=dict(schema='cho105-selective-static-audit-v1',status='PASS_LOCAL_CHO105_POLICY_ALL35_INITIALIZED_ELF_STATIC_AUDIT',abi=30,\n                accumulation_policy=ACCUMULATION_POLICY,compiler_params=dict(PARAMS),\n                arith_status_objects=35,arith_status_bytes_per_image=32,all_arith_status_initializers_zero=True,\n                arith_status_export=rpc,arith_status_address_proof_scope='ELF object address plus authenticated RPC/source export declaration; not runtime placement',"),
    ]
    for old,new in changes:
        if source.count(old)!=1:raise ValueError('Unique ABI30 static adaptation: '+old)
        source=source.replace(old,new,1)
    return source


exec(compile(adapted_source(),str(PARENT/'audit_elf.py')+'::ABI30','exec'),globals())
ACCUMULATION_POLICY=None


def configure(policy):
    global ACCUMULATION_POLICY,CANDIDATE,MANIFEST_SHA,PARAMS
    need(type(policy) is int and policy in (0,1),'Explicit typed policy')
    ACCUMULATION_POLICY=policy
    CANDIDATE=ROOT/'continuation_research_20260928/selective_accumulation_v1'/('candidate-allcomp-v1' if policy==0 else 'candidate-selective-v1')
    MANIFEST_SHA=MANIFEST_PINS[policy]
    PARAMS=dict(nrows=105,ncols=105,pcols=5,prows=7,max_local_nnz=294,
                max_local_nnz_cols=21,max_local_nnz_rows=15,local_vec_sz=3,
                local_out_vec_sz=3,y_pad_start_row_idx=15,accumulation_policy=policy)


def verify_review(source_inventory):
    data=raw(REVIEW);need(ident(data)['sha256']==REVIEW_SHA,'Frozen independent source review')
    r=json.loads(data)
    need(r['schema']=='cho105-selective-source-review-v1' and r['status']=='PASS_INDEPENDENT_SOURCE_ONLY' and
         r['abi']==30 and r['source_only'] is True and r['runtime_admission'] is False,
         'Independent source-only scope')
    need(r['source_manifest_sha256_by_policy']=={str(k):v for k,v in MANIFEST_PINS.items()} and
         r['compiler_params_by_policy'][str(ACCUMULATION_POLICY)]==PARAMS and
         r['common_source_inventory']==source_inventory,'Exact paired source-plan join')
    need(all(v is True for v in r['checks'].values()) and len(r['checks'])==15,
         'All frozen independent source checks passed')
    return r


def verify_rpc(build):
    r=json.loads(raw(build/'bin/out_rpc.json'))['rpc_symbols']
    need(len(r)==43 and len({v['name'] for v in r})==43 and len({v['id'] for v in r})==43,
         '42 distinct data exports plus start')
    rows=[v for v in r if v['name']=='arith_status']
    need(len(rows)==1,'One arithmetic status export')
    row=rows[0]
    need(row['kind']=='Var' and row['type']=='[*]u32' and row['sym_name']=='arith_status_ptr' and
         type(row['id']) is int and row['id']>0 and type(row['immutable']) is int and row['immutable']==0,
         'Exact mutable arithmetic status RPC type')
    return row


def zero_object(data, expected_name='arith_status', expected_bytes=32):
    """Exact initialized zeros from file-backed bytes or ELF PT_LOAD zero-fill.

    The usual zero array is NOBITS. Its complete object must be contained in one
    load-memory extent; any file-backed portion must itself contain zero bytes.
    No loader/stack/runtime behavior is inferred from this ELF initialization.
    """
    need(len(data)>=64 and data[:6]==b'\x7fELF\x02\x01','ELF64LE zero-object input')
    h=struct.unpack_from('<HHIQQQIHHHHHH',data,16)
    _,_,version,_,poff,soff,_,eh,ps,pn,ss,sn,shnames=h
    need(version==1 and eh==64 and ps==56 and ss==64 and pn>0 and sn>0 and
         poff>=64 and soff>=64 and poff+ps*pn<=len(data) and soff+ss*sn<=len(data),'ELF zero-object table bounds')
    sections=[struct.unpack_from('<IIQQQQIIQQ',data,soff+ss*i) for i in range(sn)]
    loads=[struct.unpack_from('<IIQQQQQQ',data,poff+ps*i) for i in range(pn)]
    for s in sections:
        need(s[1]==8 or s[4]+s[5]<=len(data),'ELF section bounds')
    for p in loads:
        need(p[2]+p[5]<=len(data) and (p[0]!=1 or p[5]<=p[6]),'ELF load bounds')
    def string(table,index):
        need(0<=index<len(table) and b'\0' in table[index:],'Bounded symbol string')
        return table[index:].split(b'\0',1)[0].decode()
    need(0<shnames<len(sections) and sections[shnames][1]==3,'Section-name table')
    names=sections[shnames];section_names=data[names[4]:names[4]+names[5]]
    objects=[]
    for st in sections:
        if st[1]!=2:continue
        need(st[9]==24 and st[5]%24==0 and 0<st[6]<len(sections) and sections[st[6]][1]==3,'Object symtab shape')
        t=sections[st[6]];strings=data[t[4]:t[4]+t[5]]
        for at in range(st[4],st[4]+st[5],24):
            ni,info,_,si,address,size=struct.unpack_from('<IBBHQQ',data,at)
            name=string(strings,ni)
            canonical=re.sub(r'^\$\$csl_base_address\$\$[0-9]+\$\$', '',name)
            if canonical!=expected_name:continue
            need(info&15==1 and size==expected_bytes and 0<si<len(sections),'Exact zero object size/type')
            s=sections[si]
            need(s[1] in (1,8) and s[2]&3==3 and s[3]<=address and
                 address+size<=s[3]+s[5]<=48128 and address%4==0,'Allocated writable zero-object bounds')
            covering=[p for p in loads if p[0]==1 and p[3]<=address and address+size<=p[3]+p[6]]
            need(covering,'Complete zero-object PT_LOAD memory coverage')
            for p in covering:
                relative=address-p[3]
                file_count=max(0,min(size,p[5]-relative))
                payload=data[p[2]+relative:p[2]+relative+file_count]+bytes(size-file_count)
                need(len(payload)==size and payload==bytes(size),'Exact all-zero initialized load bytes')
                if s[1]==1:
                    need(file_count==size and s[4]+address-s[3]==p[2]+relative,'PROGBITS load/section agreement')
                else:
                    need(address>=p[3]+p[5],'NOBITS object lies entirely in zero-fill tail')
            objects.append(dict(address=address,bytes=size,extent=size//4,dtype='u4',
                                elf_symbol_name=name,section=string(section_names,s[0]),
                                section_type=s[1],section_flags=s[2],all_zero=True,
                                initialization='PT_LOAD_zero_fill' if s[1]==8 else 'file_backed_zero_bytes',
                                sha256=hashlib.sha256(bytes(size)).hexdigest(),
                                pt_load_destination_tokens=sorted({hex(p[4]) for p in covering})))
    need(len(objects)==1,'One unique complete zero-object symbol')
    return objects[0]


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('build','source','output'):p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--accumulation-policy',type=int,choices=(0,1),required=True)
    a=p.parse_args();configure(a.accumulation_policy);audit(a.build,a.source,a.output)
