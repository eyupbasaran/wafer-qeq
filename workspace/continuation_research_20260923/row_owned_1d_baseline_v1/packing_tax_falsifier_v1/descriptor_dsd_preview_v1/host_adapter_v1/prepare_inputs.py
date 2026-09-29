"""Dormant input-only preparation; invoke only after separate root approval."""
import argparse,hashlib,importlib.util,json
from pathlib import Path
import numpy as np
import contract as c
HERE=Path(__file__).resolve().parent;PACK=HERE.parents[1]
ENCODER=PACK/'descriptor_preview_v1/encoder.py';ENCODER_SHA='0ddb4491b5bf74f16202bc349ad35e721d66a358d606abae196d2b2e53dd3a83'
SOURCE_PINS={'derive.py':'b8f1924ce2bde551894c1e082e27b8d592500bd3bcc5460821b384606d8b05ac',
             'descriptor_copy.csl':'33e6705903294005fee45daf31ef378c8f2a70fc750fbf06d4bff3f5fd56b90a'}
def encoder():
    c.need(c.ident(ENCODER.read_bytes())['sha256']==ENCODER_SHA,'Pinned maximal contiguous-pair encoder')
    spec=importlib.util.spec_from_file_location('descriptor_pinned_encoder',ENCODER);e=importlib.util.module_from_spec(spec);spec.loader.exec_module(e);return e
def encode_items(items):
    e=encoder();programs=[]
    for item in items:
        u=item['upload'];programs.append(e.encode(u['local_masks'].reshape(25,4),u['farther_masks'].reshape(26,4),u['rank_prefix'],item['case']['owner']))
    capacity=max(1,max(len(p['descriptors']) for p in programs));c.need(capacity<=6120,'Maximum descriptor capacity')
    archive={}
    for item,program in zip(items,programs):
        words=np.zeros((capacity,3),dtype='<u2');words[:len(program['descriptors'])]=program['descriptors'];offsets=program['offsets'].copy()
        c.validate_descriptors(item,words,offsets,capacity);key=item['case']['case_id']
        archive[key+'__descriptor_words']=words;archive[key+'__descriptor_offsets']=offsets
    return capacity,archive
def prepare(output):
    output=Path(output).resolve();c.need(output.parent==HERE and not output.exists(),'Exclusive descriptor input fixture')
    for n,sha in SOURCE_PINS.items():c.need(c.ident((HERE.parent/n).read_bytes())['sha256']==sha,'Frozen generic source '+n)
    test=json.loads((HERE/'tests-v2/result.json').read_bytes());c.need(test['passed'] is True and test['known_terminated'] is True and test['returncode']==0,'Passed bounded adapter tests')
    meta,items=c.base.load_fixture(PACK/'fixture-v1');capacity,arrays=encode_items(items)
    output.mkdir();(output/'scalar').mkdir()
    for name in ('manifest.json','inputs.npz'):
        with (output/'scalar'/name).open('xb') as f:f.write((PACK/'fixture-v1'/name).read_bytes())
    with (output/'descriptors.npz').open('xb') as f:np.savez_compressed(f,**arrays)
    result=dict(schema='descriptor-packing-input-v1',status='PASS_FROZEN_INPUT_ONLY_DESCRIPTORS',abi=2,cases=meta['cases'],
        descriptor_capacity=capacity,descriptor_archive=c.ident((output/'descriptors.npz').read_bytes()),
        scalar_fixture_sha256=c.SCALAR_FIXTURE_SHA,scalar_input_sha256=c.INPUT_SHA,host_only_oracle=meta['host_only_oracle'],
        added_PE_payload_bytes=6*capacity+108,remote_expected_outputs=False,native_execution=False,compiled_fit=False,
        sources={str(p):c.ident(p.read_bytes()) for p in (Path(__file__),HERE/'contract.py',HERE/'derive.py',HERE/'test_adapter.py',ENCODER,HERE/'tests-v2/result.json')})
    c.save(output/'manifest.json',result);c.load_fixture(output,c.ident((output/'manifest.json').read_bytes())['sha256']);return result
if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,required=True);print(json.dumps(prepare(parser.parse_args().output),indent=2))
