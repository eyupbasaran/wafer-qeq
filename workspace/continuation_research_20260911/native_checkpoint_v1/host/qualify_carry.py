"""One pinned host carry invocation and exact independent canonical-row replay."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import time
import numpy as np
from carry_model import decode,carry,require

HERE=Path(__file__).resolve().parent
WORKSPACE=HERE.parents[2]
SOURCE=WORKSPACE/'continuation_research_20260910/native192_compensated_v1/host/evidence-v1'
ORACLE=WORKSPACE/'continuation_research_20260910/native192_compensated_v1/review/neumaier_oracle.py'
PINS={'manifest.json':'09aecea930efa714498ee051c46143e768b63abf1e92cbde154081f559fc3f47',
      'arrays.npz':'9a1ba08d3076c099774994467beb814ed9c7b08c318a9ebd5845805d6ee01d18'}
ORACLE_PIN='9ff00ce1a579dd4d09ebfd26f9091499b21e527e83f3f6b4d65f4b1615f86574'

def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def load_oracle():
    require(sha(ORACLE)==ORACLE_PIN,'Pinned exact arithmetic helper')
    s=importlib.util.spec_from_file_location('exact_binary32',ORACLE);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
    return m

def canonical(entries,qbits,fp):
    # Global row traversal is independent of native column/block traversal.
    rows=[[] for _ in range(192)]
    for row,col,bits in entries:rows[row].append((col,bits))
    prefixes=np.zeros((8,8,24,2),dtype='u4');output=np.zeros(192,dtype='u4')
    with fp.arithmetic_contract(require_normal_or_zero=True) as arithmetic:
        for row,terms in enumerate(rows):
            require(all(a[0]<b[0] for a,b in zip(terms,terms[1:])),'Canonical row uniqueness')
            total=correction=0;position=0
            for block in range(8):
                while position<len(terms) and terms[position][0]//24==block:
                    col,bits=terms[position]
                    product=fp.mul_bits(int(bits),int(qbits[col]))
                    adjusted=fp.sub_bits(product,correction)
                    updated=fp.add_bits(total,adjusted)
                    correction=fp.sub_bits(fp.sub_bits(updated,total),adjusted)
                    total=updated;position+=1
                prefixes[row//24,block,row%24]=[total,correction]
            require(position==len(terms),'All canonical products visited')
            output[row]=total
    return dict(prefix_bits=prefixes,output_bits=output,arithmetic=arithmetic)

def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    args.output.mkdir(exist_ok=False);start=time.monotonic();result=dict(status='FAIL_HOST_KAHAN_CARRY',device_runs=0,solver_runs=0,
        candidate_H_applications_started=0,audit_H_applications_started=0)
    try:
        for name,pin in PINS.items():require(sha(SOURCE/name)==pin,'Pinned source '+name)
        meta=json.loads((SOURCE/'manifest.json').read_bytes())
        require(meta['input_labels']==['s','t','q'],'Frozen label interpretation')
        with np.load(SOURCE/'arrays.npz',allow_pickle=False) as z:a={name:z[name].copy() for name in z.files}
        for name in ('source_rows','source_columns','source_value_bits'):
            require(a[name].shape==(7180,) and a[name].dtype==np.dtype('u4'),'Source coordinate schema '+name)
        blocks,decoded=decode(a)
        source=sorted(zip(map(int,a['source_rows']),map(int,a['source_columns']),map(int,a['source_value_bits'])))
        require(len(source)==len(decoded)==7180 and decoded==source,'All7180 native/source coordinate words')
        require(a['global_rhs_bits'].shape==(192,3) and a['global_rhs_bits'].dtype==np.dtype('u4'),'Three frozen inputs')
        fp=load_oracle();records=[];saved={}
        for j,label in enumerate(('s','t','q')):
            require(time.monotonic()-start<45,'Carry qualification budget')
            result['active_input']=label;result['active_stage']='candidate'
            q=a['global_rhs_bits'][:,j].copy();result['candidate_H_applications_started']+=1
            candidate=carry(blocks,q)
            with (args.output/(label+'-candidate.npz')).open('xb') as f:
                np.savez_compressed(f,input_bits=q,prefix_bits=candidate['prefix_bits'],output_bits=candidate['output_bits'])
            result['active_stage']='oracle';result['audit_H_applications_started']+=1
            audit=canonical(source,q,fp)
            with (args.output/(label+'-oracle.npz')).open('xb') as f:
                np.savez_compressed(f,prefix_bits=audit['prefix_bits'],output_bits=audit['output_bits'])
            result['active_stage']='comparison'
            require(candidate['products']==7180,'Exact candidate product count')
            for key in ('prefix_bits','output_bits'):
                mismatch=np.flatnonzero(candidate[key].ravel()!=audit[key].ravel())
                if mismatch.size:
                    result['first_mismatch']=dict(input=label,field=key,flat_index=int(mismatch[0]),
                        candidate_word=int(candidate[key].ravel()[mismatch[0]]),oracle_word=int(audit[key].ravel()[mismatch[0]]))
                require(np.array_equal(candidate[key],audit[key]),'Exact '+label+' '+key)
                saved[label+'_'+key]=candidate[key]
            records.append(dict(input=label,products=7180,prefix_words=3072,output_words=192,
                nonzero_correction_prefixes=int(np.count_nonzero(candidate['prefix_bits'][:,:,:,1]&0x7fffffff)),
                oracle_arithmetic=audit['arithmetic']))
        with (args.output/'states.npz').open('xb') as f:np.savez_compressed(f,**saved)
        result.update(status='PASS_HOST_CANONICAL_KAHAN_CARRY',records=records,
            candidate_H_applications=3,audit_H_applications=3,verified_prefix_words=9216,
            verified_output_words=576,states_sha256=sha(args.output/'states.npz'),
            source_pins=PINS,oracle_sha256=ORACLE_PIN,
            active_stage='complete',scope='Host arithmetic/data-order qualification only; no transport, compiler, full checkpoint or performance result')
    except BaseException as exc:result['error']=repr(exc)
    result.update(wall_seconds=time.monotonic()-start,code_sha256={n:sha(HERE/n) for n in ('carry_model.py','qualify_carry.py')})
    with (args.output/'result.json').open('x') as f:json.dump(result,f,indent=2,allow_nan=False)
    print(json.dumps(result,indent=2));return 0 if result['status'].startswith('PASS_') else 2

if __name__=='__main__':raise SystemExit(main())
