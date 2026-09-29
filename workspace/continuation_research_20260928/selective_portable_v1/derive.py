"""Generate a small exact ABI30 adaptation of the pinned ABI29 portable files.

Local source generation only; no package, compiler, SDK, SSH or runtime call.
Both policy manifests must already exist and be explicitly pinned. Emission
does not confer source review, actual-compile admission or runtime acceptance.
"""
import argparse
import ast
import hashlib
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
PARENT=HERE.parent/'cho105_portable_v1'
PINS={'driver.py':'13fe4300474f6f780d5bf65ffecebc9d8873a9309426ef36c8c72eaec0e9417b',
      'contract.py':'bc8ec32d4b6f4d1c9bf4b00ca8a4dbad6942b7dc16601d5a04b04ddd08d7d05b'}
INPUT='534657e20365a02057b3b3a18b849e06a46bde8afee3d77df2d98e1e7255f453'
MATRIX='b5e81a785530760bdb346fcf9e062633a77f239e423069b57a617ea2758b3e10'
BASE_PARAMS=dict(nrows=105,ncols=105,pcols=5,prows=7,max_local_nnz=294,max_local_nnz_cols=21,
                 max_local_nnz_rows=15,local_vec_sz=3,local_out_vec_sz=3,y_pad_start_row_idx=15)


def need(ok,msg):
    if not ok:raise ValueError(msg)


def ident(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())


def once(code,old,new):
    need(code.count(old)==1,'Exact one replacement '+old[:100]);return code.replace(old,new,1)


def check_candidate(path,pin,policy):
    need(path.is_dir() and not path.is_symlink(),'Regular candidate directory')
    raw=(path/'manifest.json').read_bytes();need(ident(raw)['sha256']==pin,'Explicit candidate manifest pin')
    m=json.loads(raw);need(m['abi']==30 and m['compiler_params']==dict(BASE_PARAMS,accumulation_policy=policy),'Exact policy params')
    need(m['artifacts']['inputs.npz']['sha256']==INPUT and m['artifacts']['matrix-arrays.npz']['sha256']==MATRIX,'Frozen inputs/matrix')
    need(ident((path/'inputs.npz').read_bytes())==m['artifacts']['inputs.npz'],'Actual method input archive')
    need(ident((path/'matrix-arrays.npz').read_bytes())==m['artifacts']['matrix-arrays.npz'],'Actual matrix archive')
    names={p.relative_to(path/'source').as_posix() for p in (path/'source').rglob('*') if p.is_file()}
    need(names==set(m['sources']) and len(names)==44,'Closed44 source files')
    for name in names:
        p=path/'source'/name;need(not p.is_symlink() and ident(p.read_bytes())==m['sources'][name],'Actual source '+name)
    return m


def adapt_contract(code,source_shas):
    code=code.replace('ABI29','ABI30').replace('abi29','abi30')
    code=once(code,"SOURCE_SHA = 'd095a8dd1df476c61d4da4fa2caca6befa1e618f02f287020b8d4bd803bb455e'",'SOURCE_SHAS = '+repr(source_shas))
    code=once(code,"PROTOCOL = 'cho105_abi30_all_dynamic_full_static_initial_final_v1'","PROTOCOL = 'cho105_abi30_policy_all_dynamic_full_static_initial_final_v1'")
    code=once(code,"STATUS = 'PASS_CHO105_RESIDENT_READBACK_ABI30_ONLY'","STATUS = 'PASS_CHO105_SELECTIVE_READBACK_ABI30_ONLY'")
    code=once(code,"    'pilot_input_bits': (6, 'u4'), 'pilot_status': (24, 'u4'),","    'arith_status': (8, 'u4'),\n    'pilot_input_bits': (6, 'u4'), 'pilot_status': (24, 'u4'),")
    code=once(code,'def load_inputs(folder):','def load_inputs(folder, policy):\n    source_sha(policy)')
    code=once(code,"identity(raw)['sha256'] == SOURCE_SHA","identity(raw)['sha256'] == source_sha(policy)")
    code=once(code,"manifest['abi'] == 29 and manifest['compiler_params'] == PARAMS","manifest['abi'] == 30 and manifest['compiler_params'] == params(policy)")
    code=once(code,'def check_admission(a):','def check_admission(a, policy):\n    source_sha(policy)')
    code=once(code,"schema='cho105-sdk-resident-compile-admission-v1'","schema='cho105-sdk-selective-compile-admission-v1'")
    code=once(code,"arm='sdk', abi=29, source_manifest_sha256=SOURCE_SHA, input_archive_sha256=INPUT_SHA,",
              "arm='sdk', abi=30, accumulation_policy=policy, compiler_params=params(policy),\n                 source_manifest_sha256=source_sha(policy), input_archive_sha256=INPUT_SHA,")
    code=once(code,"    for key in ('max_low_memory_end', 'max_low_load_end'):",
              "    need(all(type(v) is int for v in a['compiler_params'].values()), 'Integer compiled parameters')\n    for key in ('max_low_memory_end', 'max_low_load_end'):")
    code=once(code,'def verify_session(value):','def verify_session(value, policy):\n    source_sha(policy)\n    need(type(value[\'accumulation_policy\']) is int and value[\'accumulation_policy\'] == policy, \'Expected session policy\')')
    code=once(code,"check_admission(value['provenance'])","check_admission(value['provenance'], policy)")
    code+='''\n\ndef source_sha(policy):
    need(type(policy) is int and policy in (0, 1), 'Explicit compile-time accumulation policy')
    return SOURCE_SHAS[policy]


def params(policy):
    source_sha(policy)
    return dict(PARAMS, accumulation_policy=policy)
'''
    need('SOURCE_SHA,' not in code and 'abi=29' not in code,'No stale pins/ABI')
    ast.parse(code);return code


def adapt_driver(code):
    code=code.replace('ABI29','ABI30').replace('CHO105_RESIDENT_','CHO105_SELECTIVE_')
    code=once(code,'def preflight(build, admission_path, admission_sha, arm):',
              'def preflight(build, admission_path, admission_sha, arm, policy):\n    c.source_sha(policy)')
    code=once(code,'c.check_admission(c.closed_json(raw))','c.check_admission(c.closed_json(raw), policy)')
    code=once(code,'def run_session(build, inputs, matrix, output, provenance, sdk_loader=None):',
              'def run_session(build, inputs, matrix, output, provenance, policy, sdk_loader=None):\n    c.source_sha(policy)')
    code=once(code,"arm='sdk',\n                      error=error", "arm='sdk', accumulation_policy=policy,\n                      error=error")
    code=once(code,"    parser.add_argument('--arm', choices=('sdk',), required=True)",
              "    parser.add_argument('--arm', choices=('sdk',), required=True)\n    parser.add_argument('--accumulation-policy', type=int, choices=(0, 1), required=True)")
    code=once(code,"result = dict(status='FAIL_CHO105_SELECTIVE_PREFLIGHT_ABI30', runtime_sessions_requested=0)",
              "result = dict(status='FAIL_CHO105_SELECTIVE_PREFLIGHT_ABI30', runtime_sessions_requested=0,\n                  accumulation_policy=args.accumulation_policy)")
    code=once(code,'preflight(args.build, args.admission, args.admission_sha256, args.arm)',
              'preflight(args.build, args.admission, args.admission_sha256, args.arm, args.accumulation_policy)')
    code=once(code,'c.load_inputs(args.fixture)','c.load_inputs(args.fixture, args.accumulation_policy)')
    code=once(code,'run_session(args.build, inputs, matrix, args.output, proof)',
              'run_session(args.build, inputs, matrix, args.output, proof, args.accumulation_policy)')
    ast.parse(code);return code


def main(paths,pins):
    need(all(not (HERE/n).exists() for n in ('driver.py','contract.py','FREEZE.json')),'Fresh source output files')
    cm={k:check_candidate(paths[k],pins[k],k) for k in (0,1)}
    need(cm[0]['sources']==cm[1]['sources'],'Exact same source bytes between policies')
    source={}
    for name,pin in PINS.items():
        raw=(PARENT/name).read_bytes();need(ident(raw)['sha256']==pin,'Pinned portable parent '+name)
        source[name]=(adapt_driver(raw.decode()) if name=='driver.py' else adapt_contract(raw.decode(),pins)).encode()
    for name,raw in source.items():
        with (HERE/name).open('xb') as f:f.write(raw)
    frozen=dict(schema='cho105-abi30-selective-portable-source-freeze-v1',
                parent_portable=PINS,source_candidate_manifest_sha256=pins,
                candidate_paths={k:str(paths[k].resolve()) for k in (0,1)},
                portable={n:ident(v) for n,v in source.items()},
                derive=ident(Path(__file__).read_bytes()),native_execution_performed=False,
                actual_admission_created_by_author=False,requires_external_actual_compile_admission=True,
                d2h_calls=85,raw_widened_u32_words=66080,local_synthetic_tests_pending=True)
    with (HERE/'FREEZE.json').open('x') as f:json.dump(frozen,f,indent=2,allow_nan=False)
    print(json.dumps(frozen,indent=2))


if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in (0,1):
        p.add_argument('--candidate'+str(k),type=Path,required=True)
        p.add_argument('--manifest'+str(k)+'-sha256',required=True)
    args=p.parse_args();main({0:args.candidate0,1:args.candidate1},
                             {0:args.manifest0_sha256,1:args.manifest1_sha256})
