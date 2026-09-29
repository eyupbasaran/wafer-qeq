"""Derive a fresh, bounded three-H runtime from retained one-session controls.

This is local preparation only. No compile, SDK import, SSH, or automatic retry.
"""
import hashlib
import json
from pathlib import Path

BASE = Path(__file__).resolve().parent
WORKSPACE = BASE.parents[1]
PARENT = WORKSPACE/'continuation_research_20260916/simulator_speed_v1/runtime_compact_t5_v1'
SUPPORT = WORKSPACE/'continuation_research_20260915/ordinary_specialization_v1/compile-v1/retrieved/process_support.py'
PINS = {'remote_once.py': '515984258b2ec33f50bff06f14731a072e9ae26501ffbe9403f4a43ef74ce22c',
        'launch_once.py': 'ac52478b0847f73ef7bf0368bd0bdcddb28116b7e402d32ec8eb13b4de797da8',
        'acknowledge_once.py': '3df3b05305713d2cb00d52e4c3e8ae709d2d47472e74b5e897bf967c5f2718fc',
        'process_support.py': 'f94f8faf1f12eed38b87b6f596a7e760d8e20007ae61084feabb8efed5d03fc2'}
NAMESPACE = '/home/ubuntu/qeq-checkpoint-probe-20260922-runtime-v1'
JOB = 'qeq-checkpoint-probe-runtime-v1-20260922'
PRIOR_JOB = 'qeq-checkpoint-probe-full-attempt2-compile-v1-20260922'
PRIOR_NAMESPACE = '/home/ubuntu/qeq-checkpoint-probe-full-20260922-attempt2-compile-v1'
CANDIDATE_SHA = '48d76d0771a58313a29192b62d8b13ae968600f0a253eca4a8062e5d1936786e'
DRIVER_SHA = 'd64a212be2787ef7d36a1ddb7153683e8e3e3c7455b8d028308058fb133cb057'
INSPECTOR_SHA = 'b8477d62e409dfa7343c9a328dcd965623b37cdee9ad45bad6e576827e929a75'


def need(ok, label):
    if not ok: raise ValueError(label)


def ident(raw): return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def read_parent(name):
    raw = (SUPPORT if name == 'process_support.py' else PARENT/name).read_bytes()
    need(ident(raw)['sha256'] == PINS[name], 'Frozen parent: '+name)
    return raw.decode()


def change(text, old, new):
    need(text.count(old) == 1, 'Unique derivation anchor: '+old[:100])
    return text.replace(old, new, 1)


def support_source():
    text = read_parent('process_support.py')
    text = change(text, 'monitor_error=None, termination=None, spawn_error=None,',
                  'hostlog_limit_exceeded=False, monitor_error=None, termination=None, spawn_error=None,')
    text = change(text, "            while True:\n                if label == 'runtime':", """            next_progress = started
            while True:
                if time.monotonic() >= next_progress:
                    rss, live = group_state(p.pid)
                    print(json.dumps(dict(status='RUNTIME_PROGRESS', elapsed_seconds=time.monotonic()-started,
                          process_group_rss_bytes=rss, live_process_count=len(live))), flush=True)
                    next_progress = time.monotonic()+60
                if label == 'runtime':""")
    text = change(text, "                if record['trace_limit_exceeded'] or record['simlog_limit_exceeded']:", """                record['hostlog_limit_exceeded'] = any(
                    (ROOT/'logs'/(label+suffix)).stat().st_size > gate['hostlog_limit_bytes']
                    for suffix in ('.stdout', '.stderr'))
                if record['trace_limit_exceeded'] or record['simlog_limit_exceeded'] or record['hostlog_limit_exceeded']:""")
    text = change(text, "'simlog_limit_exceeded', 'monitor_error',", "'simlog_limit_exceeded', 'hostlog_limit_exceeded', 'monitor_error',")
    return text.encode()


def remote_source(receipt_sha, audit_sha, support_sha):
    text = read_parent('remote_once.py')
    replacements = {
        '/home/ubuntu/qeq-resident-pcg-clockfix50x30-compact5-20260916-runtime-v1': NAMESPACE,
        'resident-clockfix50x30-compact5-runtime-v1-20260916': JOB,
        'resident-clockfix50x30-compile-v1-20260916': PRIOR_JOB,
        'resident-clockfix50x30-compact5-runtime-v1': 'qeq-checkpoint-probe-runtime-v1',
        '18d432338266dfc4c3f3370770f1230b0858eea548442a53abf6b7c19dcb1ab9': CANDIDATE_SHA,
        'b38c08eeff75415801540c42a49d4a0a8fd68303c6412ca373fe0232fdf6a874': receipt_sha,
        '53fa2ae5e513759d53d84019a2fe852e06029192a4203783f6364bd47eb8a721': audit_sha,
        '08aca6fe64c48f29dc5f9ba350a52e827305cbbd52b44f89dac95b835851664a': DRIVER_SHA,
        PINS['process_support.py']: support_sha,
        'runtime_seconds=3600,runner_seconds=3780,outer_seconds=3840,\n              transport_seconds=4080':
            'runtime_seconds=7200,runner_seconds=7380,outer_seconds=7440,\n              transport_seconds=7800,hostlog_limit_bytes=8*1024*1024',
        "receipt['job']==PRIOR_JOB and receipt['returncode']==0":
            "receipt['job']==PRIOR_JOB and receipt['candidate_manifest_sha256']==CANDIDATE_SHA",
        'H_applications_max=2': 'H_applications_max=3',
        "m['H_applications_max']==2": "m['H_applications_max']==3",
        "capture_scope='compact-development-only',full_capture_qualification_possible=False":
            "capture_scope='checkpoint-restart-diagnostic-five-full-arrays',full_capture_qualification_possible=True",
        "status='PASS_COMPACT_RUNTIME_READBACK_ONLY'": "status='PASS_CHECKPOINT_PROBE_READBACK_ONLY'",
        "dict(deadline_epoch=m['deadline_epoch'],trace_limit_bytes=BOUNDS['trace_limit_bytes'])":
            "dict(deadline_epoch=m['deadline_epoch'],trace_limit_bytes=BOUNDS['trace_limit_bytes'],hostlog_limit_bytes=BOUNDS['hostlog_limit_bytes'])",
        "'--input',ROOT/'input/arrays.npz','--output',ROOT/'output']":
            "'--input',ROOT/'input/arrays.npz','--output',ROOT/'output',\n              '--candidate-manifest',ROOT/'provenance/full-candidate-manifest.json',\n              '--expected-candidate-sha256',CANDIDATE_SHA,\n              '--compile-receipt',ROOT/'provenance/compile-receipt.json',\n              '--expected-receipt-sha256',COMPILE_RECEIPT_SHA]",
    }
    for old, new in replacements.items(): text = change(text, old, new)
    begin = text.index("    need(audit['status']==")
    end = text.index('    allowed=set(actual)', begin)
    text = text[:begin]+'''    need(audit['status']=='PASS_FULL_CHECKPOINT_PROBE_STATIC_MEMORY_ONLY'
         and audit['all_required_reserve_pass'] is True and audit['full_grid_static_layout_proven'] is True
         and audit['max_static_end']<=48128 and audit['compile_receipt_sha256']==COMPILE_RECEIPT_SHA
         and audit['compiled_file_custody_rechecked'] is True, 'All-owner static admission gate')
    need(audit['candidate_manifest']['sha256']==CANDIDATE_SHA and audit['native_execution'] is False
         and audit['selected_owners'] is None and audit['stub_count']==0, 'Exact full probe audit')
    need(audit['producer']['sha256']=='''+repr(INSPECTOR_SHA)+''', 'Exact reviewed static inspector')
    images=audit['images']
    need(len(images)==1500 and {r['owner'] for r in images}==set(range(1500)), 'Every owner qualified')
    need(len({r['file'] for r in images})==1500 and all(actual['build/bin/'+r['file']]['sha256']==r['sha256']
         and r['reserve_pass'] is True and r['static_end']<=48128 for r in images), 'Exact audited compute ELFs')
    need(candidate['schema']=='qeq-checkpoint-restart-probe-source-v1' and candidate['probe_abi']==2
         and candidate['max_h_epochs']==3 and candidate['complete_reason']==5
         and candidate['not_exercised_reason']==1 and candidate['stub_grid_must_never_run'] is False,
         'Separate three-H diagnostic, no production solve')
'''+text[end:]
    begin = text.index('    expected=dict(status=', text.index('def verify_driver_result'))
    end = text.index("    need(value['primary_error']", begin)
    text = text[:begin]+'''    expected=dict(status='PASS_TERMINAL_READBACK_ONLY',runtime_sessions_requested=1,entrypoint_calls=1,
        sdk_stop_returned=True,readback_complete=True,input_terminal_echo_exact=True,matrix_h2d_operations=0,
        compiler_invocations=0,kahan_entrypoint_calls=0,automatic_retry=False,host_roundtrips_between_updates=0,
        independent_protocol_timing_audit_required=True,independent_numerical_audit_required=True,
        numerical_correctness_proven=False,full_solver_qualified=False,device_timing_qualified=False,
        simfab_numthreads=5,exported_entrypoint='start')
    for name,want in expected.items():
        need(type(value.get(name)) is type(want) and value[name]==want, 'Typed driver contract: '+name)
    need(value['counters']==dict(runtime_constructors_requested=1,load_calls=1,run_calls=1,h2d_calls=1,
         start_launch_calls=1,d2h_calls=5,stop_calls=1), 'One session/start/input and five terminal readbacks')
'''+text[end:]
    text = change(text, "    support=None\n    try:", "    support=None\n    try:\n        import resource\n        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))")
    return text.encode()


def ack_source():
    text = read_parent('acknowledge_once.py')
    text = text.replace('resident-clockfix50x30-compact5-runtime-v1-20260916', JOB)
    text = text.replace('/home/ubuntu/qeq-resident-pcg-clockfix50x30-compact5-20260916-runtime-v1', NAMESPACE)
    text = text.replace('ubuntu@16.171.5.14', 'ubuntu@13.60.34.91')
    text = text.replace('PASS_COMPACT_RUNTIME_READBACK_ONLY', 'PASS_CHECKPOINT_PROBE_READBACK_ONLY')
    return text.encode()


def launch_source():
    text = read_parent('launch_once.py')
    text = change(text, "COMPILE=HERE.parents[1]/'clock_fix_v1/compile_transport_v1'",
                  "COMPILE=HERE.parent/'full-compile-v2'")
    text = change(text, "DRIVER_RELATIVE='simulator_speed_v1/compact_driver_t5.py'", "DRIVER_RELATIVE='probe_driver.py'")
    text = change(text, "AUDIT_RELATIVE='clock_fix_v1/linked-audit-v1/result.json'", "AUDIT_RELATIVE='full-compile-v2/static-audit-v1.json'")
    text = change(text, "SUPPORT=WORKSPACE/'continuation_research_20260915/ordinary_specialization_v1/compile-v1/retrieved/process_support.py'", "SUPPORT=HERE/'process_support.py'")
    text = change(text, "CANDIDATE=HERE.parents[1]/'clock_fix_v1/candidate-full-v1'", "CANDIDATE=HERE.parent/'candidate-full-v1'")
    text = text.replace('/home/ubuntu/qeq-resident-pcg-clockfix50x30-20260916-compile-v1', PRIOR_NAMESPACE)
    text = text.replace('ubuntu@16.171.5.14', 'ubuntu@13.60.34.91')
    text = text.replace('HERE.parents[1]/AUDIT_RELATIVE', 'HERE.parent/AUDIT_RELATIVE')
    text = text.replace('HERE.parents[1]/DRIVER_RELATIVE', 'HERE.parent/DRIVER_RELATIVE')
    begin = text.index('def prior():')
    end = text.index('\n\ndef payload():', begin)
    text = text[:begin]+'''def prior():
    preparation=json.loads(t.regular_bytes(HERE/'preparation.json'))
    for name,pin in preparation['outputs'].items():
        t.need(t.item(t.regular_bytes(HERE/name))==pin,'Reviewed runtime helper unchanged: '+name)
    for name,pin in preparation['provenance']['compile_files'].items():
        t.need(t.item(t.regular_bytes(COMPILE/name))==pin,'Compile gate unchanged: '+name)
    pipeline=json.loads(t.regular_bytes(COMPILE/'pipeline-result.json'))
    t.need(pipeline['status']=='PASS_FULL_CHECKPOINT_PROBE_STATIC_MEMORY_ONLY'
           and pipeline['results_acknowledged'] is True,'Full compile/static/custody gate')
    root=COMPILE/'compile-v1/retrieved'
    raw=t.regular_bytes(root/'retrieval-manifest.json')
    t.need(t.sha(raw)==remote.COMPILE_RECEIPT_SHA,'Reviewed full compile receipt')
    receipt=json.loads(raw)
    t.need(receipt['job']==remote.PRIOR_JOB and receipt['namespace']==PRIOR_NAMESPACE
           and receipt['candidate_manifest_sha256']==remote.CANDIDATE_SHA,'Exact full compile identity')
    paths={}
    for path in root.rglob('*'):
        t.need(not path.is_symlink(),'No retained compile symlinks')
        if path.is_file(): paths[path.relative_to(root).as_posix()]=path
    t.need(set(paths)==set(receipt['files'])|{'retrieval-manifest.json'},'Closed full compile inventory')
    for name,pin in receipt['files'].items():
        t.need(t.item(t.regular_bytes(paths[name]))==pin,'Preserved compile output: '+name)
    op=json.loads(t.regular_bytes(root/'operation.json'))
    t.need(op['status']=='PASS_COMPILER_EXIT_ONLY_UNQUALIFIED','Successful compiler operation')
    ack=json.loads(t.regular_bytes(COMPILE/'compile-v1/guard_ack.json'))
    answer=json.loads(ack['stdout'])
    t.need(ack['returncode']==0 and answer['status']=='PASS_RESULTS_RECEIVED_SHUTDOWN_DISARMED',
           'Full compile received and shutdown cancelled')
    return dict(job=remote.PRIOR_JOB,namespace=PRIOR_NAMESPACE,receipt_sha256=remote.COMPILE_RECEIPT_SHA,
                acknowledgement_sha256=t.sha(t.regular_bytes(COMPILE/'compile-v1/guard_ack.json')))
'''+text[end:]
    text = change(text, 'time.time()+3900<deadline_epoch', 'time.time()+7500<deadline_epoch')
    text = change(text, "'child.wait(timeout=3840)'", "'child.wait(timeout=7440)'")
    text = change(text, "schema='resident-clockfix50x30-compact5-runtime-v1'", "schema='qeq-checkpoint-probe-runtime-v1'")
    text = change(text, 'deadline_epoch=time.time()+4800', 'deadline_epoch=time.time()+8100')
    text = change(text, 'H_applications_max=2', 'H_applications_max=3')
    return text.encode()


def prepare(receipt_sha, audit_sha, provenance):
    out = BASE/'runtime_control_v1'
    need(not (out/'preparation.json').exists(), 'No repeated runtime preparation')
    out.mkdir(exist_ok=True)
    support = support_source()
    files = {'process_support.py': support,
             'remote_once.py': remote_source(receipt_sha, audit_sha, ident(support)['sha256']),
             'acknowledge_once.py': ack_source(), 'launch_once.py': launch_source()}
    for name, raw in files.items(): compile(raw, name, 'exec')
    for name, raw in files.items():
        with (out/name).open('xb') as f: f.write(raw)
    with (out/'preparation.json').open('x') as f:
        json.dump(dict(parents=PINS, outputs={name: ident(raw) for name, raw in files.items()},
                       provenance=provenance, network_connections=0, runtime_sessions=0), f, indent=2)
    return files
