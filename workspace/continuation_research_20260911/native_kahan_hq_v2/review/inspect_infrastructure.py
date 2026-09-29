"""Read-only saved transport/process/ELF audit; no SDK, network, or array loads."""
import argparse
from collections import Counter
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import tarfile

HERE = Path(__file__).resolve().parents[1]
EXPECTED_PACKAGE = dict(bytes=93434, sha256='780e0815a01ae884e193801a1f8c869b36f9d4642125f205ae3ad894e5e9d8e7')
ELF_PARSER_SHA = '49df3b3eaf1e47b7933bd6ad32165ce3614421e932f6b7c0f27b308e6accfa21'


def identity(path):
    data = path.read_bytes()
    return dict(bytes=len(data), sha256=hashlib.sha256(data).hexdigest())


def read(path):
    return json.loads(path.read_text(encoding='utf8'))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    evidence = HERE / 'device-evidence-v1'
    package = HERE / 'package-v1'
    launch = HERE / 'launch-v1'
    report = dict(status='FAIL_INFRASTRUCTURE_AUDIT', network_actions=0,
                  compiler_invocations=0, simulator_sessions=0, numerical_array_loads=0)
    try:
        package_id = identity(package / 'package.tar.gz')
        require(package_id == EXPECTED_PACKAGE == read(package / 'identity.json'), 'Frozen package identity')
        frozen = read(package / 'manifest.json')
        require(frozen == read(evidence / 'package_manifest.json'), 'Frozen/returned package manifest equality')
        for name, entry in frozen['files'].items():
            require(identity(evidence / name) == entry, 'Packaged returned file identity: ' + name)

        receipt = read(evidence / 'retrieval_manifest.json')
        expected_names = set(receipt) | {'retrieval_manifest.json'}
        actual_names = {p.relative_to(evidence).as_posix() for p in evidence.rglob('*') if p.is_file()}
        require(actual_names == expected_names, 'Exact saved retrieval file closure')
        for name, entry in receipt.items():
            require(identity(evidence / name) == entry, 'Saved retrieval hash: ' + name)
        with tarfile.open(launch / 'returned.tar.gz', 'r:gz') as archive:
            members = archive.getmembers()
            require(len(members) == len(expected_names) and {m.name for m in members} == expected_names,
                    'Returned archive unique exact closure')
            for member in members:
                require(member.isfile(), 'Regular returned archive member')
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

        require(identity(HERE / 'elf_gate.py')['sha256'] == ELF_PARSER_SHA
                == frozen['files']['elf_gate.py']['sha256'], 'Reviewed parser source identity')
        spec = importlib.util.spec_from_file_location('reviewed_elf_gate', HERE / 'elf_gate.py')
        elf = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = elf
        spec.loader.exec_module(elf)
        memory = read(evidence / 'memory.json')
        rechecked = elf.recheck(evidence / 'build', memory, gate['params'])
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
        expected_artifacts = ('result.json', 'capture.json', 'raw/matrix-after.npz')
        missing_artifacts = [name for name in expected_artifacts
                             if not (evidence / 'runtime-output' / name).is_file()]
        def clean_command(record):
            return (record['status'] == 'PASS_COMMAND' and record['returncode'] == 0
                    and record['known_terminated'] is True and record['termination'] is None
                    and not any(record[name] for name in ('timeout', 'trace_limit_exceeded',
                        'simlog_limit_exceeded', 'monitor_error', 'spawn_error', 'descendants_after_leader_exit')))
        transport = processes['transport']
        bootstrap = processes['bootstrap']
        boundary_pass = dict(
            transport=(transport['returncode'] == 0 and transport['known_terminated'] is True
                       and not transport['timeout'] and not transport['errors']),
            bootstrap=(bootstrap['returncode'] == 0 and bootstrap['known_terminated'] is True
                       and not bootstrap['outer_timeout'] and not bootstrap['errors']
                       and not bootstrap['owned_group_cleanup'] and 'runner_cleanup' not in bootstrap),
            compile=clean_command(processes['compile']), runtime=clean_command(processes['runtime']),
            final_artifacts_present=not missing_artifacts)
        expected_status = gate['result_contract']['status']
        overall_pass = (all(boundary_pass.values()) and operation['status'] == expected_status
                        and launcher['status'] == 'PASS_NATIVE_OPERATION_RETURNED_REPLAY_PENDING')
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
            resources=resources, sdk=sdk, trace_state=traces,
            process_records=processes,
            process_owners={label: read(evidence / ('logs/' + label + '.owner.json')) for label in ('compile', 'runtime')},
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
                'review/inspect_infrastructure.py', 'package-v1/manifest.json',
                'launch-v1/status.json', 'launch-v1/transport-status.json',
                'device-evidence-v1/retrieval_manifest.json', 'device-evidence-v1/preserved_inventory.json',
                'device-evidence-v1/operation.json', 'device-evidence-v1/memory.json',
                'device-evidence-v1/logs/runtime.stderr', 'device-evidence-v1/logs/runtime.status.json',
                'device-evidence-v1/bootstrap-runner-status.json', 'device-evidence-v1/trace-state.json',
                'device-evidence-v1/sim.log')},
            limitations=[
                'The actual operation and process predicates determine the reported disposition; integrity alone is not a native-operation pass.',
                'Process termination is the saved post-cleanup non-zombie process-group census, not a new remote census or global VM process proof.',
                'Static fit is for the 78 original ELF files; generated auxiliary loader/SRAM semantics remain unverified.',
                'No numerical raw arrays were loaded; per-call protocol labels are reported, not independently numerically validated.',
                'Host stage logs and file presence alone establish neither complete native execution nor any kernel deadlock or arithmetic cause.'])
    except BaseException as exc:
        report['error'] = repr(exc)
        raise
    finally:
        with (args.output / 'result.json').open('x', encoding='utf8') as handle:
            json.dump(report, handle, indent=2, allow_nan=False)
        print(json.dumps({key: report[key] for key in ('status', 'error') if key in report}, indent=2))


if __name__ == '__main__':
    main()
