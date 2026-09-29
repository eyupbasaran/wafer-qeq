"""Local ABI27 historical-compile admission; no network/SDK/compiler/solver.

verify() is read-only and returns an in-memory document. Only publish() writes,
exclusively to a fresh direct child of this tool folder. A compile admission is
not runtime authorization, loaded placement, liveness or numerical acceptance.
"""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path, PurePosixPath
import re
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OLD = ROOT/'continuation_research_20260926'
INTEGRATION = OLD/'resident_integration_v1'
COMPILE = INTEGRATION/'dense_compile_v1'
CANDIDATE = INTEGRATION/'candidate-v2/dense'
RETURNED = COMPILE/'retrieval-v1/retrieved'
PORTABLE = INTEGRATION/'portable-v1'
STATIC = OLD/'resident_compile_static_audit_v1/result-v1/result.json'
BASE = OLD/'experiment_control_v2'
JOB = 'qeq-operator3000-dense-compile-v4-20260926'
NAMESPACE = '/home/ubuntu/qeq-operator3000-20260926-dense-compile-v4'
RECEIPT_SHA = '02960bda7f5b4b86fabb5898da66182d686a88443fe860bc96def394a616074b'
MANIFEST_SHA = '885fe7371ac39b627291964b5394a04ba851fc425fe98e7e962b6c5e39b1e609'
STATIC_SHA = '11e8fe754d99d9d643c7102e18a528019f226e9dcc01a626db76a43cb4cb8d86'
ACK_SHA = '2a04a2cdf842db32a1e4c22302f7c65c15238268444a77a1121ad88c11636675'
INPUT_SHA = 'd292c85633b69cad6bde9135f4ad0cd8f391fe95896adba9fc10b16fca11d38a'
FIXTURE_SHA = '412e64fd6b71437bb7fbcd1205b88e5b648881b427cc0bf5e7ebb59c952f430d'
INIT_SHA = 'a5dcd623cff8c0e24969ea3aac0018ee5eb82a41ce7d8e3ad39f377c5d72da8b'
PLAN_SHA = '944a3f6cb459473d1676c99eadf22b5961fb94ea6e78aa7fd9545f5bf317b8d2'
PINS = {
    'control': (BASE/'control.py', '0e6f1dc2579953200d6d3786215b8f554e5670d703af260aa22c0fb347fcb6c0'),
    'ack': (BASE/'acknowledge.py', '2ae0ce36aeba73a26b9c21173343b39e7c55da9a5782ebfdefff4c3f9268ffc2'),
    'remote_compile': (BASE/'remote_compile.py', 'c23a577ad702e1fe783ac156cb1a1d9f2fa46842308d60a994aa384161844386'),
    'bootstrap': (BASE/'bootstrap.py', '3f8bcc8b9627eab2575bad711a46e8b6e7c649bee59d3dfbb6bd4cfad417d246'),
    'derive': (INTEGRATION/'derive.py', '8a9b8d44906985a7816783d682d91fea84099e5418a88c6ecf24a08129015aae'),
    'prepare_inputs': (INTEGRATION/'prepare_inputs.py', 'ab5460fcacff2dd82b9faf49d90cf5a68b810d67fc507c596cedd5c43f281caa'),
    'prepare_runtime': (INTEGRATION/'prepare_runtime.py', 'a7d1e076c2f45a582968fe254ca71018a1fd1506ba88cf9cbfc9e1107b213ace'),
    'static_checker': (OLD/'resident_compile_static_audit_v1/audit.py', '201cb956d6a40ed8c325d22fdb0f445846322b444e6fd5356f17c933d1f0663b'),
    'initializer_checker': (OLD/'operator_source_v1/elf_audit_v1/audit.py', '44dd2082f4fea8ddc1fa91677bf5d6c14c6a61218f6921a97021ec3d455e71c8'),
    'elf_parser': (ROOT/'continuation_research_20260923/row_owned_1d_baseline_v1/concurrent_halo_initializer_replay_v1/elf_metadata.py', '6469be27235e969c7ee21443a29dcc7d7c7d7d2ceaec4bea5a7c10f675dcc26d'),
    'memory_checker': (ROOT/'continuation_research_20260923/compensated_arithmetic_probe_v1/attempt-v1/retrieved/elf_gate.py', '49df3b3eaf1e47b7933bd6ad32165ce3614421e932f6b7c0f27b308e6accfa21'),
    'contract': (PORTABLE/'contract.py', 'f5aba2116596a62ee894c361046ca4ecfd91ea0dbac358a503d1d99c85ce38b6'),
    'driver': (PORTABLE/'driver.py', 'a9815d1d09a761d5224d9b60f1e805085d20b55cb757d43cf61f11de9e61c67a'),
    'endpoint': (INTEGRATION/'endpoint_audit.py', '4c4f9973723de37364b630cfbc4f2277c0ee2ee5d549ecae75bdc93d702c9e13'),
    'raw_auditor': (INTEGRATION/'raw_audit.py', '254f3eb2bb497b8d3ef2c907241f32e8e7af6471ee575e2f55d2b762d6234e76'),
}
ACK_CAPTURE_PINS = {
    'result.json': ACK_SHA,
    'intent.json': 'cf72fa5f447fc7c72a27577e73a36533330ad0375db4772cdb95422222b63060',
    'remote-source.py': '0c3677df402e038bece2f012c759d5e6b3e76876154847d8571eaef992f2fc3d',
    'stdout.txt': 'ebba2475844856cac01b25d3798356f2af04142a8d74dcfca8d6d750372c75e7',
    'stderr.txt': hashlib.sha256(b'').hexdigest(),
    'transport-result.json': '4a61ec7d128dde9b23ae14439079506f106b2613d39373558abbe6c98fb54eb2',
}
EVIDENCE_NAMES = {
    'compile-receipt.json','compile-preparation.json','compile-retrieval.json',
    'ack-result.json','ack-intent.json','ack-remote-source.py','ack-stdout.txt','ack-stderr.txt','ack-transport-result.json',
    'static-audit.json','static-csr-replay.json','static-memory-replay.json','static-load-headroom-replay.json',
    'compile-operation.json','compile-process.json','rpc-export-proof.json','actual-rpc.json',
}
ADMISSION_KEYS = set('''schema status arm ABI arithmetic_policy source_manifest_sha256 fixture_manifest_sha256
initializer_archive_sha256 cold_input_sha256 stored_compute_images stored_auxiliary_images initialized_matrix_objects
initialized_bytes_checked all_initializers_verified compile_ack_verified rpc_exports_verified compile_receipt_sha256
compile_ack_sha256 static_audit_sha256 compile_job compile_namespace max_low_memory_end max_low_load_end source_file_count
build_file_count build_inventory source_inventory evidence_files producer_identities assembler readback_protocol
full_runtime_CSR_persistence_verified full_runtime_metadata_persistence_verified unread_static_tail_bytes_observed
runtime_sessions_requested runtime_admitted runtime_placement_verified dynamic_stack_safety_proven
compiled_scalar_arithmetic_qualified numerical_acceptance performance_claimed actual_ELF_dynamic_symbol_addresses_replayed
future_runtime_authorization_required'''.split())


def need(ok, label):
    if not ok:
        raise ValueError(label)


def identity(data):
    return dict(bytes=len(data), sha256=hashlib.sha256(data).hexdigest())


def raw(path):
    path = Path(path)
    need(path.is_file() and not path.is_symlink(), 'Regular evidence file '+str(path))
    before = path.stat()
    need(before.st_size <= 256*1024**2, 'Bounded evidence file')
    data = path.read_bytes(); after = path.stat()
    need((before.st_size, before.st_mtime_ns) == (after.st_size, after.st_mtime_ns)
         and len(data) == before.st_size, 'Stable evidence file')
    return data


def closed_json(data):
    def pairs(items):
        out = {}
        for key, value in items:
            need(key not in out, 'Duplicate JSON key')
            out[key] = value
        return out
    def bad_constant(value):
        raise ValueError('Nonfinite JSON constant '+value)
    return json.loads(data, object_pairs_hook=pairs, parse_constant=bad_constant)


def safe(name):
    need(type(name) is str, 'String relative path')
    p = PurePosixPath(name)
    need(name and name != '.' and not p.is_absolute() and '..' not in p.parts
         and '\\' not in name and ':' not in name and p.as_posix() == name, 'Canonical relative path')
    return name


def pinned(path, pin):
    data = raw(path)
    need(identity(data)['sha256'] == pin, 'Pinned evidence '+str(path))
    return data


def inventory(folder):
    need(folder.is_dir() and not folder.is_symlink(), 'Regular inventory root')
    out = {}
    for path in sorted(folder.rglob('*')):
        need(not path.is_symlink(), 'No tree links')
        if path.is_file():
            name = safe(path.relative_to(folder).as_posix()); out[name] = identity(raw(path))
    return out


def integer(value, expected, label):
    need(type(value) is int and value == expected, 'Typed integer '+label)


def module(which):
    path, pin = PINS[which]
    data = pinned(path, pin)
    name = 'dense27_admission_'+which
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec); sys.modules[name] = m
    exec(compile(data, str(path), 'exec'), m.__dict__)
    return m


def dependencies():
    control = module('control'); previous = sys.modules.get('control')
    try:
        sys.modules['control'] = control
        ack = module('ack')
    finally:
        if previous is None:
            sys.modules.pop('control', None)
        else:
            sys.modules['control'] = previous
    return control, ack, module('contract'), module('prepare_inputs')


def check_manifest(m):
    need(m['schema']=='operator3000-compile-v1' and m['kind']=='compile' and m['arm']=='dense'
         and m['job']==JOB and m['namespace']==NAMESPACE and m['candidate_manifest_sha256']==MANIFEST_SHA,
         'Exact historical compile scope')
    need(m['params']==dict(pcols=40, prows=25), 'Compile geometry')
    integer(m['params']['pcols'], 40, 'pcols'); integer(m['params']['prows'], 25, 'prows')
    integer(m['compile_seconds'], 1200, 'historical compile bound')
    need(m['automatic_retry'] is False, 'No compile retry')
    need(m['instance_id']=='i-05427334d0e0bf830' and m['boot_id']=='f8e6ec29-0289-483e-b26e-de0fb325fd54'
         and m['deadline_epoch']==1790449200, 'Historical identity, not future runtime authority')


def check_terminal_transport(t):
    need(set(t)=={'automatic_retry','ssh_processes_requested','returncode','ssh_known_terminated','wall_seconds'},
         'Closed terminal transport')
    integer(t['ssh_processes_requested'],1,'ACK SSH count'); integer(t['returncode'],0,'ACK return')
    need(t['automatic_retry'] is False and t['ssh_known_terminated'] is True, 'ACK transport terminal/no retry')
    need(type(t['wall_seconds']) in (int,float) and 0 <= t['wall_seconds'] <= 120, 'Bounded ACK transport duration')


def check_ack(blobs, manifest, command, remote):
    need(set(blobs)==set(ACK_CAPTURE_PINS), 'Closed ACK capture')
    expected_code=('manifest='+repr(manifest)+'\nreceipt_sha='+repr(RECEIPT_SHA)+'\n'+remote).encode()
    need(blobs['remote-source.py']==expected_code, 'ACK source derived from authenticated producer and exact manifest')
    expected=dict(status='PASS_EXACT_RECEIPT_ACKNOWLEDGED',job=JOB,receipt_sha256=RECEIPT_SHA,
        shutdown_requested=False,deadline_uptime=None,all_jobs_received=True,remote_evidence_modified=False)
    a=closed_json(blobs['result.json'])
    need(a==expected and closed_json(blobs['stdout.txt'])==a, 'Exact captured ACK stdout/result')
    need(all(a[k] is expected[k] for k in ('shutdown_requested','deadline_uptime','all_jobs_received','remote_evidence_modified')),
         'Typed ACK state booleans')
    need(blobs['stderr.txt']==b'', 'Empty successful ACK stderr')
    intent=closed_json(blobs['intent.json'])
    need(set(intent)=={'command','source','timeout_seconds','automatic_retry','ssh_processes_requested'} and
         intent['command']==command and intent['source']==identity(expected_code), 'ACK intent binds exact source/command')
    integer(intent['timeout_seconds'],120,'ACK timeout'); integer(intent['ssh_processes_requested'],1,'ACK request count')
    need(intent['automatic_retry'] is False, 'ACK intent no retry')
    check_terminal_transport(closed_json(blobs['transport-result.json']))


def strip_comments(source):
    # This source has no comment markers within strings; mask only comments.
    return re.sub(r'/\*.*?\*/|//[^\n]*', '', source, flags=re.S)


def check_rpc(rpc, kernel, layout, exports, contract):
    k,l=strip_comments(kernel),strip_comments(layout)
    need(type(exports) is dict and len(exports)==20, 'Exactly twenty array declarations')
    pointers={name:(kind,target) for name,kind,target in re.findall(
        r'\bvar\s+(\w+)\s*:\s*\[\*\](u32|u16|f32)\s*=\s*&([A-Za-z_]\w*)\s*;',k)}
    exported=re.findall(r'@export_symbol\(\s*(\w+)\s*,\s*"(\w+)"\s*\)',k)
    need(len(exported)==20 and len(dict((name,ptr) for ptr,name in exported))==20, 'Closed unique source array exports')
    source_map={name:ptr for ptr,name in exported}
    need(set(source_map)==set(exports), 'Source/manifest export set')
    need(re.findall(r'@export_symbol\(\s*(\w+)\s*\)',k)==['start'] and
         len(re.findall(r'\bfn\s+start\(\)\s+void\s*\{',k))==1, 'Only start function exported')
    layout_rows=re.findall(r'@export_name\(\s*"(\w+)"\s*,\s*\[\*\](u32|u16|f32)\s*,\s*true\s*\)',l)
    need(len(layout_rows)==20 and len(dict(layout_rows))==20, 'Closed layout array exports')
    need(len(re.findall(r'@export_symbol\s*\(',k))==21 and len(re.findall(r'@export_name\s*\(',l))==21,
         'No unparsed source or layout export')
    need(re.findall(r'@export_name\(\s*"(\w+)"\s*,\s*fn\(\)void\s*\)',l)==['start'], 'Layout start export')
    need(set(rpc)=={'rpc_symbols'} and type(rpc['rpc_symbols']) is list and len(rpc['rpc_symbols'])==21,
         'Closed actual RPC document')
    rows=rpc['rpc_symbols']; names=[r['name'] for r in rows]; ids=[r['id'] for r in rows]
    need(len(set(names))==21 and set(names)==set(exports)|{'start'}, 'RPC exact names')
    need(all(type(i) is int for i in ids) and set(ids)==set(range(1,22)), 'Unique typed RPC IDs 1..21')
    for row in rows:
        name=row['name']
        integer(row['id'],21 if name=='start' else [n for n,_ in layout_rows].index(name)+1,'RPC declaration ordinal')
        if name=='start':
            need(set(row)=={'id','kind','name','sym_name','type'} and row['kind']=='Func' and
                 row['sym_name']=='start' and row['type']=='void', 'Exact RPC function')
            continue
        need(set(row)=={'id','immutable','kind','name','sym_name','type'}, 'Closed RPC variable')
        kind,extent=exports[name]
        need(kind in ('u32','u16','f32') and type(extent) is int and extent>0, 'Typed source extent')
        ptr=source_map[name]
        need(pointers.get(ptr)==(kind,name) and dict(layout_rows)[name]==kind, 'RPC/source pointer target '+name)
        decls=re.findall(r'\bvar\s+'+re.escape(name)+r'\s*=\s*@zeros\(\[(\d+)\]'+kind+r'\)\s*;',k)
        if name in ('csr_values','csr_columns','csr_rowptr','owner_tag'):
            length='CAP' if name in ('csr_values','csr_columns') else str(extent)
            need(len(re.findall(r'\bvar\s+'+name+r'\s*:\s*\['+length+r'\]'+kind+r'\s*=\s*frozen\.'+name+r'\s*;',k))==1,
                 'Exact retained matrix declaration '+name)
            if length=='CAP':
                need(extent==1327 and 'const CAP: u16 = 1327;' in k, 'Exact CSR allocation cap')
        else:
            need(decls==[str(extent)], 'Unique exact dynamic declaration '+name)
        need(row['kind']=='Var' and row['sym_name']==ptr and row['type']=='[*]'+kind, 'Exact RPC variable type/target')
        integer(row['immutable'],0,'RPC mutability')
    need(set(contract.COMMON)|set(contract.MATRIX)==set(exports) and not (set(contract.COMMON)&set(contract.MATRIX)),
         'Portable dense export census')
    kind_map={'u32':'u4','f32':'u4','u16':'u2'}
    for name,(extent,kind) in {**contract.COMMON,**contract.MATRIX}.items():
        declared_kind,declared_extent=exports[name]
        need(kind==kind_map[declared_kind] and type(extent) is int and 0<extent<=declared_extent, 'Portable extent/type '+name)
        need(extent==(16 if name in ('csr_values','csr_columns') else declared_extent), 'Only CSR values/columns are prefixes')
    plan=contract.plan('dense')
    need(len(plan)==28 and len({r['key'] for r in plan})==28, 'Exact dense28 transfer plan')
    need([r['symbol'] for r in plan if r['key'].startswith('prepared_')]==['pilot_input_bits'], 'Only cold-input prepared echo')
    return dict(status='PASS_RPC_SOURCE_PORTABLE_EXPORT_JOIN_ONLY', array_exports=20,function_exports=1,
        transfer_count=28, rpc_canonical_json_sha256=identity(json.dumps(rpc,sort_keys=True,separators=(',',':')).encode())['sha256'],
        actual_ELF_dynamic_symbol_addresses_replayed=False,full_runtime_CSR_persistence_verified=False)


def check_admission(a):
    need(type(a) is dict and set(a)==ADMISSION_KEYS, 'Closed admission grammar')
    need(a['schema']=='geometric-resident-qeq-compile-admission-v1' and a['status']=='PASS_ACTUAL_COMPILE_ADMISSION'
         and a['arm']=='dense' and a['arithmetic_policy']=='all-neumaier', 'ABI27 dense admission kind')
    for key,value in dict(ABI=27,stored_compute_images=1000,stored_auxiliary_images=14,initialized_matrix_objects=4000,
        initialized_bytes_checked=7982000,max_low_memory_end=46000,max_low_load_end=46000,
        source_file_count=1004,build_file_count=1018,runtime_sessions_requested=0).items():
        integer(a[key],value,key)
    for key,pin in dict(source_manifest_sha256=MANIFEST_SHA,fixture_manifest_sha256=FIXTURE_SHA,
        initializer_archive_sha256=INIT_SHA,cold_input_sha256=INPUT_SHA,compile_receipt_sha256=RECEIPT_SHA,
        compile_ack_sha256=ACK_SHA,static_audit_sha256=STATIC_SHA).items():
        need(a[key]==pin, 'Admission pin '+key)
    need(a['compile_job']==JOB and a['compile_namespace']==NAMESPACE, 'Historical namespace, not future runtime namespace')
    for key in ('all_initializers_verified','compile_ack_verified','rpc_exports_verified'):
        need(a[key] is True, 'Verified '+key)
    for key in ('full_runtime_CSR_persistence_verified','full_runtime_metadata_persistence_verified',
        'unread_static_tail_bytes_observed','runtime_admitted','runtime_placement_verified','dynamic_stack_safety_proven',
        'compiled_scalar_arithmetic_qualified','numerical_acceptance','performance_claimed','actual_ELF_dynamic_symbol_addresses_replayed'):
        need(a[key] is False, 'Preserved qualification limit '+key)
    need(a['future_runtime_authorization_required'] is True, 'Historical compile is not new runtime authority')
    need(a['readback_protocol']=='abi27_fixed_static_prefixes_full_dynamic', 'Explicit prefix-only runtime scope')
    need(len(a['source_inventory'])==1004 and len(a['build_inventory'])==1018, 'Closed admission inventory sizes')
    need(set(a['evidence_files'])==EVIDENCE_NAMES and set(a['producer_identities'])==set(PINS), 'Closed evidence/producer inventory')
    for key,(_,pin) in PINS.items():
        need(a['producer_identities'][key]['sha256']==pin, 'Exact recorded producer '+key)
    for inventory_name in ('source_inventory','build_inventory','evidence_files'):
        for name,pin in a[inventory_name].items():
            safe(name); need(set(pin)=={'bytes','sha256'} and type(pin['bytes']) is int and pin['bytes']>=0
                and type(pin['sha256']) is str and re.fullmatch('[0-9a-f]{64}',pin['sha256']), 'Typed file identity')


def verify():
    """Read-only evidence joins. No admission file or directory is created."""
    producer_ids={name:identity(pinned(path,pin)) for name,(path,pin) in PINS.items()}
    control,ack_module,contract,input_producer=dependencies()
    prepared=control.prepared(COMPILE); checked,retrieval=ack_module.verify(COMPILE)
    need(prepared==checked, 'Same preserved preparation through receipt replay')
    manifest=prepared['manifest']; check_manifest(manifest)
    pinned(COMPILE/'preparation.json','75736d4e90904e6ec1e055e7349e8f229be38aec4166936c8145acf81fa7973f')
    blobs={}; origins={}
    def record(name,path,pin=None):
        safe(name); need('/' not in name and name not in blobs, 'Unique direct evidence name')
        data=pinned(path,pin) if pin else raw(path)
        blobs[name]=data; origins[name]=path
        return closed_json(data) if name.endswith('.json') else data
    receipt=record('compile-receipt.json',RETURNED/'retrieval-manifest.json',RECEIPT_SHA)
    integer(receipt['returncode'],0,'compile receipt return')
    need(receipt['job']==JOB and retrieval['receipt_sha256']==RECEIPT_SHA and retrieval['operation_returncode']==0,
         'Actual successful compile receipt')
    for name in receipt['files']: safe(name)
    need(inventory(RETURNED)=={**receipt['files'],'retrieval-manifest.json':identity(blobs['compile-receipt.json'])},
         'Closed complete returned receipt tree')
    record('compile-preparation.json',COMPILE/'preparation.json')
    record('compile-retrieval.json',COMPILE/'retrieval-v1/result.json',
           '02cfaa8c3f4b981eac4f071c0b4b4c1e4c2a205983f835fa79bbc5e42e5fec54')
    ackdir=COMPILE/'acknowledgement-v1'
    need(set(p.name for p in ackdir.iterdir())==set(ACK_CAPTURE_PINS), 'No extra ACK paths')
    ackblobs={}
    for name,pin in ACK_CAPTURE_PINS.items():
        evidence_name='ack-'+name
        record(evidence_name,ackdir/name,pin); ackblobs[name]=blobs[evidence_name]
    check_ack(ackblobs,manifest,prepared['command'],ack_module.REMOTE)
    static=record('static-audit.json',STATIC,STATIC_SHA)
    need(static['status']=='PASS_RESIDENT_COMPILE_STATIC_CSR_AND_MEMORY_ONLY'
         and static['checker']==producer_ids['static_checker'] and static['compile_receipt_sha256']==RECEIPT_SHA
         and static['candidate_manifest']['sha256']==MANIFEST_SHA, 'Pinned all-owner proof and producer')
    for key,value in dict(compute_images=1000,initialized_objects_checked=4000,initialized_bytes_checked=7982000,
        static_memory_end=46000,max_low_load_end=46000,static_reserve_bytes=1024).items(): integer(static[key],value,key)
    for key in ('runtime_admitted','ABI27_runtime_admitted','native_execution','transport_liveness_verified',
        'controller_liveness_verified','numerical_endpoint_accepted','performance_claimed','runtime_placement_verified',
        'dynamic_stack_safety_verified','actual_ack_verified'): need(static[key] is False, 'Static proof limited '+key)
    need(static['initializer_audit_sha256']==PINS['initializer_checker'][1]
         and static['preserved_elf_parser_sha256']==PINS['elf_parser'][1]
         and static['memory_parser_sha256']==PINS['memory_checker'][1]
         and static['prepared_controller_sha256']==PINS['control'][1], 'Pinned proof dependencies')
    need(set(static['evidence_files'])=={'csr-replay.json','memory-replay.json','load-headroom-replay.json'}, 'Exact static companion census')
    for name,pin in static['evidence_files'].items():
        safe(name); need('/' not in name, 'Direct static companion')
        record('static-'+name,STATIC.parent/name,pin['sha256'])
        need(identity(blobs['static-'+name])==pin, 'Static companion size/hash')
    candidate_data=pinned(CANDIDATE/'manifest.json',MANIFEST_SHA)
    need(raw(RETURNED/'candidate-manifest.json')==candidate_data, 'Exact unrelabelled candidate')
    candidate=closed_json(candidate_data)
    need(candidate['schema']=='geometric-resident-qeq-source-v1' and candidate['arm']=='dense'
         and candidate['params']==dict(pcols=40,prows=25) and candidate['cold_start'] is True
         and candidate['arithmetic_variant']=='natural-csl-checked-v1', 'Exact full cold arithmetic candidate')
    sources=inventory(RETURNED/'source'); build=inventory(RETURNED/'build')
    need(sources==candidate['sources']==static['source_inventory']==inventory(CANDIDATE/'source')
         and len(sources)==1004 and build==static['build_inventory'] and len(build)==1018, 'All exact source/build files')
    need(closed_json(raw(RETURNED/'compiled-inventory.json'))=={'build/'+n:v for n,v in build.items()}, 'Closed compiled inventory')
    need(closed_json(raw(RETURNED/'package-manifest.json'))==manifest, 'Returned/prepared package')
    op=record('compile-operation.json',RETURNED/'operation.json')
    need(op==retrieval['operation'] and op['status']=='PASS_COMPILED_OPERATOR_STATIC_MEMORY_ONLY', 'Successful compile operation')
    for key,value in dict(compile_invocations=1,runtime_sessions_requested=0,stored_compute_images=1000,
                         static_memory_end=46000,max_low_load_end=46000,static_reserve_bytes=1024).items(): integer(op[key],value,key)
    need(all(op[k] is False for k in ('performance_claimed','solver_accepted','automatic_retry','cleanup',
              'runtime_placement_verified','complete_solver_memory_proven')), 'Compile-only outcome limits')
    process=record('compile-process.json',RETURNED/'logs/compile.status.json')
    need(process['status']=='PASS_COMMAND' and process['known_terminated'] is True, 'Known compiler termination')
    integer(process['returncode'],0,'compiler return')
    need(all(process[k] is False for k in ('timeout','trace_limit_exceeded','simlog_limit_exceeded','hostlog_limit_exceeded'))
         and all(process[k] is None for k in ('monitor_error','termination','spawn_error'))
         and process['descendants_after_leader_exit']==[], 'No compiler failure or remaining child')
    need(not (RETURNED/'logs/runtime.status.json').exists(), 'Compile evidence contains no runtime')
    freeze=closed_json(pinned(PORTABLE/'FREEZE.json','f1e68d7e7612e6b619e6f60d111fcb4e87cd9322810c7b7688142c7585ae7c65'))
    need(freeze=={name+'.py':producer_ids[name] for name in ('driver','contract')}, 'Exact portable producer freeze')
    inputs,initialization,input_manifest=contract.load_inputs(PORTABLE/'fixture')
    need(input_manifest['source']==producer_ids['prepare_inputs'] and input_manifest['artifact']['sha256']==INPUT_SHA,
         'Cold input producer, not supplied solution')
    plan_raw=pinned(OLD/'operator_source_v1/geometric_cold_screen_v2/plan.json',PLAN_SHA); plan=closed_json(plan_raw)
    need(input_manifest['source_plan']==identity(plan_raw), 'Exact cold source plan')
    method_pin=plan['inputs']['solver-inputs.npz']; method_raw=pinned(Path(method_pin['path']),method_pin['sha256'])
    need(identity(method_raw)==input_manifest['source_inputs']['solver-inputs.npz'], 'Original chi/B/w archive')
    original=input_producer.archive(method_raw)
    composed=input_producer.compose(original,initialization['permutation_new_to_old'],initialization['permutation_old_to_new'])
    import numpy as np
    need(set(inputs)=={'pilot_input_bits'} and np.array_equal(composed.reshape(25,40,6),inputs['pilot_input_bits']),
         'All cold chi/B words from original method/permutation; no reference read')
    rpc_data=raw(RETURNED/'build/bin/out_rpc.json'); rpc=closed_json(rpc_data)
    rpc_proof=check_rpc(rpc,raw(RETURNED/'source/kernel.csl').decode(),raw(RETURNED/'source/layout.csl').decode(),
                        candidate['exports'],contract)
    blobs['rpc-export-proof.json']=json.dumps(rpc_proof,indent=2,allow_nan=False).encode()
    blobs['actual-rpc.json']=rpc_data
    result=dict(schema='geometric-resident-qeq-compile-admission-v1',status='PASS_ACTUAL_COMPILE_ADMISSION',arm='dense',ABI=27,
        arithmetic_policy='all-neumaier',source_manifest_sha256=MANIFEST_SHA,fixture_manifest_sha256=FIXTURE_SHA,
        initializer_archive_sha256=INIT_SHA,cold_input_sha256=INPUT_SHA,stored_compute_images=1000,stored_auxiliary_images=14,
        initialized_matrix_objects=4000,initialized_bytes_checked=7982000,all_initializers_verified=True,
        compile_ack_verified=True,rpc_exports_verified=True,compile_receipt_sha256=RECEIPT_SHA,compile_ack_sha256=ACK_SHA,
        static_audit_sha256=STATIC_SHA,compile_job=JOB,compile_namespace=NAMESPACE,max_low_memory_end=46000,max_low_load_end=46000,
        source_file_count=1004,build_file_count=1018,build_inventory=build,source_inventory=sources,
        evidence_files={n:identity(v) for n,v in blobs.items()},producer_identities=producer_ids,assembler=identity(raw(Path(__file__))),
        readback_protocol='abi27_fixed_static_prefixes_full_dynamic',full_runtime_CSR_persistence_verified=False,
        full_runtime_metadata_persistence_verified=False,unread_static_tail_bytes_observed=False,
        runtime_sessions_requested=0,runtime_admitted=False,runtime_placement_verified=False,dynamic_stack_safety_proven=False,
        compiled_scalar_arithmetic_qualified=False,numerical_acceptance=False,performance_claimed=False,
        actual_ELF_dynamic_symbol_addresses_replayed=False,future_runtime_authorization_required=True)
    check_admission(result)
    for name,path in origins.items(): need(raw(path)==blobs[name], 'Evidence stable at end of joins')
    return result,blobs


def publish(output):
    output=Path(output)
    need(output.is_absolute() and output.parent.resolve()==HERE.resolve() and
         re.fullmatch(r'admission-v[1-9][0-9]*',output.name) and not output.exists(), 'Fresh direct admission-vN namespace')
    result,blobs=verify()
    output.mkdir(exist_ok=False)
    for name,data in blobs.items():
        with (output/name).open('xb') as f: f.write(data)
    with (output/'admission.json').open('x',encoding='utf8') as f: json.dump(result,f,indent=2,allow_nan=False)
    return dict(status=result['status'],admission=identity(raw(output/'admission.json')),runtime_admitted=False)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    print(json.dumps(publish(parser.parse_args().output)))
