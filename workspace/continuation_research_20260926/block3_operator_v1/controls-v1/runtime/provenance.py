"""Read-only standard-library proof joins for one compiled operator runtime."""
import hashlib
import json
from pathlib import Path, PurePosixPath

FIXTURE_SHA='c2cf85aaf22cabd0d7cb4d085bdf3fcc4d2ab412a4f50f9f4f47eb35605e17b8'
INITIALIZER_SHA='6a8a76558324727b75b198bc8a10ec2c469741f169e060b62b12f9b749e57175'
INPUT_SHA='649ca5acf3302269af649b1058ff2e0069e1b0bc06b2e14980ab371479fac137'
FATAL_SUPPORT_SHA='b40e8af2863fe3e35356f55e98d291e786228312bb3e25ae37739d11c78ac3a7'
HARNESS_PINS={
    'driver.py':dict(bytes=7151,sha256='8f9a81616c2516bbf1014f58f4f96a9e776247cf50c2d744a1a33443b59f7172'),
    'contract.py':dict(bytes=6858,sha256='359f705c8e0a91f169b656a6c3cc23290139ba8a72f3052231c03cf1523ab7b7')}


def need(ok,message):
    if not ok: raise ValueError(message)


def ident(raw):
    return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())


def safe(name):
    p=PurePosixPath(name)
    need(name and name!='.' and not p.is_absolute() and '..' not in p.parts and
         '\\' not in name and ':' not in name and p.as_posix()==name, 'Canonical path')


def validate(root,manifest):
    root=Path(root)
    def data(name):
        safe(name);p=root/name
        need(p.is_file() and not p.is_symlink(), 'Regular provenance '+name)
        raw=p.read_bytes()
        need(ident(raw)==manifest['files'][name], 'Exact provenance '+name)
        return raw
    def doc(name): return json.loads(data(name))
    arm=manifest['arm'];need(arm in ('dense','sparse'), 'Fixed operator arm')
    need(doc('harness-freeze.json')==HARNESS_PINS,'Exact reviewed portable v2 harness freeze')
    for name,pin in HARNESS_PINS.items():need(ident(data(name))==pin,'Exact portable v2 harness '+name)
    a=doc('admission.json')
    need(a['schema']=='matched-geometric-two-H-compile-admission-v1' and a['arm']==arm, 'Exact initializer admission')
    need(a['all_initializers_verified'] is True and a['compile_ack_verified'] is True and
         a['stored_compute_images']==1000 and a['max_low_memory_end']<=48128 and
         a['max_low_load_end']<=48128, 'Full1000 static initializer and memory admission')
    need(a['fixture_manifest_sha256']==FIXTURE_SHA and a['initializer_archive_sha256']==INITIALIZER_SHA, 'Exact frozen input system')
    for name,digest in (('fixture/manifest.json',FIXTURE_SHA),('fixture/initialization.npz',INITIALIZER_SHA),('fixture/inputs.npz',INPUT_SHA)):
        need(ident(data(name))['sha256']==digest, 'Frozen fixture '+name)
    receipt_raw=data('provenance/compile-receipt.json');receipt=json.loads(receipt_raw)
    need(ident(receipt_raw)['sha256']==a['compile_receipt_sha256']==manifest['compile_receipt_sha256'], 'Actual compile receipt')
    need(receipt['job']==a['compile_job']==manifest['compile_job'] and receipt['returncode']==0, 'Successful exact compile job')
    ack_raw=data('provenance/compile-ack.json');ack=json.loads(ack_raw)
    need(ident(ack_raw)['sha256']==a['compile_ack_sha256'] and ack['status']=='PASS_EXACT_RECEIPT_ACKNOWLEDGED' and
         ack['job']==receipt['job'] and ack['receipt_sha256']==a['compile_receipt_sha256'] and
         ack['all_jobs_received'] is True and ack['shutdown_requested'] is False and ack['deadline_uptime'] is None, 'Received compile before runtime')
    aliases={'provenance/compile-operation.json':'operation.json',
             'provenance/compile-status.json':'logs/compile.status.json',
             'provenance/compile-memory.json':'memory.json',
             'provenance/compile-load-headroom.json':'load-headroom.json',
             'provenance/compiled-inventory.json':'compiled-inventory.json',
             'candidate-manifest.json':'candidate-manifest.json','elf_gate.py':'elf_gate.py'}
    for name,old in aliases.items():need(ident(data(name))==receipt['files'][old], 'Compile evidence alias '+old)
    op=doc('provenance/compile-operation.json');status=doc('provenance/compile-status.json')
    need(op['status']=='PASS_COMPILED_OPERATOR_STATIC_MEMORY_ONLY' and op['compile_invocations']==1 and
         op['runtime_sessions_requested']==0 and op['static_memory_end']<=48128 and op['max_low_load_end']<=48128, 'Compile-only successful operation')
    need(status['status']=='PASS_COMMAND' and status['returncode']==0 and status['known_terminated'] is True and
         status['termination'] is None and not any(status[k] for k in ('timeout','trace_limit_exceeded','simlog_limit_exceeded',
             'hostlog_limit_exceeded','monitor_error','spawn_error','descendants_after_leader_exit')), 'Clean compiler process custody')
    candidate=doc('candidate-manifest.json')
    need(candidate['schema']=='matched-full3000-operator-source-v1' and candidate['arm']==arm and
         candidate['params']==dict(pcols=40,prows=25) and candidate['RHS']==1 and candidate['operator_entries']==2, 'Exact source experiment')
    need(ident(data('candidate-manifest.json'))['sha256']==a['source_manifest_sha256'], 'Initializer proof source identity')
    need({'source/'+n:v for n,v in candidate['sources'].items()}=={n:v for n,v in receipt['files'].items() if n.startswith('source/')}, 'All compiled source identities')
    builds={n:v for n,v in receipt['files'].items() if n.startswith('build/')}
    need(builds=={n:v for n,v in manifest['files'].items() if n.startswith('build/')}, 'Exact original compiled tree')
    need({n[6:]:v for n,v in builds.items()}==a['build_inventory'], 'Admission joins compiled inventory')
    need(doc('provenance/compiled-inventory.json')==builds, 'Compiler build inventory agrees')
    memory=doc('provenance/compile-memory.json');loads=doc('provenance/compile-load-headroom.json')
    need(memory['stored_compute_images']==1000 and memory['max_low_memory_end']==a['max_low_memory_end'] and
         loads['max_low_load_end']==a['max_low_load_end'] and loads['reserve_bytes']==1024, 'Exact full image headroom')
    index=doc('provenance/evidence-index.json')
    need(set(index)==set(a['evidence_files']), 'All independent admission evidence preserved')
    for original,row in index.items():
        need(row['identity']==a['evidence_files'][original] and ident(data(row['packaged_path']))==row['identity'], 'Admission evidence exact '+original)
    need(ident(data('process_support.py'))['sha256']==FATAL_SUPPORT_SHA, 'Fatal-aware process supervisor')
    # The admission assembler independently binds and checks the initializer replay.
    # Preserve its exact artifact, rather than accepting a Boolean without evidence.
    proof_sha=a['initializer_replay_result_sha256']
    matches=[row for row in index.values() if row['identity']['sha256']==proof_sha]
    need(len(matches)==1, 'One exact initializer replay result')
    proof=doc(matches[0]['packaged_path'])
    need(proof['status']==manifest['initializer_replay_status']=='PASS_ALL1000_EXACT_OPERATOR_ELF_INITIALIZERS' and
         proof['arm']==arm and proof['compute_images']==1000 and
         proof['initialized_objects_checked']==(4000 if arm=='dense' else 11000), 'Successful complete initializer replay')
    need({k:proof['candidate_manifest'][k] for k in ('bytes','sha256')}==ident(data('candidate-manifest.json')), 'Initializer replay exact source manifest')
    return dict(arm=arm,compile_receipt_sha256=a['compile_receipt_sha256'],
                initializer_replay_result_sha256=proof_sha,build_files=len(builds))
