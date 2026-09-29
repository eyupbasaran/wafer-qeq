"""Read-only source/ELF accounting for a design, not a solver/candidate generator."""
import hashlib
import json
from pathlib import Path
import re
import struct

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
SOURCES={
    'resident':('continuation_research_20260928/sdk_resident_pruned_v1/candidate-v1/source/kernel.csl','30d0fe66baeac039ee06ae3ec4f9c80faa965339223f6056b69ca35b403c2523'),
    'operator':('continuation_research_20260926/sdk_compensated_bridge_v1/candidate-v1/source/kernel.csl','b0d5f2ee279f3c59d1f5f096b59114f8e70f600020d28efd6f03615c77f9e5e5'),
    'collective':('continuation_research_20260926/sdk_compensated_bridge_v1/candidate-v1/source/third_party/cerebras_allreduce/pe.csl','9d1d28edb72e757ecfe07d5bd18514bf729186bf5faac994b391d6c5346b8fa3'),
    'memory':('continuation_research_20260926/sdk_compensated_compile_v1/retrieval-v1/retrieved/memory.json','25541bef7f462d7eb226a80080eca0d55d9a07ef00c5b4d570b5dd11c82c615e'),
    'elf':('continuation_research_20260926/sdk_compensated_compile_v1/retrieval-v1/retrieved/build/bin/out_519_0.elf','db93cb47b71e1ceab24e2b0c62da9ed2c1fa26f1b256abaa4d6820662ab8ec00'),
}


def need(ok,message):
    if not ok:raise ValueError(message)


def read(name):
    path,pin=SOURCES[name];p=ROOT/path
    need(p.is_file() and not p.is_symlink(),'Regular evidence')
    data=p.read_bytes();need(hashlib.sha256(data).hexdigest()==pin,'Pinned '+name)
    return data


def bytes_of(specs):
    sizes={'u16':2,'u32':4,'f32':4}
    return sum(n*sizes[t] for n,t in specs.values())


def source_arrays(source,specs):
    for name,(extent,kind) in specs.items():
        pattern=r'var\s+'+re.escape(name)+r'\s*=\s*@zeros\(\['+str(extent)+r'\]'+kind+r'\);'
        need(len(re.findall(pattern,source))==1,'Exact declared source array '+name)


def symbols(data):
    h=struct.unpack_from('<HHIQQQIHHHHHH',data,16)
    ss=[struct.unpack_from('<IIQQQQIIQQ',data,h[5]+h[10]*i) for i in range(h[11])]
    out={}
    for s in ss:
        if s[1]!=2:continue
        names=ss[s[6]];strings=data[names[4]:names[4]+names[5]]
        for at in range(s[4],s[4]+s[5],24):
            ni,info,_,si,address,size=struct.unpack_from('<IBBHQQ',data,at)
            if info&15 not in (1,2) or not size or address>=49152:continue
            name=strings[ni:].split(b'\0',1)[0].decode()
            name=re.sub(r'^\$\$csl_base_address\$\$[0-9]+\$\$','',name)
            need(name not in out,'Unique named ELF object/function')
            out[name]=dict(bytes=size,address=address,type=info&15)
    return out


def main():
    spec=json.loads((HERE/'contract.json').read_bytes())
    resident=read('resident').decode();operator=read('operator').decode();collective=read('collective').decode()
    source_arrays(resident,spec['worker_existing_method_arrays'])
    source_arrays(resident,spec['coordinator_existing_method_arrays'])
    source_arrays(operator,spec['historical_two_H_arrays_no_credit'])
    fragment=resident.split('fn pilot_barrier_done() bool {',1)[1].split('\nfn pilot_start()',1)[0]
    observed={int(v) for v in re.findall(r'\bs == ([0-9]+)',fragment)}
    need(observed==set(spec['completed_phases']),'Complete exact scalar phase set')
    need('const first: f32 = pilot_add(a[0], a[1]);' in resident and
         'return pilot_add(first, a[2]);' in resident,'Preserved local left-associated sums')
    need('f_before_root_broadcast();\n        }\n        broadcast_to_all( wvlts_per_pe );' in collective,
         'Existing hook is synchronous before broadcast')
    need('@mov32(dest_dsr, src1_dsr, .{.async=true} );' in collective,'Broadcast copies raw words')
    mem=json.loads(read('memory'));worst=max(mem['images'],key=lambda r:r['low_memory_end'])
    need(worst['file']=='bin/out_519_0.elf' and worst['low_memory_end']==46272,'Actual worst worker anchor')
    syms=symbols(read('elf'))
    actual_history={n:syms[n] for n in spec['historical_two_H_arrays_no_credit']}
    history_bytes=bytes_of(spec['historical_two_H_arrays_no_credit'])
    need(sum(v['bytes'] for v in actual_history.values())==history_bytes,'Actual allocated old history bytes')
    w_arrays=bytes_of(spec['worker_existing_method_arrays'])
    c_arrays=bytes_of(spec['coordinator_existing_method_arrays'])
    reply=4*len(spec['reply_words']);request=4*len(spec['request_words']);control=4*len(spec['worker_control_words'])
    worker_common=w_arrays+reply+control
    worker_root=worker_common+request+6
    coordinator=c_arrays+sum(v[1] for v in spec['coordinator_scalar_state'])+reply+request+control+12
    need((w_arrays,worker_common,worker_root,coordinator,history_bytes)==(336,400,438,304,712),'Exact prospective uncompressed data accounting')
    result=dict(status='PASS_SOURCE_EXACT_DESIGN_ACCOUNTING_ONLY',phase_count=len(observed),
                source_pins=SOURCES,actual_operator_endpoint=46272,reserved_limit=48128,margin=1856,
                exact_source_method_observation_bytes=w_arrays,prospective_worker_nonroot_data_bytes=worker_common,
                prospective_worker_root_raw_data_bytes=worker_root,worker_root_with4byte_roundup=440,
                remaining_additional_code_descriptor_alignment_budget=1416,
                prospective_coordinator_raw_data_bytes=coordinator,
                old_two_H_history_bytes_no_credit=history_bytes,actual_old_history_objects=actual_history,
                actual_existing_barrier_done=syms['barrier_done'],
                counts_example=dict(K=48,C=3,math_SUMs=560,terminal_MAX=1,
                                    added_request_reply_pairs=561,added_raw_command_broadcasts=561,
                                    added_adjacent_request_reply_word_hops=561*20,
                                    added_spanning_tree_command_word_hops=561*12*999),
                storage_is_not_complete_machine_code_or_stack_bound=True,
                compilation_admitted=False,runtime_admitted=False,solver_executed=False)
    print(json.dumps(result,indent=2,allow_nan=False))


if __name__=='__main__':main()
