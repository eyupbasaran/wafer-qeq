"""Synthetic closed-schema loader rejection tests; no real chemistry inputs."""
import json
import tempfile
from pathlib import Path
import numpy as np
from scipy import sparse
from common import HERE,save,sha,need
import input_io as io

def reject(fn,label):
    try:fn()
    except (ValueError,TypeError,KeyError):return label
    raise AssertionError('Not rejected: '+label)

def main():
    passed=[]
    with tempfile.TemporaryDirectory(prefix='e2-closed-schema-') as name:
        folder=Path(name);H=sparse.eye(105,format='csr',dtype=np.float32)*np.float32(2)
        sparse.save_npz(folder/'h32_csr.npz',H)
        np.savez_compressed(folder/'solver-inputs.npz',chi=np.ones(105,np.float32),B=np.full(105,.5,np.float32),w=np.full(105,.5,np.float32))
        m=dict(schema='temporal-fp32-solver-only-v1',case_id='CHO105_0',files={p:sha(folder/p) for p in io.DATA},n=105,nnz=105,vector_names=['chi','B','w'],vector_dtype='float32')
        (folder/'manifest.json').write_text(json.dumps(m),encoding='utf-8')
        pin=sha(folder/'manifest.json');io.load_bundle(folder,pin,0);passed.append('synthetic_105_closed_bundle')
        passed.append(reject(lambda:io.load_bundle(folder,'0'*64,0),'wrong_manifest_pin'))
        passed.append(reject(lambda:io.load_bundle(folder,pin,1),'wrong_frame_identity'))
        # Synthetic fixtures are created/altered only inside a temporary test directory.
        extra=folder/'q_reference.npz';extra.write_bytes(b'forbidden')
        passed.append(reject(lambda:io.load_bundle(folder,pin,0),'extra_reference_file'));extra.unlink()
        np.savez_compressed(folder/'solver-inputs.npz',chi=np.ones(105,np.float32),B=np.full(105,.5,np.float32),w=np.full(105,.5,np.float32),q_reference=np.zeros(105))
        m['files']['solver-inputs.npz']=sha(folder/'solver-inputs.npz');(folder/'manifest.json').write_text(json.dumps(m),encoding='utf-8')
        passed.append(reject(lambda:io.load_bundle(folder,sha(folder/'manifest.json'),0),'hidden_reference_array'))
        sequence=folder/'sequence.json';s=dict(schema='temporal-previous-charge-inputs-v1',frames=[dict(step=i,manifest_sha256='a'*64) for i in range(16)])
        sequence.write_text(json.dumps(s));io.load_sequence(sequence,sha(sequence));passed.append('exact16_chronological_sequence')
        s['frames'].pop();sequence.write_text(json.dumps(s));passed.append(reject(lambda:io.load_sequence(sequence,sha(sequence)),'missing_frame'))
        s['frames'].append(dict(step=14,manifest_sha256='a'*64));sequence.write_text(json.dumps(s));passed.append(reject(lambda:io.load_sequence(sequence,sha(sequence)),'duplicate_frame'))
    need(io.rss()>0,'Windows RSS observer works');passed.append('RSS_observer')
    save(HERE/'input-tests-v1.json',dict(status='PASS_SYNTHETIC_INPUT_TESTS',tests=passed,real_inputs_read=False,sources={n:sha(HERE/n) for n in ('input_io.py','input_tests.py','common.py')}))
    print(passed)

if __name__=='__main__':main()
