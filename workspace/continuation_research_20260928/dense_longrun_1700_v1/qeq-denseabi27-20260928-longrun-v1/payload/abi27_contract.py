"""Read-only ABI27 package/session glue. No launch, prepare, SDK or solver API.

Inputs are externally authenticated bytes and explicit read-only blob callbacks.
This module does not generate a trust document or grant runtime authorization.
It validates custody metadata, not NPZ numerical values. The frozen raw auditor
must independently decode every transfer and evaluate the terminal endpoint.
"""
import hashlib
import json
import math
from pathlib import PurePosixPath
import re

ASSEMBLER_SHA = '44f05a75b9e933dbdaeb5845e85d534c372f327ab282456e626abddbe8df2bbf'
SOURCE_SHA = '885fe7371ac39b627291964b5394a04ba851fc425fe98e7e962b6c5e39b1e609'
FIXTURE_SHA = '412e64fd6b71437bb7fbcd1205b88e5b648881b427cc0bf5e7ebb59c952f430d'
INPUT_SHA = 'd292c85633b69cad6bde9135f4ad0cd8f391fe95896adba9fc10b16fca11d38a'
INIT_SHA = 'a5dcd623cff8c0e24969ea3aac0018ee5eb82a41ce7d8e3ad39f377c5d72da8b'
RECEIPT_SHA = '02960bda7f5b4b86fabb5898da66182d686a88443fe860bc96def394a616074b'
ACK_SHA = '2a04a2cdf842db32a1e4c22302f7c65c15238268444a77a1121ad88c11636675'
STATIC_SHA = '11e8fe754d99d9d643c7102e18a528019f226e9dcc01a626db76a43cb4cb8d86'
FREEZE_SHA = 'f1e68d7e7612e6b619e6f60d111fcb4e87cd9322810c7b7688142c7585ae7c65'
PRODUCER_SHA = {
    'contract': 'f5aba2116596a62ee894c361046ca4ecfd91ea0dbac358a503d1d99c85ce38b6',
    'driver': 'a9815d1d09a761d5224d9b60f1e805085d20b55cb757d43cf61f11de9e61c67a',
    'endpoint': '4c4f9973723de37364b630cfbc4f2277c0ee2ee5d549ecae75bdc93d702c9e13',
    'raw_auditor': '254f3eb2bb497b8d3ef2c907241f32e8e7af6471ee575e2f55d2b762d6234e76',
    'static_checker': '201cb956d6a40ed8c325d22fdb0f445846322b444e6fd5356f17c933d1f0663b',
    'initializer_checker': '44dd2082f4fea8ddc1fa91677bf5d6c14c6a61218f6921a97021ec3d455e71c8',
    'elf_parser': '6469be27235e969c7ee21443a29dcc7d7c7d7d2ceaec4bea5a7c10f675dcc26d',
    'memory_checker': '49df3b3eaf1e47b7933bd6ad32165ce3614421e932f6b7c0f27b308e6accfa21',
    'control': '0e6f1dc2579953200d6d3786215b8f554e5670d703af260aa22c0fb347fcb6c0',
    'ack': '2ae0ce36aeba73a26b9c21173343b39e7c55da9a5782ebfdefff4c3f9268ffc2',
    'remote_compile': 'c23a577ad702e1fe783ac156cb1a1d9f2fa46842308d60a994aa384161844386',
    'bootstrap': '3f8bcc8b9627eab2575bad711a46e8b6e7c649bee59d3dfbb6bd4cfad417d246',
    'derive': '8a9b8d44906985a7816783d682d91fea84099e5418a88c6ecf24a08129015aae',
    'prepare_inputs': 'ab5460fcacff2dd82b9faf49d90cf5a68b810d67fc507c596cedd5c43f281caa',
    'prepare_runtime': 'a7d1e076c2f45a582968fe254ca71018a1fd1506ba88cf9cbfc9e1107b213ace',
}
EVIDENCE_NAMES = set('''compile-receipt.json compile-preparation.json compile-retrieval.json
ack-result.json ack-intent.json ack-remote-source.py ack-stdout.txt ack-stderr.txt ack-transport-result.json
static-audit.json static-csr-replay.json static-memory-replay.json static-load-headroom-replay.json
compile-operation.json compile-process.json rpc-export-proof.json actual-rpc.json'''.split())
ADMISSION_KEYS = set('''schema status arm ABI arithmetic_policy source_manifest_sha256 fixture_manifest_sha256
initializer_archive_sha256 cold_input_sha256 stored_compute_images stored_auxiliary_images initialized_matrix_objects
initialized_bytes_checked all_initializers_verified compile_ack_verified rpc_exports_verified compile_receipt_sha256
compile_ack_sha256 static_audit_sha256 compile_job compile_namespace max_low_memory_end max_low_load_end source_file_count
build_file_count build_inventory source_inventory evidence_files producer_identities assembler readback_protocol
full_runtime_CSR_persistence_verified full_runtime_metadata_persistence_verified unread_static_tail_bytes_observed
runtime_sessions_requested runtime_admitted runtime_placement_verified dynamic_stack_safety_proven
compiled_scalar_arithmetic_qualified numerical_acceptance performance_claimed actual_ELF_dynamic_symbol_addresses_replayed
future_runtime_authorization_required'''.split())
PROTOCOL = 'abi27_fixed_static_prefixes_full_dynamic'
COMMON = {'pilot_input_bits': (6, 'u4'), 'pilot_status': (24, 'u4'), 'pilot_vectors': (12, 'u4'),
    'pilot_snapshots': (12, 'u4'), 'pilot_scalars': (12, 'u4'), 'input_bits': (3, 'u4'),
    'output_bits': (3, 'u4'), 'run_config': (2, 'u4'), 'status': (40, 'u4'), 'lifecycle': (4, 'u4'),
    'precheck_result': (4, 'u4'), 'ready_result': (4, 'u4'), 'done_result': (4, 'u4'),
    'pilot_time': (6, 'u2'), 'time_words': (30, 'u2'), 'root_time': (6, 'u2')}
MATRIX = {'csr_values': (16, 'u4'), 'csr_columns': (16, 'u2'), 'csr_rowptr': (4, 'u4'), 'owner_tag': (1, 'u4')}


def need(value, message):
    if not value:
        raise ValueError(message)


def identity(raw):
    need(type(raw) is bytes and len(raw) <= 256*1024**2, 'Bounded bytes')
    return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def closed_json(raw):
    def pairs(items):
        out = {}
        for key, value in items:
            need(key not in out, 'Duplicate JSON key'); out[key] = value
        return out
    def bad(value):
        raise ValueError('Nonfinite JSON '+value)
    identity(raw)
    return json.loads(raw, object_pairs_hook=pairs, parse_constant=bad)


def pin(value):
    need(type(value) is dict and set(value) == {'bytes', 'sha256'}, 'Closed file identity')
    need(type(value['bytes']) is int and 0 <= value['bytes'] <= 256*1024**2, 'Typed bounded byte count')
    need(type(value['sha256']) is str and re.fullmatch('[0-9a-f]{64}', value['sha256']), 'SHA256')
    return value


def safe(name):
    need(type(name) is str, 'String path')
    p = PurePosixPath(name)
    need(name and name != '.' and not p.is_absolute() and '..' not in p.parts and ':' not in name
         and '\\' not in name and p.as_posix() == name, 'Canonical relative path')
    return name


def inventory(value, count=None):
    need(type(value) is dict and (count is None or len(value) == count), 'Exact inventory count')
    for name, value_pin in value.items():
        safe(name); pin(value_pin)
    return value


def integer(value, expected, label):
    need(type(value) is int and value == expected, 'Typed integer '+label)


def finite(value):
    need(type(value) in (int, float) and math.isfinite(value) and value >= 0, 'Finite nonnegative duration')


def same_json(left, right):
    """JSON equality preserving bool/int/float distinctions in nested evidence."""
    return json.dumps(left, sort_keys=True, allow_nan=False) == json.dumps(right, sort_keys=True, allow_nan=False)


def trust_document(raw, expected_sha256):
    """The expected SHA must come from root's separate, reviewed local freeze."""
    need(identity(raw)['sha256'] == expected_sha256, 'Externally authenticated trust document')
    t = closed_json(raw)
    need(set(t) == {'schema', 'ABI', 'arm', 'admission', 'assembler', 'source_manifest',
                   'portable_freeze', 'producer_identities'}, 'Closed prospective trust document')
    need(t['schema'] == 'dense-abi27-provenance-binding-v1' and t['arm'] == 'dense', 'Dense provenance kind')
    integer(t['ABI'], 27, 'trust ABI')
    for name in ('admission', 'assembler', 'source_manifest', 'portable_freeze'):
        pin(t[name])
    need(t['assembler']['sha256'] == ASSEMBLER_SHA and t['source_manifest']['sha256'] == SOURCE_SHA
         and t['portable_freeze']['sha256'] == FREEZE_SHA, 'Fixed trusted producer/source/freeze')
    need(set(t['producer_identities']) == set(PRODUCER_SHA), 'Closed producer census')
    for name, sha in PRODUCER_SHA.items():
        need(pin(t['producer_identities'][name])['sha256'] == sha, 'Fixed producer '+name)
    return t


def admission(raw, trust):
    need(identity(raw) == trust['admission'], 'Exact externally pinned actual admission')
    a = closed_json(raw)
    need(type(a) is dict and set(a) == ADMISSION_KEYS, 'Closed actual admission')
    need(a['schema'] == 'geometric-resident-qeq-compile-admission-v1' and a['arm'] == 'dense'
         and a['status'] == 'PASS_ACTUAL_COMPILE_ADMISSION' and a['arithmetic_policy'] == 'all-neumaier', 'ABI27 admission')
    for key, value in dict(ABI=27, stored_compute_images=1000, stored_auxiliary_images=14,
        initialized_matrix_objects=4000, initialized_bytes_checked=7982000, max_low_memory_end=46000,
        max_low_load_end=46000, source_file_count=1004, build_file_count=1018, runtime_sessions_requested=0).items():
        integer(a[key], value, key)
    for key, value in dict(source_manifest_sha256=SOURCE_SHA, fixture_manifest_sha256=FIXTURE_SHA,
        initializer_archive_sha256=INIT_SHA, cold_input_sha256=INPUT_SHA, compile_receipt_sha256=RECEIPT_SHA,
        compile_ack_sha256=ACK_SHA, static_audit_sha256=STATIC_SHA).items():
        need(a[key] == value, 'Exact admission '+key)
    need(a['compile_job'] == 'qeq-operator3000-dense-compile-v4-20260926' and
         a['compile_namespace'] == '/home/ubuntu/qeq-operator3000-20260926-dense-compile-v4', 'Historical compile only')
    for key in ('all_initializers_verified', 'compile_ack_verified', 'rpc_exports_verified', 'future_runtime_authorization_required'):
        need(a[key] is True, 'Required proof/limit '+key)
    for key in ('full_runtime_CSR_persistence_verified', 'full_runtime_metadata_persistence_verified',
        'unread_static_tail_bytes_observed', 'runtime_admitted', 'runtime_placement_verified',
        'dynamic_stack_safety_proven', 'compiled_scalar_arithmetic_qualified', 'numerical_acceptance',
        'performance_claimed', 'actual_ELF_dynamic_symbol_addresses_replayed'):
        need(a[key] is False, 'Unproved scope remains false '+key)
    need(a['readback_protocol'] == PROTOCOL and a['assembler'] == trust['assembler'] and
         a['producer_identities'] == trust['producer_identities'], 'Actual producer joins')
    inventory(a['source_inventory'], 1004); inventory(a['build_inventory'], 1018)
    inventory(a['evidence_files'], 17)
    need(set(a['evidence_files']) == EVIDENCE_NAMES, 'Exact evidence names')
    for name, sha in (('compile-receipt.json', RECEIPT_SHA), ('ack-result.json', ACK_SHA), ('static-audit.json', STATIC_SHA)):
        need(a['evidence_files'][name]['sha256'] == sha, 'Actual receipt/ACK/static evidence pin')
    return a


def verify_package(names, read_blob, trust_raw, trust_sha256, producer_names, read_producer):
    """Read existing blobs only; caller must reject filesystem links and file races.

    This fixed scientific payload deliberately contains no transport/supervisor.
    Future outer tooling requires its own reviewed closed envelope around it.
    """
    t = trust_document(trust_raw, trust_sha256)
    producers = dict(t['producer_identities'], assembler=t['assembler'], portable_freeze=t['portable_freeze'])
    need(set(producer_names) == set(producers), 'Closed local producer source census')
    for name, expected in producers.items():
        need(identity(read_producer(name)) == expected, 'Authenticated local producer '+name)
    a = admission(read_blob('admission/admission.json'), t)
    expected = {'admission/admission.json': t['admission'], 'candidate-manifest.json': t['source_manifest'],
        'portable/FREEZE.json': t['portable_freeze'], 'portable/driver.py': t['producer_identities']['driver'],
        'portable/contract.py': t['producer_identities']['contract']}
    for prefix, data in (('source/', a['source_inventory']), ('build/', a['build_inventory']), ('admission/', a['evidence_files'])):
        expected.update({prefix+name: value for name, value in data.items()})
    fixtures = {'manifest.json': FIXTURE_SHA, 'inputs.npz': INPUT_SHA, 'initialization.npz': INIT_SHA}
    for name, sha in fixtures.items():
        expected['fixture/'+name] = identity(read_blob('fixture/'+name))
        need(expected['fixture/'+name]['sha256'] == sha, 'Exact input-only fixture '+name)
    need(len(names) == len(set(names)) and set(names) == set(expected), 'Closed payload, no oracle/reference/solution extras')
    for name, expected_pin in expected.items():
        safe(name); need(identity(read_blob(name)) == expected_pin, 'Actual payload bytes '+name)
    candidate = closed_json(read_blob('candidate-manifest.json'))
    need(candidate['sources'] == a['source_inventory'] and candidate['arm'] == 'dense'
         and candidate['cold_start'] is True, 'Source manifest/build admission join')
    freeze = closed_json(read_blob('portable/FREEZE.json'))
    need(freeze == {n+'.py': t['producer_identities'][n] for n in ('driver', 'contract')}, 'Portable freeze join')
    return dict(status='PASS_ABI27_SCIENTIFIC_PAYLOAD_BYTES_ONLY', files=len(expected),
        admission=t['admission'], source_manifest=t['source_manifest'], runtime_authorized=False,
        runtime_launched=False, native_execution_proven=False, full_solver_qualified=False)


def read_plan():
    rows = []
    def add(stage, name, extent, kind):
        rows.append(dict(key=stage+'_'+name, symbol=name, extent=extent, kind=kind, x=0, y=0, width=40, height=25))
    for name in ('status', 'lifecycle', 'pilot_status'):
        add('initial', name, *COMMON[name])
    for name, spec in MATRIX.items(): add('initial', name, *spec)
    add('prepared', 'pilot_input_bits', *COMMON['pilot_input_bits'])
    for name, spec in {**COMMON, **MATRIX}.items(): add('final', name, *spec)
    return rows


def verify_session(names, read_blob, admission_raw, trust_raw, trust_sha256):
    """Validate returned bytes/lifecycle, never decode or accept numerical values."""
    t = trust_document(trust_raw, trust_sha256); a = admission(admission_raw, t)
    result_raw, meta_raw = read_blob('result.json'), read_blob('capture.json')
    r, m = closed_json(result_raw), closed_json(meta_raw)
    expected_keys = set('''status arm error stop_error sdk_stop_returned readback_complete counters input_h2d_only
compiler_invocations expected_output_h2d matrix_h2d automatic_retry capture provenance host_seconds external_native_custody_required
independent_terminal_numerical_clock_audit_required native_execution_proven performance_claimed full_solver_qualified H_applications_cap
readback_protocol full_runtime_CSR_persistence_verified full_runtime_metadata_persistence_verified unread_static_tail_bytes_observed'''.split())
    need(set(r) == expected_keys and r['status'] == 'PASS_RESIDENT_READBACK_ABI27_ONLY' and r['arm'] == 'dense', 'Exact successful readback grammar')
    need(r['error'] is None and r['stop_error'] is None and same_json(r['provenance'], a), 'Clean session/exact admission')
    for name in ('sdk_stop_returned', 'readback_complete', 'input_h2d_only', 'external_native_custody_required', 'independent_terminal_numerical_clock_audit_required'):
        need(r[name] is True, 'True session field '+name)
    for name in ('automatic_retry', 'native_execution_proven', 'performance_claimed', 'full_solver_qualified',
                 'full_runtime_CSR_persistence_verified', 'full_runtime_metadata_persistence_verified', 'unread_static_tail_bytes_observed'):
        need(r[name] is False, 'Preserved session limit '+name)
    for name in ('compiler_invocations', 'expected_output_h2d', 'matrix_h2d'): integer(r[name], 0, name)
    integer(r['H_applications_cap'], 400, 'H cap'); finite(r['host_seconds'])
    need(r['readback_protocol'] == PROTOCOL, 'Prefix-only readback protocol')
    counts = dict(constructors=1, loads=1, runs=1, h2d=1, launches=1, d2h=28, stops=1)
    need(set(r['counters']) == set(counts), 'Closed SDK counters')
    for name, value in counts.items(): integer(r['counters'][name], value, name)
    need(set(m) == {'result','records','operations','events','read_plan','wire_order'} and same_json(m['result'], r), 'Exact metadata/result join')
    rows = read_plan()
    need(m['read_plan'] == rows and len(m['records']) == 28, 'Exact 28-read source plan')
    for actual, expected in zip(m['read_plan'], rows):
        need(all(type(actual[k]) is type(v) for k,v in expected.items()), 'Typed source read plan')
    need(m['wire_order'] == 'COL_MAJOR; reshape(height,width,extent) order F; preserve full raw u32 wire for u16 reads', 'Raw upper bits preserved, not required zero')
    need(set(r['capture']) == {'path','bytes','sha256'} and r['capture']['path'] == 'capture.npz', 'Closed aggregate path')
    need(identity(read_blob('capture.npz')) == pin({k:r['capture'][k] for k in ('bytes','sha256')}), 'Actual aggregate bytes')
    expected_names = {'result.json','capture.json','capture.npz'}
    for row, record in zip(rows, m['records']):
        need(set(record) == set(row)|{'path','complete','bytes','sha256'} and
             all(type(record[k]) is type(v) and record[k] == v for k,v in row.items()) and record['complete'] is True, 'Typed complete raw record')
        name = 'raw/'+row['key']+'.npz'; need(record['path'] == name, 'Exact raw transfer path')
        expected_names.add(name)
        need(identity(read_blob(name)) == pin({k:record[k] for k in ('bytes','sha256')}), 'Actual full raw archive bytes')
    need(len(names) == len(set(names)) and set(names) == expected_names, 'Closed returned session tree')
    expected_ops = [('constructor',None),('load',None),('run',None)]
    expected_ops += [('d2h',row) for row in rows[:7]]
    expected_ops += [('h2d',None),('d2h',rows[7]),('launch',None)]
    expected_ops += [('d2h',row) for row in rows[8:]] + [('stop',None)]
    need(len(m['operations']) == len(expected_ops), 'Single-session operation count')
    for op, (name,row) in zip(m['operations'], expected_ops):
        required = dict(operation=name, complete=True)
        if row: required.update(row)
        if name == 'h2d': required.update(symbol='pilot_input_bits',extent=6)
        if name == 'launch': required.update(symbol='start')
        need(set(op) == set(required)|{'host_seconds'} and all(type(op[k]) is type(v) and op[k] == v for k,v in required.items()), 'Exact operation order/arguments')
        finite(op['host_seconds'])
    need(len(m['events']) == 2*len(expected_ops), 'Complete begin/end event census')
    previous = -1
    for i, event in enumerate(m['events']):
        op = m['operations'][i//2]
        need(set(event) == {'stage','operation','key','symbol','utc','host_elapsed_seconds'} and
             event['stage'] == ('begin' if i%2 == 0 else 'end') and event['operation'] == op['operation'] and
             event['key'] == op.get('key') and event['symbol'] == op.get('symbol') and type(event['utc']) is str and event['utc'], 'Ordered operation event')
        finite(event['host_elapsed_seconds']); need(event['host_elapsed_seconds'] >= previous, 'Monotonic event durations')
        previous = event['host_elapsed_seconds']
    return dict(status='PASS_ABI27_RETURNED_SESSION_CUSTODY_METADATA_ONLY', session_result=identity(result_raw),
        session_metadata=identity(meta_raw), admission=t['admission'], recorded_provenance=a, d2h=28,
        raw_archives_hashed=True, raw_values_decoded_here=False, numerical_acceptance=False,
        native_execution_proven=False, full_solver_qualified=False, actual_outer_custody_required=True)


def classify_audit(raw, externally_pinned_audit_sha256, session):
    """Join an existing frozen-auditor output; do not invoke or authenticate its process.

    The future root release must separately prove the audit process/producer,
    actual remote receipt/ACK/fatal/process/boot/deadline custody. Even reason 1
    returns a pending-custody classification, never full native qualification.
    """
    need(identity(raw)['sha256'] == externally_pinned_audit_sha256, 'Externally pinned audit output')
    a = closed_json(raw)
    need(session['status'] == 'PASS_ABI27_RETURNED_SESSION_CUSTODY_METADATA_ONLY' and
         a['status'] == 'PASS_LOCAL_RAW_ABI27_AUDIT_PENDING_NATIVE_CUSTODY' and a['arm'] == 'dense', 'ABI27 raw audit grammar')
    need(same_json(a['session_result'], session['session_result']) and same_json(a['session_metadata'], session['session_metadata']) and
         same_json(a['recorded_provenance'], session['recorded_provenance']), 'Actual saved session/audit join')
    for name in ('actual_compile_admission_verified_here','actual_source_ELF_binding_verified_here','native_execution_proven','full_solver_qualified','publication_claim'):
        need(a[name] is False, 'Inherited audit limit '+name)
    need(a['external_receipt_ACK_fatal_and_process_custody_required'] is True, 'Outer custody remains mandatory')
    n = a['numerical']; reason = n['terminal']['reason']
    need(type(reason) is int and reason in (1,2,3,4) and n['audit_schema'] == 'geometric-resident-ABI27-endpoint-v1'
         and n['arm'] == 'dense' and n['native_execution_proven'] is False and n['full_solver_qualified'] is False, 'Source-specific numerical outcome')
    passed = n.get('online_and_independent_endpoint_pass') is True
    if reason == 3:
        need(n['status'] == 'AUDITED_REPORTED_ERROR_OUTCOME' and n['endpoint_acceptance_evaluated'] is False and not passed, 'Preserved reported error')
    else:
        need(n['endpoint_acceptance_evaluated'] is True and n['thresholds'] == dict(online_residual=5e-7,
            offline_residual=1e-6,charge_max_abs=1e-6,scaled_neutrality=2**-24), 'Unchanged endpoint gates')
        need(type(n['online_and_independent_endpoint_pass']) is bool and n['final_Hq_exact_replay_from_actual_q'] is True
             and n['intermediate_H_products_replayed'] is False, 'ABI27 exact endpoints, no trajectory claim')
        if reason in (2,4):
            need(not passed and n['completed_scientific_nonacceptance'] is True and n['status'] ==
                 {2:'AUDITED_ITERATION_CAP_OUTCOME',4:'AUDITED_ZERO_RHS_CHECKPOINT_FAILURE'}[reason], 'Cap/zero failure is nonacceptance')
        else:
            need(n['status'] == ('PASS_SOURCE_LEVEL_ONLINE_AND_ENDPOINT' if passed else 'FAIL_INDEPENDENT_ENDPOINT_GATES'), 'Reason-1 independent gate outcome')
    return dict(status='NUMERICALLY_ACCEPTED_PENDING_OUTER_CUSTODY' if passed else 'AUDITED_NUMERICAL_NONACCEPTANCE',
        reason=reason, numerical_endpoint_pass=passed, raw_audit=identity(raw), native_execution_proven=False,
        full_solver_qualified=False, performance_claimed=False, publication_claim=False,
        audit_process_and_outer_custody_still_required=True)
