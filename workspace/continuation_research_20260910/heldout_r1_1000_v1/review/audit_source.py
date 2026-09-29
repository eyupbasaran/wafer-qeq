"""Independent saved-capture audit. Never launches a source or transport process."""
import argparse
import base64
import hashlib
import json
import math
from pathlib import Path
import re
import stat
import sys
import time

from source_state import evaluate_texts, compare_initial_state, need

HERE = Path(__file__).resolve().parents[1]
BINARY = '/home/ubuntu/waferqeq-tools/lammps-c4fe7a5b/src/lmp_serial'
BINARY_SHA = 'b1f50c8155c4150e7b1292796ae10d9f67ce0c0269df1dbdb540c09eb244319b'
SOURCE_PINS = {
    'in.water.qeq': '65f498f8c5f0490bd8f71c221c4a133460da93329f454afef5606ce92673fc87',
    'data.water': '6838a18d795410012ddc4810c4efdf615154de9eff75d807ed481f4a697f7f3f',
    'qeq_ff.water': '526dea2d55d748caed94734139dda66064e194f74f46eee9b0f511eead38b7d1',
    'LICENSE': 'be38e38d9482c2beae35408e413045b4363e0e067b0d9f31549047948637a7ed',
}
INPUTS = set(SOURCE_PINS) | {'in.pilot'}
REQUIRED = INPUTS | {'protocol.json','intent.json','result.json','stdout.txt','stderr.txt'}
COMPLETE = REQUIRED | {'log.lammps','state.dump','evidence-manifest.json'}
FILE_CAP = 16*1024**2
TOTAL_CAP = 64*1024**2
WIRE_CAP = 90*1024**2
LIMITS = dict(cpu_seconds=600, wall_seconds=660, address_space_bytes=6*1024**3,
              per_file_bytes=FILE_CAP, total_output_bytes=TOTAL_CAP,
              free_disk_floor_bytes=512*1024**2, sample_seconds=0.1,
              cleanup_seconds=10, wire_bytes=WIRE_CAP,
              sampled_limits_are_not_hard_quotas=True)
ENV = dict(PATH='/usr/bin:/bin', HOME='/home/ubuntu', LANG='C', LC_ALL='C', OMP_NUM_THREADS='1')
SCOPE = 'stock-only R1 1000-step fixed snapshot stage; no exporter or candidate solver'
WORK = '/home/ubuntu/qeq-heldout-r1-1000-20260910-v1/run'
PILOT_DUMP_SHA = 'b245f0cc36abe79dd3a59a971de44552bde06e051acb583a9a23c0ce5197ad74'
PILOT_MANIFEST_SHA = '847c30ec83a4c44b6087a9b7c70609434b1df89faf75061c25ed5016c0541ed4'
PILOT_AUDIT_SHA = '7e350fc59b039e1cc6eeb2196df07a57a091ea870a08d5383f64675582d0cb91'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def load_json(data):
    def reject(value):
        raise ValueError('Nonfinite JSON literal: '+value)
    def unique(pairs):
        result = {}
        for key,value in pairs:
            need(key not in result, 'Duplicate JSON key')
            result[key] = value
        return result
    return json.loads(data, parse_constant=reject, object_pairs_hook=unique)


def regular_bytes(path, cap):
    st = path.lstat()
    need(stat.S_ISREG(st.st_mode) and not path.is_symlink(), 'Nonregular evidence: '+str(path))
    need(st.st_size <= cap, 'File size cap: '+str(path))
    data = path.read_bytes()
    need(len(data) == st.st_size, 'File changed during read')
    return data


def scalar(value, name, maximum=None):
    need(type(value) in (float,int) and math.isfinite(value) and value >= 0, 'Invalid '+name)
    if maximum is not None:
        need(value <= maximum, 'Exceeded '+name)
    return value


def decode_entry(meta):
    need(set(meta) == {'size','sha256','base64'}, 'File metadata keys')
    need(type(meta['size']) is int and 0 <= meta['size'] <= FILE_CAP, 'File metadata size')
    need(isinstance(meta['sha256'],str) and re.fullmatch('[0-9a-f]{64}',meta['sha256']), 'File digest syntax')
    data = base64.b64decode(meta['base64'], validate=True)
    need(len(data) == meta['size'] and sha(data) == meta['sha256'], 'File content identity')
    return data


def envelope_files(wire):
    need(len(wire) <= WIRE_CAP, 'Wire size cap')
    obj = load_json(wire)
    need(set(obj) == {'schema','result','manifest','manifest_sha256','files'} and
         obj['schema'] == 'qeq-stock-md-r1-1000-v1', 'Envelope schema')
    manifest, files = obj['manifest'], obj['files']
    need(type(manifest) is dict and type(files) is dict, 'Envelope mappings')
    need(set(files) == set(manifest) | {'evidence-manifest.json'} and
         'evidence-manifest.json' not in manifest, 'Manifest self-exclusion')
    need(REQUIRED <= set(files) <= COMPLETE, 'Evidence file closure')
    decoded = {}
    for name, meta in files.items():
        need(isinstance(name,str) and re.fullmatch('[A-Za-z0-9_.-]+',name) and
             name not in ('.','..'), 'Unsafe file name')
        data = decode_entry(meta)
        if name in manifest:
            need(manifest[name] == dict(size=len(data),sha256=sha(data)), 'Manifest entry mismatch')
        decoded[name] = data
    need(sum(map(len,decoded.values())) <= TOTAL_CAP, 'Total evidence size')
    need(sha(decoded['evidence-manifest.json']) == obj['manifest_sha256'] and
         load_json(decoded['evidence-manifest.json']) == manifest, 'Manifest identity')
    need(load_json(decoded['result.json']) == obj['result'], 'Result envelope identity')
    return obj, decoded


def derived_input(original):
    text = original.decode('utf8').replace('\r\n','\n')
    lines = text.splitlines(keepends=True)
    cadence = [i for i,line in enumerate(lines) if line.split() == ['thermo','10']]
    need(len(cadence)==1,'Source thermo cadence precondition')
    lines[cadence[0]]='thermo 100'+ ('\n' if lines[cadence[0]].endswith('\n') else '')
    indices = [i for i,line in enumerate(lines) if line.split() ==
               ['thermo_style','custom','step','temp','press','density','vol']]
    need(len(indices) == 1 and text.count('run 20') == 1, 'Source derivation precondition')
    index = indices[0]
    ending = '\n' if lines[index].endswith('\n') else ''
    lines[index] = ('thermo_style custom step atoms temp pe ke etotal press density vol\n'
                    'thermo_modify format float %.17g' + ending)
    text = ''.join(lines)
    text = text.replace('run 20', 'dump capture all custom 1000 state.dump id type x y z q vx vy vz\n'
        'dump_modify capture sort id format line "%d %d %.17g %.17g %.17g %.17g %.17g %.17g %.17g"\n'
        'run 1000')
    return text.encode()


def verify_payload(wire, protocol_hash, plan_hash):
    obj = load_json(wire)
    need(set(obj) == {'files','protocol'} and set(obj['files']) == INPUTS, 'Payload closure')
    decoded = {name:decode_entry(meta) for name,meta in obj['files'].items()}
    need(sum(map(len,decoded.values())) <= 2*1024**2, 'Input package size')
    for name, digest in SOURCE_PINS.items():
        need(sha(decoded[name]) == digest, 'Frozen source pin '+name)
    need(decoded['in.pilot'] == derived_input(decoded['in.water.qeq']), 'Derived input changed')
    p = obj['protocol']
    expected = dict(sampling_protocol_sha256=protocol_hash,
        stage_plan_sha256=plan_hash,
        lammps_commit='c4fe7a5bcf91f6b1ee634b1f79c55d671fa0badf',
        scope='R1_1000 stock-only fixed evolved snapshot; no fresh-fix matrix qualification yet',
        seed=4928459,steps=1000,timestep_fs=0.5,dump_steps=[0,1000],thermo_steps=list(range(0,1001,100)),
        binary_path=BINARY,binary_sha256=BINARY_SHA,
        shared_changes=['LF in derived input only; original bytes preserved',
                        'thermo fields/17-digit formatting and two sorted state captures',
                        'thermo cadence10 replaced by100; run20 replaced by1000; chemical/integrator settings unchanged'],
        restrictions=['one stock serial child','no exporter','no compiler or simulator',
                      'no retry','no prior evidence changes or cleanup'], limits=LIMITS)
    need(p == expected, 'Frozen protocol content')
    return p, decoded


def process_receipts(record, intent, capture, payload, source_files):
    identity = dict(scope=SCOPE,namespace=WORK,hostname='ip-172-31-47-234',uid=1000,
        limits=LIMITS,binary_path=BINARY,binary_sha256=BINARY_SHA,payload_sha256=sha(payload),
        command=[BINARY,'-in','in.pilot','-log','log.lammps'],environment=ENV,
        input_identities={name:dict(size=len(data),sha256=sha(data)) for name,data in source_files.items()})
    need(set(intent) == set(identity) | {'utc_started'}, 'Source intent schema')
    for key,value in identity.items():
        need(intent[key] == value and record.get(key) == value, 'Source identity '+key)
    need(record.get('utc_started') == intent['utc_started'], 'Source start identity')
    need(capture.get('ssh_process_count') == 1 and type(capture.get('ssh_process_count')) is int,
         'Sole SSH receipt')
    need(capture.get('known_terminated') is True and not capture.get('failure') and
         capture.get('stream_errors') == [] and not capture.get('retrieval_failure'), 'Complete transport required')
    need(capture.get('transport_limit_seconds') == 720 and
         capture.get('active_wait_seconds') == 712 and
         capture.get('cleanup_reserve_seconds') == 8, 'Transport bound identity')
    scalar(capture.get('elapsed_seconds'), 'transport elapsed', 720)
    need(capture.get('remote_termination_not_inferred_from_transport_failure') is True,
         'Transport interpretation field')
    need(type(record.get('source_process_count')) is int and record['source_process_count'] == 1,
         'Sole source process')
    for name in ('cpu_user_seconds','cpu_system_seconds','elapsed_seconds','peak_output_bytes','min_free_bytes'):
        scalar(record.get(name), name)
    cpu = record['cpu_user_seconds'] + record['cpu_system_seconds']
    passed = (record.get('known_terminated') is True and type(record.get('returncode')) is int and
              record['returncode'] == 0 and record.get('guard_failure') is None and
              record.get('cleanup_errors') == [])
    need(record.get('process_passed') is passed and capture.get('process_passed') is passed,
         'Process disposition consistency')
    need(capture.get('returncode') == (0 if passed else 2), 'Remote exit disposition')
    if passed:
        need(record['elapsed_seconds'] <= 660 and cpu <= 600, 'Source execution bound')
        need(record['peak_output_bytes'] <= TOTAL_CAP-256*1024 and
             record['min_free_bytes'] >= 512*1024**2, 'Sampled source output/disk bound')
    return dict(process_passed=passed, source_cpu_seconds=cpu,
                source_elapsed_seconds=record['elapsed_seconds'],
                sampled_bounds_are_not_peak_or_quota_proofs=True)


def local_launch_intent(launch, seal):
    need(set(launch) == {'utc','host','namespace','one_ssh_process','retry','transport_seconds','seal'} and
         launch['host'] == 'ubuntu@13.48.56.68' and
         launch['namespace'] == WORK and
         launch['one_ssh_process'] is True and launch['retry'] is False and
         launch['transport_seconds'] == 720 and launch['seal'] == seal, 'Launch intent contract')
    return 'posix_path_string'


def remote_protocol_custody(remote_bytes, local_bytes, protocol):
    # Both fresh local and remote writers explicitly select LF newlines.
    expected_linux = (json.dumps(protocol,indent=2,allow_nan=False)+'\n').encode('utf8')
    need(load_json(local_bytes) == protocol and load_json(remote_bytes) == protocol,
         'Parsed protocol custody')
    need(remote_bytes == expected_linux and local_bytes == expected_linux,
         'Exact LF protocol serialization')


def pilot_initial_prefix(root,current_dump):
    pilot=root.parent/'heldout_source_v1'
    receipt=regular_bytes(pilot/'review/actual-pilot-v3/result.json',FILE_CAP)
    need(sha(receipt)==PILOT_AUDIT_SHA,'Pinned accepted pilot audit')
    prior=load_json(receipt)
    need(prior['status']=='PASS_STOCK_MD_PILOT_BASIC_VIABILITY' and
         prior['manifest_sha256']==PILOT_MANIFEST_SHA,'Pilot accepted custody')
    base=pilot/'retrieved/pilot-r1-100'
    manifest=regular_bytes(base/'evidence-manifest.json',FILE_CAP)
    need(sha(manifest)==PILOT_MANIFEST_SHA,'Pilot manifest custody')
    dump=regular_bytes(base/'state.dump',FILE_CAP)
    need(sha(dump)==PILOT_DUMP_SHA and
         load_json(manifest)['state.dump']==dict(size=len(dump),sha256=PILOT_DUMP_SHA),
         'Pilot dump custody')
    comparison=compare_initial_state(current_dump.decode('utf8'),dump.decode('utf8'))
    comparison.update(pilot_dump_sha256=PILOT_DUMP_SHA,pilot_manifest_sha256=PILOT_MANIFEST_SHA,
                      pilot_audit_sha256=PILOT_AUDIT_SHA)
    return comparison


def audit(root, seal_hash):
    seal_bytes = regular_bytes(root/'prepared/seal.json', FILE_CAP)
    need(sha(seal_bytes) == seal_hash, 'Root-bound prepared seal')
    seal = load_json(seal_bytes)
    payload = regular_bytes(root/'prepared/payload.json', 3*1024**2)
    need(seal == dict(payload_sha256=sha(payload),
         remote_script_sha256=sha(regular_bytes(root/'remote_pilot.py',FILE_CAP)),
         launcher_sha256=sha(regular_bytes(root/'launch_pilot.py',FILE_CAP)),
         sampling_protocol_sha256=sha(regular_bytes(root/'SAMPLING_PROTOCOL.md',FILE_CAP)),
         stage_plan_sha256=sha(regular_bytes(root/'PLAN.md',FILE_CAP))), 'Prepared source seal')
    protocol, source_files = verify_payload(payload, seal['sampling_protocol_sha256'],seal['stage_plan_sha256'])
    for name,data in source_files.items():
        need(regular_bytes(root/'prepared'/name,FILE_CAP) == data, 'Prepared readable input '+name)
    prepared_protocol = regular_bytes(root/'prepared/protocol.json',FILE_CAP)
    need(load_json(prepared_protocol) == protocol, 'Prepared readable protocol')
    launch = load_json(regular_bytes(root/'pilot-launch-intent.json',FILE_CAP))
    intent_serialization = local_launch_intent(launch,seal)
    transport = root/'pilot-transport-capture'
    wire = regular_bytes(transport/'stdout.wire.json',WIRE_CAP)
    need(not regular_bytes(transport/'stderr.raw',1024**2).strip(), 'Transport stderr requires review')
    capture = load_json(regular_bytes(transport/'capture.json',FILE_CAP))
    obj, files = envelope_files(wire)
    retrieved = root/'retrieved/run'
    need(retrieved.is_dir() and not retrieved.is_symlink(), 'Retrieved directory identity')
    need({p.name for p in retrieved.iterdir()} == set(files), 'Retrieved exact closure')
    for name,data in files.items():
        need(regular_bytes(retrieved/name,FILE_CAP) == data, 'Retrieved wire mismatch '+name)
    need(capture.get('retrieved_files') == len(files) and
         capture.get('retrieved_bytes') == sum(map(len,files.values())), 'Retrieval counts')
    for name,data in source_files.items():
        need(files[name] == data, 'Remote input custody '+name)
    remote_protocol_custody(files['protocol.json'],prepared_protocol,protocol)
    record = obj['result']
    receipt = process_receipts(record,load_json(files['intent.json']),capture,payload,source_files)
    result = dict(schema='independent-stock-md-r1-1000-audit-v1',
        status='FAIL_STOCK_PROCESS' if not receipt['process_passed'] else 'PENDING_STATE_CONTENT',
        custody_passed=True,seal_sha256=seal_hash,seal=seal,
        local_launch_namespace_serialization=intent_serialization,
        wire_sha256=sha(wire),manifest_sha256=obj['manifest_sha256'],
        retrieved_files=len(files),retrieved_bytes=sum(map(len,files.values())),
        process=record,transport=capture,receipt=receipt,
        scope='R1_1000 evolved stock geometry; one of six fixed snapshots, matrix qualification still pending',
        independent_trajectories=0,new_source_evaluations=0,
        source_QEq_operator_qualified=False,equilibration_qualified=False,
        candidate_solver_evaluated=False)
    if receipt['process_passed']:
        need(set(files) == COMPLETE, 'Successful source full evidence closure')
        state = evaluate_texts(*(files[name].decode('utf8') for name in
            ('data.water','state.dump','log.lammps','stdout.txt','stderr.txt')))
        initial_prefix=pilot_initial_prefix(root,files['state.dump'])
        result.update(status='PASS_STOCK_MD_R1_1000_BASIC_VIABILITY',state=state,
                      initial_pilot_prefix=initial_prefix)
    return result


def main():
    start = time.perf_counter()
    ap = argparse.ArgumentParser()
    ap.add_argument('--root',type=Path,default=HERE)
    ap.add_argument('--seal-sha256',required=True)
    ap.add_argument('--output',type=Path,required=True)
    args = ap.parse_args()
    need(re.fullmatch('[0-9a-f]{64}',args.seal_sha256), 'Seal digest syntax')
    args.output.mkdir(parents=False,exist_ok=False)
    try:
        result = audit(args.root,args.seal_sha256)
    except Exception as exc:
        result = dict(status='FAIL_INDEPENDENT_AUDIT',error=repr(exc),
                      actual_source_runs=0,actual_transport_runs=0)
    result.update(auditor_sha256=sha(Path(__file__).read_bytes()),
        state_parser_sha256=sha((Path(__file__).parent/'source_state.py').read_bytes()),
        python=sys.version,active_wall_seconds=time.perf_counter()-start,
        process_cpu_seconds_before_terminal_write=time.process_time())
    with (args.output/'result.json').open('x',encoding='utf8') as f:
        json.dump(result,f,indent=2,allow_nan=False); f.write('\n')
    print(json.dumps({k:result[k] for k in ('status','active_wall_seconds','process_cpu_seconds_before_terminal_write')}))
    return 0 if result['status'] == 'PASS_STOCK_MD_R1_1000_BASIC_VIABILITY' else 2


if __name__ == '__main__':
    raise SystemExit(main())
