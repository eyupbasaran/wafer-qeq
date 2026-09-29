"""Read-only final diagnostic summary; refuses unfinished or unbound evidence."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import statistics
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
CONTROL = HERE / 'runtime_control_v1'
JOB = 'qeq-checkpoint-trace2-runtime-v1-20260922'
PARSER_SHA = '21fdba71aadc6b13838d6309dda99b699f9690c23b6826b1c77af521b29572b7'
MAX_FILE = 1024 * 1024
MAX_LINE = 2048


def need(ok, message):
    if not ok:
        raise ValueError(message)


def identity(raw):
    return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def bounded(path):
    path = Path(path)
    before = path.lstat()
    need(stat.S_ISREG(before.st_mode) and not path.is_symlink(), 'Regular evidence file required')
    need(before.st_size <= MAX_FILE, 'Evidence file exceeds 1 MiB bound')
    with path.open('rb') as stream:
        opened = os.fstat(stream.fileno())
        need((opened.st_dev, opened.st_ino) == (before.st_dev, before.st_ino), 'Evidence identity changed')
        raw = stream.read(MAX_FILE)
        after = os.fstat(stream.fileno())
    final = path.lstat()
    need((before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns)
         == (final.st_dev, final.st_ino, final.st_size, final.st_mtime_ns)
         and len(raw) == after.st_size == before.st_size, 'Evidence changed during final-only read')
    return raw


def decode(raw):
    def pairs(items):
        result = {}
        for key, value in items:
            need(key not in result, 'Duplicate JSON key')
            result[key] = value
        return result
    def bad_constant(value):
        raise ValueError('Non-finite JSON constant: ' + value)
    return json.loads(raw, object_pairs_hook=pairs, parse_constant=bad_constant)


def final_inputs(control=CONTROL):
    control = Path(control)
    # This file is written only at the end of the pipeline. Never use live stdout.
    pipeline = decode(bounded(control/'pipeline-result.json'))
    need(pipeline.get('status') == 'PASS_TRACE_DIAGNOSTIC_EVIDENCE_ONLY'
         and pipeline.get('results_acknowledged') is True, 'Complete acknowledged diagnostic pipeline required')
    retrieval = decode(bounded(control/'runtime-v1/result.json'))
    ack = decode(bounded(control/'acknowledgement-v1/result.json'))
    root = control/'runtime-v1/retrieved'
    receipt_raw = bounded(root/'retrieval-manifest.json')
    receipt_sha = identity(receipt_raw)['sha256']
    receipt = decode(receipt_raw)
    need(retrieval.get('status') == 'PASS_COMPLETE_RETRIEVAL' and retrieval.get('returncode') == 0
         and retrieval.get('job') == JOB and receipt.get('job') == JOB, 'Exact completed runtime retrieval')
    need(ack.get('status') == 'PASS_EXACT_RECEIPT_ACKNOWLEDGED' and ack.get('returncode') == 0
         and ack.get('ssh_known_terminated') is True and ack.get('remote_completion_confirmed') is True
         and ack.get('job') == JOB, 'Confirmed exact receipt acknowledgement')
    need(all(value.get('receipt_sha256') == receipt_sha for value in (pipeline, retrieval, ack)),
         'Receipt identity must bind pipeline, retrieval and acknowledgement')
    need(receipt.get('guard_phase') == 'awaiting_results' and receipt.get('shutdown_armed') is False,
         'Closed runtime receipt guard state')
    need(receipt.get('returncode') == retrieval.get('operation_returncode')
         == ack.get('acknowledged_operation_returncode'), 'Operation returncode custody')
    used = {}
    for name in ('sim.log', 'operation.json', 'logs/runtime.status.json'):
        raw = bounded(root/name)
        need(receipt.get('files', {}).get(name) == identity(raw), 'Retained file receipt mismatch: ' + name)
        used[name] = raw
    operation = decode(used['operation.json'])
    runtime = decode(used['logs/runtime.status.json'])
    need(operation == pipeline.get('operation') == retrieval.get('operation'), 'Exact operation outcome binding')
    need(operation.get('known_terminated') is True and runtime.get('known_terminated') is True,
         'Known runtime process termination required')
    need(operation.get('compile_invocations') == 0 and operation.get('runtime_sessions_requested') == 1
         and operation.get('H_applications_max') == 3 and operation.get('automatic_retry') is False,
         'Exact one-session three-H diagnostic scope')
    need(operation.get('runtime_returncode') == runtime.get('returncode')
         and ack.get('acknowledged_operation_status') == operation.get('status')
         and ack.get('acknowledged_runtime_sessions') == 1, 'Runtime outcome acknowledgement binding')
    parser_raw = bounded(HERE/'trace_evidence.py')
    need(identity(parser_raw)['sha256'] == PARSER_SHA, 'Pinned v2 trace parser')
    preparation = decode(bounded(control/'preparation.json'))
    need(preparation['provenance']['trace_parser'] == identity(parser_raw), 'Prepared parser identity')
    scope = {'__name__': 'final_summary_pinned_parser', '__file__': str(HERE/'trace_evidence.py')}
    exec(compile(parser_raw, scope['__file__'], 'exec'), scope)
    evidence_raw = bounded(control/'trace-evidence.json')
    evidence = decode(evidence_raw)
    regenerated = scope['parse_bytes'](used['sim.log'])
    need(evidence == regenerated and evidence.get('status') == 'PASS_LOG_EVIDENCE_ONLY',
         'Saved final trace evidence must equal receipt-bound log parse')
    need(pipeline.get('trace_evidence_status') == evidence['status']
         and pipeline.get('trace_classification') == evidence['classification']
         and pipeline.get('trace_marker_count') == evidence['marker_count'] and evidence['marker_count'] > 0,
         'Pipeline trace result binding')
    need(all(evidence.get(key) is False for key in ('numerical_correctness_proven',
         'full_solver_qualified', 'uninstrumented_performance_proven', 'deadlock_proven')),
         'Diagnostic-only interpretation required')
    return dict(evidence=evidence, log=used['sim.log'], operation=operation, runtime=runtime,
                receipt_sha256=receipt_sha, trace_evidence_identity=identity(evidence_raw),
                checked_files={name: identity(raw) for name, raw in used.items()})


def log_cycle_observations(raw):
    need(len(raw) <= MAX_FILE, 'Simulator log size bound')
    maximum = terminal = None
    for line in raw.splitlines(keepends=True):
        need(len(line) <= MAX_LINE and line.endswith(b'\n'), 'Bounded complete simulator log lines')
        text = line.decode('utf-8')
        match = re.match(r'^@([0-9]+)(?:\s|$)', text)
        if match is None:
            continue
        cycle = int(match.group(1))
        need(cycle < 2**64, 'Simulator cycle bound')
        maximum = cycle if maximum is None else max(maximum, cycle)
        if ('Stopping due to signal ' in text or 'No data movement in the last ' in text
                or ('Simulation used ' in text and 'cycles=' in text)):
            terminal = cycle if terminal is None else max(terminal, cycle)
    return dict(max_logged_global_cycle=maximum, terminal_log_cycle=terminal)


def metrics(evidence, log):
    stages = {row['epoch']: row for row in evidence['H_stages']}
    ordinary = stages.get(1)
    hq = stages.get(2)
    h0_span = (ordinary['exited_cycle'] - ordinary['entered_cycle']
               if ordinary and ordinary['exited'] else None)
    ready = evidence['Q_READY_observation']
    hq_ready_span = ready['cycle'] - hq['entered_cycle'] if hq and ready else None
    durations = []
    row_states = {'unobserved': []}
    observed = set()
    for row in evidence['carry_rows']:
        observed.add(row['row'])
        events = [event for event in row['events'] if event['column'] == 0]
        if len(events) == 2 and [event['event'] for event in events] == [1, 2]:
            durations.append(dict(row=row['row'], cycles=events[1]['cycle']-events[0]['cycle']))
        last = row['last_event']
        key = last['name'] + '@' + str(last['column'])
        row_states.setdefault(key, []).append(row['row'])
    row_states['unobserved'] = [row for row in range(30) if row not in observed]
    values = [row['cycles'] for row in durations]
    clocks = log_cycle_observations(log)
    pending_span = None
    if hq and not hq['exited'] and clocks['terminal_log_cycle'] is not None:
        need(clocks['terminal_log_cycle'] >= hq['entered_cycle'], 'Terminal cycle before Hq launch')
        pending_span = clocks['terminal_log_cycle'] - hq['entered_cycle']
    return dict(initial_Hp_launch_to_callback_cycles=h0_span,
                Hq_launch_to_root_Q_READY_cycles=hq_ready_span,
                C0_compute_entry_to_exit_cycles=dict(observed_rows=len(values),
                    min=min(values) if values else None, median=statistics.median(values) if values else None,
                    max=max(values) if values else None),
                C0_completed_rows=[row['row'] for row in durations],
                sample_progress_counts={key: len(rows) for key, rows in row_states.items()},
                rows_by_last_sample=row_states,
                all_30_rows_sampled_carry_complete=evidence['all_30_rows_sampled_carry_complete'],
                global_cycle_observations=clocks,
                pending_Hq_launch_to_terminal_log_cycle_span=pending_span,
                pending_Hq_span_scope='Observed outstanding launch interval only; includes wrapper, computation, communication, waiting and instrumentation. Not pure Hq arithmetic or validated native performance.',
                root_last_event=evidence['root_last_event'], terminal_reason=evidence['terminal_reason'])


def summarize(control=CONTROL):
    source = final_inputs(control)
    return dict(status='PASS_CLOSED_TRACE_DIAGNOSTIC_SUMMARY', provisional=False,
                runtime_operation_status=source['operation']['status'],
                runtime_timeout=source['runtime'].get('timeout'),
                runtime_returncode=source['runtime']['returncode'],
                trace_classification=source['evidence']['classification'],
                receipt_sha256=source['receipt_sha256'], parser_sha256=PARSER_SHA,
                trace_evidence_identity=source['trace_evidence_identity'],
                used_receipt_files_reverified=source['checked_files'],
                custody_scope='Completed retrieval and acknowledgement records checked; receipt and all summary-input files rehashed. Unused compiled files are not rehashed by this summary.',
                diagnostic_metrics=metrics(source['evidence'], source['log']),
                numerical_correctness_proven=False, full_solver_qualified=False,
                native_performance_claimed=False, deadlock_proven=False,
                interpretation='All spans are instrumented control-boundary observations. H-done is callback entry before validation; terminal markers precede unblock. Missing later markers do not prove a deadlock, and progress on some rows does not certify the entire path.')


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--control', type=Path, default=CONTROL)
    args = ap.parse_args()
    try:
        result = summarize(args.control)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        result = dict(status='FAIL_FINAL_TRACE_SUMMARY', error=str(exc),
                      numerical_correctness_proven=False, native_performance_claimed=False,
                      deadlock_proven=False)
    print(json.dumps(result, indent=2, allow_nan=False))
    return 0 if result['status'] == 'PASS_CLOSED_TRACE_DIAGNOSTIC_SUMMARY' else 2


if __name__ == '__main__':
    raise SystemExit(main())
