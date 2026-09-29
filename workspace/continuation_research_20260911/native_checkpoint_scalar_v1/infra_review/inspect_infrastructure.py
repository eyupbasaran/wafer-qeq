"""Read-only saved transport/process/ELF audit; no SDK, network, or array loads."""
import argparse
from collections import Counter
import datetime
import hashlib
import importlib.util
import json
from pathlib import Path
from pathlib import PurePosixPath
import stat
import sys
import tarfile
import time

HERE = Path(__file__).resolve().parents[1]
ELF_PARSER_SHA = '49df3b3eaf1e47b7933bd6ad32165ce3614421e932f6b7c0f27b308e6accfa21'
STATUS = 'PASS_NATIVE_CHECKPOINT_SCALAR_PROTOCOL_THREE_CALLS'
BOUNDS = dict(compile_seconds=180,runtime_seconds=480,runner_seconds=780,
              transport_seconds=1020,evidence_seconds=90,reap_seconds=5,term_seconds=10,kill_seconds=10)
PARAMS = dict(nrows=3000,pcols=8,prows=8,local_size=47)
EXTENTS = dict(run_config=1,input_bits=141,input_echo_bits=141,vector_bits=423,
    local_sum_bits=9,global_sum_bits=9,scalar_bits=8,gate_status=4,body_status=12,
    wrapper_status=12,time_words=6,cumulative_errors=1,precheck_result=3,ready_result=3,done_result=3)
BEFORE = ('run_config','input_bits','vector_bits','local_sum_bits','global_sum_bits','scalar_bits','gate_status','body_status')
START=time.monotonic()
CPU=time.process_time()


def guard():
    require(time.monotonic()-START<55 and time.process_time()-CPU<55,'55-second inner audit CPU/wall budget')


def canonical(name):
    require(type(name) is str and bool(name),'Nonempty relative name')
    p=PurePosixPath(name)
    require(name!='.' and not p.is_absolute() and '..' not in p.parts and '\\' not in name and ':' not in name and p.as_posix()==name,
            'Canonical bounded evidence name')
    return name


def identity(path):
    guard();path=Path(path);s=path.lstat()
    require(not path.is_symlink() and stat.S_ISREG(s.st_mode) and s.st_size<=256*1024**2,'Regular bounded file')
    with path.open('rb') as handle:digest=hashlib.file_digest(handle,'sha256').hexdigest()
    require(path.stat().st_size==s.st_size,'Stable file size')
    return dict(bytes=s.st_size,sha256=digest)


def read(path):
    def pairs(items):
        value={}
        for k,v in items:
            require(k not in value,'Unique JSON key');value[k]=v
        return value
    def invalid(value):raise ValueError('Nonfinite JSON '+value)
    return json.loads(path.read_text(encoding='utf8'),object_pairs_hook=pairs,parse_constant=invalid)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def expected_operations():
    result=[]
    for epoch in range(1,4):
        for name in BEFORE:result.append(dict(operation='h2d',symbol=name,epoch=epoch,status='completed'))
        for name in BEFORE:result.append(dict(operation='d2h',symbol=name,epoch=epoch,status='completed'))
        result.append(dict(operation='launch',symbol='start',epoch=epoch,status='completed'))
        for name in EXTENTS:result.append(dict(operation='d2h',symbol=name,epoch=epoch,status='completed'))
    return result


def stage_contract(stages,operations,runtime_seconds):
    expected=[(name,None,None) for name in ('constructor_begin','constructor_end','load_begin','load_end','run_begin','run_end')]
    for op in operations:
        prefix='entrypoint' if op['operation']=='launch' else op['operation']
        expected.extend((prefix+'_'+part,op['symbol'],op['epoch']) for part in ('begin','end'))
    expected.extend((name,None,None) for name in ('stop_begin','stop_end'))
    require([(s['host_stage'],s['field'],s['epoch']) for s in stages]==expected,'Exact200 host stage ordering')
    moments=[datetime.datetime.fromisoformat(s['utc']) for s in stages]
    require(all(t.utcoffset()==datetime.timedelta(0) for t in moments),'Explicit UTC host stages')
    require(all(a<=b for a,b in zip(moments,moments[1:])),'Nondecreasing host stages')
    require(0<=(moments[-1]-moments[0]).total_seconds()<=runtime_seconds+1,'Host stages enclosed by command wall interval')


def call_contract(call,epoch,label):
    require(call['epoch']==epoch and call['input']==label and call['status']=='PASS_CHECKPOINT_SCALAR_PROTOCOL_CALL','Fixed successful call labels')
    require(all(type(call[k]) is int for k in ('start','end','cycles')) and
            0<call['start']<call['end']<2**48 and call['cycles']==call['end']-call['start'],'Causal saved component clock receipt')
    require(call['body_SUM_calls']==3 and call['wrapper_allreduce_calls']==3 and
            call['total_allreduce_calls']==6 and call['native_H_calls']==0,'Three math plus three protocol collectives only')
    require(call['independent_exact_bit_audit_required'] is True,'Numerical audit still required')


def clean_command(record,limit):
    return (record['status']=='PASS_COMMAND' and record['returncode']==0 and record['known_terminated'] is True
        and record['termination'] is None and not any(record[k] for k in ('timeout','trace_limit_exceeded',
        'simlog_limit_exceeded','monitor_error','spawn_error','descendants_after_leader_exit'))
        and type(record['wall_seconds']) in (int,float) and 0<=record['wall_seconds']<=limit+21)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--package-sha256',required=True)
    parser.add_argument('--package-bytes',type=int,required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    evidence = HERE / 'device-evidence-v1'
    package = HERE / 'package-v1'
    launch = HERE / 'launch-v1'
    report = dict(status='FAIL_INFRASTRUCTURE_AUDIT', network_actions=0,
                  compiler_invocations=0, simulator_sessions=0, numerical_array_loads=0)
    try:
        for key,path in [('observed_operation',evidence/'operation.json'),('observed_launcher',launch/'status.json')]:
            if path.is_file():report[key]=read(path)
        require(len(args.package_sha256)==64 and all(c in '0123456789abcdef' for c in args.package_sha256)
                and 0<args.package_bytes<=128*1024**2,'Root-frozen package identity required')
        expected_package=dict(bytes=args.package_bytes,sha256=args.package_sha256)
        package_id = identity(package / 'package.tar.gz')
        require(package_id == expected_package == read(package / 'identity.json'), 'Frozen package identity')
        frozen = read(package / 'manifest.json')
        require(frozen == read(evidence / 'package_manifest.json'), 'Frozen/returned package manifest equality')
        with tarfile.open(package/'package.tar.gz','r:gz') as archive:
            members=archive.getmembers()
            require(len(members)==len(frozen['files'])+1 and {m.name for m in members}==set(frozen['files'])|{'package_manifest.json'},
                    'Authenticated package archive exact unique closure')
            for member in members:
                canonical(member.name);guard()
                require(member.isfile() and member.size<=32*1024**2,'Regular bounded package member')
                raw=archive.extractfile(member).read()
                if member.name=='package_manifest.json':require(json.loads(raw)==frozen,'Original packaged manifest identity')
                else:require(dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())==frozen['files'][member.name],
                             'Original frozen member bytes '+member.name)
        for name, entry in frozen['files'].items():
            canonical(name)
            require(identity(evidence / name) == entry, 'Packaged returned file identity: ' + name)

        receipt = read(evidence / 'retrieval_manifest.json')
        expected_names = set(receipt) | {'retrieval_manifest.json'}
        actual_names = {p.relative_to(evidence).as_posix() for p in evidence.rglob('*') if p.is_file()}
        require(actual_names == expected_names, 'Exact saved retrieval file closure')
        for name, entry in receipt.items():
            canonical(name)
            require(identity(evidence / name) == entry, 'Saved retrieval hash: ' + name)
        with tarfile.open(launch / 'returned.tar.gz', 'r:gz') as archive:
            members = archive.getmembers()
            require(len(members) == len(expected_names) and {m.name for m in members} == expected_names,
                    'Returned archive unique exact closure')
            for member in members:
                canonical(member.name);guard()
                require(member.isfile() and member.size<=32*1024**2, 'Regular bounded returned archive member')
                data = archive.extractfile(member).read()
                require(dict(bytes=len(data), sha256=hashlib.sha256(data).hexdigest()) == identity(evidence / member.name),
                        'Saved file equals original return archive: ' + member.name)
        inventory = read(evidence / 'preserved_inventory.json')
        included = {name: entry for name, entry in inventory['files'].items() if entry['returned']}
        excluded = {name: entry for name, entry in inventory['files'].items() if not entry['returned']}
        require(set(included) == set(receipt) - {'preserved_inventory.json'}, 'Inventory/receipt closure')
        require(all(dict(bytes=e['bytes'], sha256=e['sha256']) == receipt[name] for name, e in included.items()),
                'Inventory/receipt identity')
        require(sum(e['bytes'] for e in included.values()) == inventory['returned_bytes'], 'Inventory byte total')
        require(inventory['no_cleanup'] is True, 'No-cleanup receipt')

        gate = read(evidence / 'gate.json')
        require(gate==read(package/'gate.json') and gate['bounds']==BOUNDS and gate['params']==PARAMS and
            gate['remote_namespace']=='/home/ubuntu/qeq-checkpoint-scalar-20260911-v1' and gate['primitive_only'] is True and
            gate['retry'] is False,'Exact frozen scalar scope, namespace and bounds')
        require(gate['trace_limit_bytes']==16*1024**2 and gate['minimum_available_memory_bytes']==2*1024**3 and
            gate['minimum_disk_free_bytes']==1024**3,'Unrelaxed trace/resource gates')
        resources = read(evidence / 'resource-preflight.json')
        require(resources['memory_bytes']['MemAvailable'] >= gate['minimum_available_memory_bytes']
                and resources['disk_free_bytes'] >= gate['minimum_disk_free_bytes'], 'Fresh headroom floors')
        sdk = read(evidence / 'sdk-receipt.json')
        require(sdk['image_sha256'] == '4700f1f4544e0e30b7751840394c517b18ceaf6f35847790ac0bf46f0bfa6b6a'
                and sdk['helper_sha256'] == '62ae6c68371b453c45b0913bb68c820f8dd4662255c12d15d6d82237da5551c6',
                'Frozen full SDK image/helper receipt')
        traces = read(evidence / 'trace-state.json')
        require(traces == dict(files=[], total_bytes=0), 'Empty final trace inventory')
        require(not any('simfab_traces' in p for p in inventory['files']), 'No preserved trace files')
        simlog=identity(evidence/'sim.log') if (evidence/'sim.log').exists() else None
        require(simlog is None or simlog['bytes']<=1024**2,'Bounded final simulator log')

        require(identity(HERE / 'elf_gate.py')['sha256'] == ELF_PARSER_SHA
                == frozen['files']['elf_gate.py']['sha256'], 'Reviewed parser source identity')
        spec = importlib.util.spec_from_file_location('reviewed_elf_gate', HERE / 'elf_gate.py')
        elf = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = elf
        spec.loader.exec_module(elf)
        memory = read(evidence / 'memory.json')
        rechecked = elf.recheck(evidence / 'build', memory, gate['params'])
        require(rechecked==read(evidence/'postruntime-memory.json'),'Exact saved postruntime ELF inventory')
        with (args.output / 'elf-inventory.json').open('x', encoding='utf8') as handle:
            json.dump(rechecked, handle, indent=2, allow_nan=False)

        runtime_lines = (evidence / 'logs/runtime.stderr').read_text(encoding='utf8').splitlines()
        stages = [json.loads(line) for line in runtime_lines if line.startswith('{"host_stage":')]
        stage_counts = dict(Counter(s['host_stage'] for s in stages))
        validations = {p.name: read(p)['status'] for p in sorted((evidence / 'runtime-output').glob('epoch-*-validation.json'))}
        processes = {name: read(path) for name, path in {
            'compile': evidence / 'logs/compile.status.json',
            'runtime': evidence / 'logs/runtime.status.json',
            'bootstrap': evidence / 'bootstrap-runner-status.json',
            'transport': launch / 'transport-status.json',
        }.items()}
        operation = read(evidence / 'operation.json')
        launcher = read(launch / 'status.json')
        expected_artifacts = ('result.json','capture.json',*[f'raw/epoch-{i:02d}{suffix}.npz' for i in range(1,4) for suffix in ('-before','')],
                              *[f'epoch-{i:02d}-validation.json' for i in range(1,4)])
        missing_artifacts = [name for name in expected_artifacts
                             if not (evidence / 'runtime-output' / name).is_file()]
        owners={label:read(evidence/('logs/'+label+'.owner.json')) for label in ('compile','runtime')}
        for label,owner in owners.items():
            require(type(owner['pid']) is int and owner['pid']>1 and owner['pgid']==owner['pid'] and
                    owner['role']==label and type(owner['start_ticks']) is int and owner['start_ticks']>0,'Saved owned-process identity')
        driver=read(evidence/'runtime-output/result.json');capture=read(evidence/'runtime-output/capture.json')
        for key,value in gate['result_contract'].items():require(type(driver[key]) is type(value) and driver[key]==value,'Typed driver contract '+key)
        require(driver['status']==STATUS and driver['raw_record_count']==6 and driver['operation_count']==96 and
                driver['observation_words']==265536 and driver['independent_saved_audit_required'] is True,'Closed scalar capture counters')
        require(capture['error'] is None and capture['stop_error'] is None and capture['operations']==expected_operations(),'Clean96-operation capture')
        require(capture['calls']==driver['calls'] and len(capture['calls'])==3,'Three call receipt chain')
        for epoch,label in enumerate(('A','B','A'),1):
            call=capture['calls'][epoch-1];call_contract(call,epoch,label)
            require(call==read(evidence/f'runtime-output/epoch-{epoch:02d}-validation.json'),'Saved validation equals call receipt')
        require(len(capture['records'])==6,'Exactly six complete raw archives')
        for i,record in enumerate(capture['records']):
            label=f'epoch-{i//2+1:02d}'+('-before' if i%2==0 else '')
            require(record['label']==label and record['file']=='raw/'+label+'.npz' and record['complete'] is True,'Ordered raw record labels')
            require(identity(evidence/'runtime-output'/record['file'])=={k:record[k] for k in ('bytes','sha256')},'Raw archive custody without array loads')
            fields=BEFORE if i%2==0 else EXTENTS
            require(record['arrays']=={n:dict(shape=[8,8,EXTENTS[n]],dtype='<f4' if n.endswith('_result') else '<u4',words=64*EXTENTS[n])
                                      for n in fields},'Exact raw declared ABI inventory')
        require({p.relative_to(evidence/'runtime-output').as_posix() for p in (evidence/'runtime-output').rglob('*') if p.is_file()}
                ==set(expected_artifacts),'Exclusive runtime output closure')
        stage_contract(stages,capture['operations'],processes['runtime']['wall_seconds'])
        transport = processes['transport']
        bootstrap = processes['bootstrap']
        boundary_pass = dict(
            transport=(transport['returncode'] == 0 and transport['known_terminated'] is True
                       and not transport['timeout'] and not transport['errors']),
            bootstrap=(bootstrap['returncode'] == 0 and bootstrap['known_terminated'] is True
                       and not bootstrap['outer_timeout'] and not bootstrap['errors']
                       and not bootstrap['owned_group_cleanup'] and 'runner_cleanup' not in bootstrap),
            compile=clean_command(processes['compile'],180), runtime=clean_command(processes['runtime'],480),
            final_artifacts_present=not missing_artifacts)
        expected_status = gate['result_contract']['status']
        overall_pass = (all(boundary_pass.values()) and operation['status'] == expected_status
                        and launcher['status'] == 'PASS_NATIVE_OPERATION_RETURNED_REPLAY_PENDING')
        require(operation['compile_invocations']==operation['runtime_sessions_requested']==1 and
                operation['retry'] is False and operation['primitive_only'] is True,'Exactly one compile and one requested runtime')
        require(launcher['operation']==operation and launcher['actual_operation_status']==operation['status'],'Launcher actual operation identity')
        report.update(
            status='PASS_SAVED_INFRASTRUCTURE_INTEGRITY',
            scope='Integrity checks only; inspect dynamic overall_operation_pass and actual operation status separately.',
            overall_operation_pass=overall_pass,
            overall_operation_status=operation['status'],
            operation_disposition=('PASS_NATIVE_OPERATION_INFRASTRUCTURE_REPLAY_PENDING'
                                   if overall_pass else 'FAIL_NATIVE_OPERATION_OR_INCOMPLETE_INFRASTRUCTURE'),
            boundary_pass=boundary_pass, actual_operation=operation, launcher_result=launcher,
            frozen_package=package_id,
            retrieval=dict(files=len(expected_names), indexed_files=len(receipt),
                           inventory_returned_bytes=inventory['returned_bytes'],
                           excluded_files=excluded, excluded_reason_counts=dict(Counter(e['exclusion_reason'] for e in excluded.values())),
                           archive_identity=identity(launch / 'returned.tar.gz')),
            resources=resources, sdk=sdk, trace_state=traces, simulator_log=simlog,
            process_records=processes,
            process_owners=owners,
            static_elf=dict(status=rechecked['status'],
                            stored_compute_images=rechecked['stored_compute_images'],
                            stored_all_images=rechecked['stored_all_images'],
                            total_postruntime_elf_files=rechecked['total_postruntime_elf_files'],
                            max_low_memory_end=rechecked['max_low_memory_end'],
                            static_headroom_bytes=49152-rechecked['max_low_memory_end'],
                            generated_auxiliaries=[{key: a[key] for key in (
                                'file', 'bytes', 'sha256', 'allocated_section_bytes', 'load_file_bytes', 'load_memory_bytes',
                                'filesz_gt_memsz_program_headers', 'loader_semantics_validated', 'sram_fit_claim')}
                                for a in rechecked['generated_auxiliaries']]),
            host_stage_counts=stage_counts, last_host_stage=stages[-1],
            completed_call_validation_files=validations,
            raw_capture_files=sorted(p.name for p in (evidence / 'runtime-output/raw').glob('*.npz')),
            absent_final_files=missing_artifacts,
            pins={name: identity(HERE / name) for name in (
                'launch_tiny.py', 'remote_runner.py', 'elf_gate.py', 'simulator_driver.py',
                'infra_review/inspect_infrastructure.py', 'package-v1/manifest.json',
                'launch-v1/status.json', 'launch-v1/transport-status.json',
                'device-evidence-v1/retrieval_manifest.json', 'device-evidence-v1/preserved_inventory.json',
                'device-evidence-v1/operation.json', 'device-evidence-v1/memory.json',
                'device-evidence-v1/logs/runtime.stderr', 'device-evidence-v1/logs/runtime.status.json',
                'device-evidence-v1/bootstrap-runner-status.json', 'device-evidence-v1/trace-state.json',
                'device-evidence-v1/sim.log') if (HERE/name).is_file()},
            limitations=[
                'The actual operation and process predicates determine the reported disposition; integrity alone is not a native-operation pass.',
                'Process termination is the saved post-cleanup non-zombie process-group census, not a new remote census or global VM process proof.',
                'Static fit is only for the recorded original ELF files; generated auxiliary loader/SRAM semantics remain unverified.',
                'No numerical raw arrays were loaded; per-call protocol labels are reported, not independently numerically validated.',
                'Command wait budgets are checked with21seconds bounded TERM/KILL/reap allowance; wall durations are orchestration, not device performance.',
                'Host stage logs and file presence alone establish neither complete native execution nor any kernel deadlock or arithmetic cause.'])
        guard()
    except BaseException as exc:
        report['error'] = repr(exc)
        raise
    finally:
        with (args.output / 'result.json').open('x', encoding='utf8') as handle:
            json.dump(report, handle, indent=2, allow_nan=False)
        print(json.dumps({key: report[key] for key in ('status', 'error') if key in report}, indent=2))
    return 0 if report.get('overall_operation_pass') else 2


if __name__ == '__main__':
    raise SystemExit(main())
