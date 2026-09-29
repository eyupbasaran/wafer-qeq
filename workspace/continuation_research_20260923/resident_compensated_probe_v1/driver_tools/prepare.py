"""Source/input preparation only for the ABI4 resident diagnostic; never import SDK."""
import argparse
import difflib
import hashlib
import io
import json
from pathlib import Path
import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
SOURCE=HERE.parent/'source_tools/candidate-v2'
CANDIDATE_SHA='2435ff6bdd22f879898858202e29881c215f31f26566a7b99e63d1af47ef68c0'
OLD=ROOT/'continuation_research_20260922/checkpoint_probe_v1/probe_driver.py'
OLD_SHA='d64a212be2787ef7d36a1ddb7153683e8e3e3c7455b8d028308058fb133cb057'
REDUCE=ROOT/'continuation_research_20260916/grid_pilot_v1/native_reduce_model.py'
REDUCE_SHA='e701376c4de265946b06d9fb9d968f95ae4bb9d9de4e55597afdc4cc81b69f40'
PROTOCOL=ROOT/'continuation_research_20260923/compensated_repeat_v1/driver_tools/protocol_validation.py'
PROTOCOL_SHA='5b672925bb9df379b1e35833dbad34e7a6e45283c477d9b1779cf7e7d3f2ff83'
VECTORS=Path('C:/Users/eyupa/Documents/ChatGPT/SC Asia/experiments/resident_solver_v1/cpu_control997_v1/output/permuted_solver_inputs.npz')
VECTOR_SHA='1b16ea8fca7d4de497f903ea74a3ce8158705d31feb8c7b1c4f9016d4bc80257'
LAYOUT_SHA='8e53dd1a16bc6a7f46d2c414c090a6cc2764a2a45562116c914d297486470c2a'
PILOT_SPEC={'pilot_input_bits':(6,'u4'),'pilot_status':(24,'u4'),'pilot_vectors':(12,'u4'),
    'pilot_scalars':(12,'u4'),'pilot_snapshots':(9,'u4'),'pilot_time':(6,'u2')}
NATIVE_SPEC={'run_config':(2,'u4'),'row_input_bits':(3,'u4'),'x_tx_buf':(3,'u4'),
    'y_local_buf':(3,'u4'),'q_column_bits':(75,'u4'),'output_bits':(3,'u4'),
    'native_status':(24,'u4'),'body_status':(4,'u4'),'wrapper_status':(12,'u4'),
    'time_words':(6,'u4'),'cumulative_errors':(1,'u4'),'precheck_result':(3,'u4'),
    'ready_result':(3,'u4'),'done_result':(3,'u4'),'transpose_status':(12,'u4'),
    'transpose_init_result':(3,'u4'),'transpose_phase_results':(9,'u4'),
    'transpose_received':(4,'u4'),'q_ready_result':(3,'u4'),
    'q_ready_time_words':(3,'u4'),'q_ready_clock_status':(1,'u4'),'local_nnz':(1,'u2')}

def need(ok,label):
    if not ok:raise ValueError(label)
def ident(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def read(path,sha=None):
    path=Path(path);need(path.is_file() and not path.is_symlink(),'Regular file')
    raw=path.read_bytes();need(len(raw)<4*1024**2,'Bounded source/input')
    if sha:need(ident(raw)['sha256']==sha,'Exact frozen input '+str(path))
    return raw
def text(raw):return raw.decode().replace('\r\n','\n')
def replace(s,a,b,count=1):
    need(s.count(a)==count,'Exact adaptation anchor: '+a[:70]);return s.replace(a,b)
def function_replace(s,name,new):
    start=s.index('def '+name+'(');end=s.find('\ndef ',start+1)
    need(end!=-1,'Following function delimiter')
    return s[:start]+new.strip()+'\n\n'+s[end+1:]

def fixture():
    raw=read(VECTORS,VECTOR_SHA)
    with np.load(io.BytesIO(raw),allow_pickle=False) as z:
        need(set(z.files)=={'chi','B','w'},'Closed permuted frame997 vector inputs')
        chi,B,w=[z[k].copy() for k in ('chi','B','w')]
    for a in (chi,B,w):need(a.shape==(3000,) and a.dtype==np.dtype('f4'),'Exact FP32 vector')
    need(np.array_equal(B.view('u4'),w.view('u4')) and np.all(B>0),'Positive B=w')
    values=np.concatenate((chi.reshape(25,40,3),B.reshape(25,40,3)),axis=2).view('u4')
    stream=io.BytesIO();np.savez_compressed(stream,pilot_input_bits=values)
    return stream.getvalue(),values

def driver(raw,input_pin):
    s=text(raw)
    s=replace(s,'One checkpoint/restart diagnostic SDK session with five terminal readbacks.',
        'One ABI4 L3 resident diagnostic SDK session with terminal pilot/native readbacks.')
    s=replace(s,'chi[2]/B[2]','chi[3]/B[3]')
    s=replace(s,'WIDTH, HEIGHT, OWNERS = 50, 30, 1500','WIDTH, HEIGHT, OWNERS = 40, 25, 1000')
    s=replace(s,'INPUT_BYTES = 1228','INPUT_BYTES = '+str(input_pin['bytes']))
    s=replace(s,"INPUT_SHA256 = '06d336944888dd92c8b07df64eb955b8163b65736506ece44db9427d3b62679b'",
        'INPUT_SHA256 = '+repr(input_pin['sha256'])+'\nCANDIDATE_SHA256 = '+repr(CANDIDATE_SHA))
    start=s.index('SPEC = {');end=s.index('MATRIX_SHA256',start)
    s=s[:start]+'PILOT_SPEC = '+repr(PILOT_SPEC)+'\nNATIVE_SPEC = '+repr(NATIVE_SPEC)+'\nSPEC = dict(PILOT_SPEC, **NATIVE_SPEC)\n'+\
        'PARAMS = dict(nrows=3000,ncols=3000,pcols=40,prows=25,max_local_nnz=1380,\n'+\
        '    max_local_nnz_cols=75,max_local_nnz_rows=120,local_vec_sz=3,local_out_vec_sz=3,y_pad_start_row_idx=120)\n'+s[end:]
    s=function_replace(s,'check_candidate','''
def check_candidate(manifest):
    need(manifest['schema']=='resident-compensated-L3-three-H-snapshot-source-v1','ABI4 source schema')
    need(manifest['geometry']==dict(pcols=40,prows=25,participants=1000,n=3000,lanes_per_owner=3),'Full geometry')
    need(manifest['source_matrix_sha256']==MATRIX_SHA256 and manifest['permutation_sha256']==PERMUTATION_SHA256,'Frame997 identity')
    need(manifest['abi_version']==4 and manifest['max_h_epochs']==3 and manifest['external_starts_max']==1,'One start/three H ABI4')
    need(manifest['physical_H_sequence']==[0,0,0] and manifest['logical_H_sequence']==[0,1,0],'Physical/logical mode distinction')
    need(manifest['complete_reason']==5 and manifest['not_exercised_reason']==1,'Diagnostic versus accepted branch')
    expected={n:dict(elements=e,element_type='u16' if k=='u2' else 'u32',bytes=e*np.dtype(k).itemsize) for n,(e,k) in PILOT_SPEC.items()}
    need(manifest['abi']['exports']==expected,'Exact six pilot exports')
    need(len(manifest['sources'])==1009 and sum(n.startswith('matrix/') for n in manifest['sources'])==1000,'All real matrix initializers')
    need(manifest['all1000_matrix_initializers_byte_identical'] and manifest['native_compensated_operator_byte_identical'],'Frozen matrix/operator')
''')
    s=replace(s,'1501 <= len(expected)','1001 <= len(expected)')
    s=replace(s,"    need(receipt['candidate_manifest_sha256'] == candidate_id['sha256'], 'Compile receipt binds another candidate')",
        "    need(candidate_id['sha256']==CANDIDATE_SHA256,'Exact ABI4 candidate pin')\n"
        "    need(type(receipt['returncode']) is int and receipt['returncode']==0,'Successful compile receipt')\n"
        "    need(receipt['files']['candidate-manifest.json']==candidate_id,'Receipt candidate binding')\n"
        "    need({n[7:]:p for n,p in receipt['files'].items() if n.startswith('source/')}==candidate['sources'],'Receipt source inventory')")
    for a,b,c in [
        ('(HEIGHT, WIDTH, 4)','(HEIGHT, WIDTH, 6)',1),('values[:, :, 2:]','values[:, :, 3:]',1),
        ('WIDTH, HEIGHT, 4,','WIDTH, HEIGHT, 6,',1),("extent=4, device_type='u32'","extent=6, device_type='u32'",1),
        ('len(records) == 5','len(records) == len(SPEC)',1),('input_bits.reshape(OWNERS, 4)','input_bits.reshape(OWNERS, 6)',1),
        ("owner_order='owner=50*y+x'","owner_order='owner=40*y+x'",1),('root=dict(owner=1499, x=49, y=29)','root=dict(owner=999, x=39, y=24)',1),
        ('(30,50,extent)','(25,40,extent)',1),('Root owner1499=(49,29)','Root owner999=(39,24)',1)]:s=replace(s,a,b,c)
    return s.encode()

def reduction(raw):
    s=text(raw)
    for a,b,c in [('50x30','40x25',1),('WIDTH, HEIGHT = 50, 30','WIDTH, HEIGHT = 40, 25',1),
        ('68ea9f4a513db2c9e7be71028dc78b6246aa9c0aeeaa7ac404e1b1f7388096d4',LAYOUT_SHA,1),
        ('50*y+x','40*y+x',1),('1500','1000',5),('x=0..48','x=0..38',1),('y=0..28','y=0..23',1)]:s=replace(s,a,b,c)
    return s.encode()

def prepare():
    outputs=['probe_driver.py','native_reduce_model.py','protocol_validation.py','helpers.json','driver.diff','fixture-v1']
    need(all(not (HERE/n).exists() for n in outputs),'Fresh derived files only')
    candidate=json.loads(read(SOURCE/'manifest.json',CANDIDATE_SHA))
    inp,values=fixture();pin=ident(inp)
    files={'probe_driver.py':driver(read(OLD,OLD_SHA),pin),'native_reduce_model.py':reduction(read(REDUCE,REDUCE_SHA))}
    p=text(read(PROTOCOL,PROTOCOL_SHA))
    p=replace(p,"SEQUENCE = ((0, 'q55'), (0, 'q48'), (0, 'q55'))","SEQUENCE = ((0, 'Hp_initial'), (0, 'Hq_checkpoint'), (0, 'Hp_restart'))")
    p=replace(p,'Protocol specialization for one arbitrary checkpoint-q ordinary call.','Protocol specialization for the terminal ordinary call of the resident diagnostic.')
    files['protocol_validation.py']=p.encode()
    for n,b in files.items():
        with (HERE/n).open('xb') as f:f.write(b)
    out=HERE/'fixture-v1';out.mkdir()
    with (out/'native-inputs.npz').open('xb') as f:f.write(inp)
    manifest=dict(schema='resident-L3-ABI4-input-v1',status='PASS_FROZEN_INPUTS_ONLY',
        input_archive=dict(path='native-inputs.npz',**pin),candidate_manifest_sha256=CANDIDATE_SHA,
        source_permuted_vectors_sha256=VECTOR_SHA,coordinate_order='permuted owner=40*y+x; indices3*owner+lane',
        source_matrix_sha256=candidate['source_matrix_sha256'],permutation_sha256=candidate['permutation_sha256'],
        input_shape=list(values.shape),input_dtype=values.dtype.str,input_raw_sha256=ident(values.tobytes())['sha256'],
        fields=['chi[3]','B[3]'],reference_outputs_in_archive=False,matrix_upload=False)
    with (out/'native-manifest.json').open('x') as f:json.dump(manifest,f,indent=2)
    diff=''.join(difflib.unified_diff(text(read(OLD,OLD_SHA)).splitlines(True),text(files['probe_driver.py']).splitlines(True),fromfile='old/probe_driver.py',tofile='ABI4/probe_driver.py'))
    with (HERE/'driver.diff').open('x') as f:f.write(diff)
    helpers=dict(schema='resident-ABI4-driver-helpers-v1',candidate_manifest_sha256=CANDIDATE_SHA,
        parent_driver_sha256=OLD_SHA,parent_reduce_sha256=REDUCE_SHA,parent_protocol_sha256=PROTOCOL_SHA,
        files={n:ident(raw) for n,raw in files.items()},native_execution=False,source_cases_run=0)
    helpers['files']['protocol_adapter.py']=ident(read(HERE/'protocol_adapter.py'))
    with (HERE/'helpers.json').open('x') as f:json.dump(helpers,f,indent=2)
    print(json.dumps(dict(status='PASS_LOCAL_DRIVER_PREPARATION_ONLY',files=helpers['files'],input=pin),indent=2))

if __name__=='__main__':prepare()
