"""Explicit diagnostic-delivery closure; no canonical receipt and no scientific pass."""
import copy


def call_guard(arguments):
    reply = subprocess.run(['sudo', '-n', '/usr/bin/python3',
        '/opt/waferqeq-vm-guard/v1/guard.py'] + arguments, capture_output=True, timeout=20)
    need(len(reply.stdout) <= MAX_MANIFEST and len(reply.stderr) <= 65536, 'Bounded guard reply')
    need(reply.returncode == 0, 'Guard command returned failure: '+repr(arguments))
    value = loads(reply.stdout)
    need(value['dry_run'] is False and value['would_request_poweroff'] is False, 'No poweroff request')
    return value


def cancellation_is_confirmed(value):
    state = value['state']
    return (value['dry_run'] is False and value['would_request_poweroff'] is False
        and state['requested'] is False and state['deadline_uptime'] is None and state['phase'] == 'idle')


def received_then_cancel(before, digest, result):
    """Exactly one receive attempt and one unconditional bounded cancel attempt.

    No output goes to the SSH channel here. Defer disconnect/termination signals
    through this at-most40-second section; the child guard outputs are captured.
    """
    expected_jobs = copy.deepcopy(before['jobs'])
    expected_jobs[JOB].update(phase='received', receipt_sha256=digest)
    result['expected_jobs'] = expected_jobs
    deferred = {signal.SIGHUP, signal.SIGINT, signal.SIGTERM, signal.SIGALRM}
    old_mask = signal.pthread_sigmask(signal.SIG_BLOCK, deferred)
    try:
        try:
            result['received_attempted'] = True
            value = call_guard(['received', JOB, '--receipt', digest])
            result['received_reply'] = value
            need(value['state']['boot_id'] == BOOT and value['state']['jobs'] == expected_jobs
                 and value['state']['requested'] is True, 'Only exact diagnostic receipt transition')
            result['received_reply_validated'] = True
        except BaseException as exc:
            result['errors'].append('received: '+repr(exc))
        finally:
            # This is independent of received returncode, JSON parsing and reply validation.
            try:
                result['cancel_attempted'] = True
                cancelled = call_guard(['cancel'])
                result['cancel_reply'] = cancelled
                result['cancellation_confirmed'] = cancellation_is_confirmed(cancelled)
                need(result['cancellation_confirmed'], 'Cancellation must leave VM unarmed')
                need(cancelled['state']['boot_id'] == BOOT
                     and cancelled['state']['jobs'] in (before['jobs'], expected_jobs),
                     'Cancellation preserves original or exactly acknowledged job ledger')
                result['exact_failed_job_received'] = cancelled['state']['jobs'] == expected_jobs
            except BaseException as exc:
                result['errors'].append('cancel: '+repr(exc))
    finally:
        # A deferred signal may now raise; cancellation has already been attempted.
        signal.pthread_sigmask(signal.SIG_SETMASK, old_mask)


def closure_main(raw, digest):
    result = dict(status='FAIL_EXPLICIT_FAILURE_DELIVERY_CLOSURE', job=JOB,
        diagnostic_manifest_sha256=digest, original_transport_status='FAIL_TRANSPORT',
        original_operation_status='FAIL_RUNTIME', original_runtime_returncode=-9,
        original_guard_exit_code=120, canonical_receipt_created=False,
        numerical_acceptance_claimed=False, compiler_invocations=0, runtime_sessions=0,
        original_namespace_writes=0, automatic_retry=False, received_attempted=False,
        received_reply_validated=False, cancel_attempted=False, cancellation_confirmed=False,
        exact_failed_job_received=False, errors=[])

    def interrupted(number, frame):
        raise RuntimeError('Closure interrupted by signal '+str(number))

    for number in (signal.SIGHUP, signal.SIGINT, signal.SIGTERM, signal.SIGALRM):
        signal.signal(number, interrupted)
    signal.alarm(120)
    try:
        need(item(raw)['sha256'] == digest, 'Exact independently delivered diagnostic bytes')
        report = loads(raw)
        need(report['schema'] == SCHEMA and report['status'] == 'FAILURE_EVIDENCE_DELIVERY_ONLY'
             and report['job'] == JOB and report['namespace'] == NAMESPACE
             and report['instance'] == INSTANCE and report['boot_id'] == BOOT
             and report['original_guard_exit_code'] == 120 and report['original_runtime_returncode'] == -9
             and report['original_operation_status'] == 'FAIL_RUNTIME'
             and report['canonical_receipt_present'] is False and report['terminal_result_present'] is False
             and report['numerical_acceptance_claimed'] is False and report['guard_transition_performed'] is False,
             'Diagnostic failure delivery only, with unchanged exits')
        need(os.getuid() == 1000 and Path('/sys/devices/virtual/dmi/id/board_asset_tag').read_text().strip() == INSTANCE,
             'Exact original host')
        root = Path(NAMESPACE)
        need(check_root(root) == report['root_identity'], 'Preserved failed namespace identity')
        census()
        before = guard_status()  # Pinned guard, --dry-run only; validates awaiting exit120.
        need(before == report['guard_after'] == report['guard_before'], 'Whole guard ledger unchanged since delivery')
        expected_inventory = (report['files'], report['excluded_temporary_metadata'], report['file_metadata'])
        need(inventory(root) == expected_inventory, 'All delivered original bytes and exclusions remain unchanged')
        records = {}
        for name, pin in report['expected']['failure_records'].items():
            value = regular(root, name, MAX_MANIFEST)
            need(item(value) == pin, 'Exact failure record at closure')
            records[name] = loads(value)
        validate_failure(records['operation.json'], records['logs/runtime.status.json'], records['logs/runtime.owner.json'])
        census()
        # No stdout is emitted before this function has unconditionally attempted cancellation.
        received_then_cancel(before, digest, result)
        need(not result['errors'] and result['received_reply_validated']
             and result['cancellation_confirmed'] and result['exact_failed_job_received'], 'Complete exact failure closure')
        need(inventory(root) == expected_inventory and check_root(root) == report['root_identity'],
             'Original files and absence of canonical receipt preserved after closure')
        census()
        result.update(status='PASS_EXPLICIT_FAILURE_DELIVERY_CLOSED', other_jobs_unchanged=True,
            original_files_unchanged=True, live_compute_after=[], final_shutdown_requested=False,
            final_deadline_uptime=None, guard_exit_code_preserved=120)
    except BaseException as exc:
        result['errors'].append('closure: '+repr(exc))
    finally:
        signal.alarm(0)
    print(json.dumps(result, indent=2, allow_nan=False), flush=True)


if __name__ == '__main__':
    closure_main(_DIAGNOSTIC_RAW, _DIAGNOSTIC_SHA)
