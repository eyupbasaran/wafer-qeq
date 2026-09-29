"""Prepare or launch exactly the matched stock/exporter run-0 pair, no retries."""
import argparse
import base64
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shlex
import subprocess
from probe_vm import HERE, HOST, KEY

SOURCE=HERE.parents[1]/'research_question_20260909/workload_pilot/acquisition_candidates/water3000-c4fe7a5b'
EXPECTED={
 'in.water.qeq':'65f498f8c5f0490bd8f71c221c4a133460da93329f454afef5606ce92673fc87',
 'data.water':'6838a18d795410012ddc4810c4efdf615154de9eff75d807ed481f4a697f7f3f',
 'qeq_ff.water':'526dea2d55d748caed94734139dda66064e194f74f46eee9b0f511eead38b7d1',
 'LICENSE':'be38e38d9482c2beae35408e413045b4363e0e067b0d9f31549047948637a7ed',
}

def make_payload():
    raw={name:(SOURCE/name).read_bytes() for name in EXPECTED}
    for name,sha in EXPECTED.items():
        if hashlib.sha256(raw[name]).hexdigest()!=sha: raise ValueError('Frozen input mismatch: '+name)
    text=raw['in.water.qeq'].decode('utf8').replace('\r\n','\n')
    if text.count('run 20')!=1 or text.count('qeq/reaxff ')!=1: raise ValueError('Unexpected input structure')
    dump=('dump capture all custom 1 state.dump id type x y z q\n'
          'dump_modify capture sort id format line "%d %d %.17g %.17g %.17g %.17g"\n\nrun 0')
    stock=text.replace('run 20',dump)
    exporter=stock.replace('qeq/reaxff ','qeq/reaxff/export ')
    raw['stock.in']=stock.encode()
    raw['exporter.in']=exporter.encode()
    protocol={
      'pinned_lammps_commit':'c4fe7a5bcf91f6b1ee634b1f79c55d671fa0badf',
      'inputs_original_sha256':EXPECTED,
      'shared_changes':['Normalize derived input line endings to LF; preserve original bytes separately',
        'Replace run 20 with run 0; no integrated MD steps',
        'Add identical sorted id/type/x/y/z/q state dump with 17 significant digits'],
      'arm_difference':'Untouched stock binary with qeq/reaxff; pinned exporter binary with qeq/reaxff/export',
      'native_qeq_tolerance':1e-6,'max_iterations':400,'stock_environment_export_variable_absent':True,
      'validation_thresholds':{'source_weighted_residual':'max(1.05 * source_tolerance, 5e-14)',
         'charge_algebra':'5e-12 * max(1,max(abs(q)))','candidate_matrix_max_absolute':2e-12,
         'candidate_positions_and_cell_absolute':2e-12,'stock_exporter_dump':'byte-identical and parsed identical'},
      'restrictions':['No Cerebras compiler/simulator/hardware','No optimization campaign',
        'No retry','No old path modification or cleanup','Single setup frame is not a validated trajectory'],
    }
    return {'protocol':protocol,'files':{name:{'base64':base64.b64encode(data).decode(),
        'sha256':hashlib.sha256(data).hexdigest(),'size':len(data)} for name,data in raw.items()}}

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('mode',choices=['prepare','launch']); args=ap.parse_args()
    payload=make_payload()
    if args.mode=='prepare':
        prepared=HERE/'prepared'; prepared.mkdir()
        for name,meta in payload['files'].items():
            with (prepared/name).open('xb') as f: f.write(base64.b64decode(meta['base64']))
        with (prepared/'protocol.json').open('x',encoding='utf8') as f: json.dump(payload['protocol'],f,indent=2)
        print(json.dumps({'prepared':str(prepared),'files':{k:{p:v for p,v in m.items() if p!='base64'} for k,m in payload['files'].items()}},indent=2))
        return 0
    for name,meta in payload['files'].items():
        if (HERE/'prepared'/name).read_bytes()!=base64.b64decode(meta['base64']):
            raise ValueError('Prepared input changed: '+name)
    script=(HERE/'remote_run.py').read_text(encoding='utf8')
    wire=json.dumps(payload).encode()
    intent={'utc':datetime.now(timezone.utc).isoformat(),'host':HOST,'operation':'matched run-0 pair',
            'remote_namespace':'/home/ubuntu/qeq-water3000-source-20260909-v1',
            'remote_script_sha256':hashlib.sha256(script.encode()).hexdigest(),
            'payload_sha256':hashlib.sha256(wire).hexdigest(),'automatic_retry':False}
    with (HERE/'launch-intent.json').open('x',encoding='utf8') as f: json.dump(intent,f,indent=2)
    cmd=['ssh','-i',str(KEY),'-o','BatchMode=yes','-o','ConnectionAttempts=1','-o','ConnectTimeout=15',
         '-o','StrictHostKeyChecking=yes',HOST,'python3 -B -c '+shlex.quote(script)]
    # A single SSH invocation for this pair. Completed stderr/stdout are preserved verbatim.
    try:
        p=subprocess.run(cmd,input=wire,capture_output=True,timeout=465)
        result={'returncode':p.returncode,'stdout':p.stdout.decode('utf8',errors='replace'),
                'stderr':p.stderr.decode('utf8',errors='replace')}
    except subprocess.TimeoutExpired as e:
        result={'returncode':None,'failure':'transport deadline; no retry',
                'stdout':(e.stdout or b'').decode('utf8',errors='replace'),
                'stderr':(e.stderr or b'').decode('utf8',errors='replace')}
    with (HERE/'launch-capture.json').open('x',encoding='utf8') as f: json.dump(result,f,indent=2)
    print(json.dumps(result,indent=2))
    return 0 if result['returncode']==0 else 1

if __name__=='__main__': raise SystemExit(main())
