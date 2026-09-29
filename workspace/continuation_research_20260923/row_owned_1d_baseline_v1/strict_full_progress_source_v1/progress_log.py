"""Read bounded QFP root markers. This is control-flow evidence, never qualification."""
import argparse
import hashlib
import io
import json
import math
from pathlib import Path
import re
import struct

MAX_BYTES = 1024 * 1024
MAX_LINE = 2048
MAX_MARKERS = 1603
CANDIDATE_SHA256 = '2ede9d492115489fcdb305f2d231a308eccaf02d67f3a30dae22aa93824a7681'
MARKER = re.compile(r'QFP R ([1-9]) ([0-9]+)$')
CYCLE = re.compile(r'^@([0-9]+)(?:\s|$)')
NAMES = {1:'cold_start_after_clock', 2:'H_launch_before_start_operator',
         3:'H_callback_after_protocol_checks', 4:'completed_update',
         5:'checkpoint_branch', 6:'checkpoint_eta_low16', 7:'checkpoint_eta_high16',
         8:'terminal_requested', 9:'terminal_pre_unblock'}
DECISIONS = ('restart', 'online_candidate', 'iteration_cap', 'zero_rhs_nonacceptance')


class EvidenceError(ValueError):
    pass


def need(condition, message):
    if not condition:
        raise EvidenceError(message)


def read_markers(stream):
    digest, total, lines, found = hashlib.sha256(), 0, 0, []
    while True:
        raw = stream.readline(MAX_LINE + 1)
        if not raw:
            break
        total += len(raw); lines += 1; digest.update(raw)
        need(total <= MAX_BYTES, 'Log byte bound exceeded')
        need(len(raw) <= MAX_LINE, 'Log line bound exceeded')
        need(raw.endswith(b'\n'), 'Incomplete final line; retain raw evidence')
        try:
            line = raw.decode('utf-8').rstrip('\r\n')
        except UnicodeDecodeError as error:
            raise EvidenceError('Invalid UTF-8 log') from error
        if 'QFP' not in line:
            continue
        need(line.count('QFP') == 1, 'Multiple QFP tokens in one line')
        match, cycle = MARKER.fullmatch(line[line.index('QFP'):]), CYCLE.match(line)
        need(match is not None and cycle is not None, 'Invalid QFP grammar or cycle prefix')
        event, value, tick = int(match[1]), int(match[2]), int(cycle[1])
        need(value <= 65535 and tick < 2**64, 'Marker integer out of bounds')
        found.append(dict(line=lines, cycle=tick, event=event, name=NAMES[event], value=value))
        need(len(found) <= MAX_MARKERS, 'Marker count bound exceeded')
    return found, dict(bytes=total, lines=lines, sha256=digest.hexdigest())


def parse_stream(stream):
    markers, identity = read_markers(stream)
    stages, updates, checkpoints = [], [], []
    startup = terminal_request = terminal = active = None
    waiting = None
    eta_low = eta_bits = None
    last_cycle = -1
    for m in markers:
        event, value, cycle = m['event'], m['value'], m['cycle']
        need(cycle >= last_cycle, 'Reversed cycle order from the single root PE')
        last_cycle = cycle
        need(terminal is None, 'Marker after terminal pre-unblock')
        if event == 1:
            need(startup is None and not stages and value == 5, 'Duplicate or invalid cold ABI5 start')
            startup = m
            continue
        need(startup is not None, 'Missing initial cold-start marker')
        if terminal_request is not None:
            need(event == 9, 'Only final consensus may follow terminal request')
        if event == 2:
            epoch, mode = divmod(value, 2)
            need(active is None and 1 <= epoch <= 400 and epoch == len(stages)+1,
                 'Nonsequential, overlapping or out-of-range H launch')
            need(waiting in (None, 'after_update', 'after_restart'), 'H launch before required update/checkpoint events')
            if waiting == 'after_restart':
                need(mode == 0, 'A restart must resume with Hp')
            if waiting == 'after_update' and (len(updates) % 16 == 0 or len(updates) == 200):
                need(mode == 1, 'Periodic/cap update must enter Hq')
            if not stages and mode == 1:
                need(not updates, 'Initial Hq is only the zero-RHS path')
            stage = dict(epoch=epoch, logical_mode=mode, product='Hp' if mode == 0 else 'Hq',
                         entered_cycle=cycle, callback_cycle=None, instrumented_cycle_span=None)
            stages.append(stage); active = stage; waiting = None
        elif event == 3:
            epoch, mode = divmod(value, 2)
            need(active is not None and (epoch, mode) == (active['epoch'],active['logical_mode']),
                 'Unmatched H callback')
            active['callback_cycle'] = cycle
            active['instrumented_cycle_span'] = cycle-active['entered_cycle']
            waiting = 'await_update' if mode == 0 else 'await_eta_low'
            active = None
        elif event == 4:
            need(active is None and waiting == 'await_update' and value == len(updates)+1 and value <= 200,
                 'Nonsequential or misplaced completed-update marker')
            updates.append(dict(update=value, cycle=cycle)); waiting = 'after_update'
        elif event == 6:
            need(active is None and waiting == 'await_eta_low', 'Misplaced eta low word')
            eta_low = value; waiting = 'await_eta_high'
        elif event == 7:
            need(waiting == 'await_eta_high', 'Misplaced eta high word')
            eta_bits = eta_low | (value << 16)
            magnitude = eta_bits & 0x7fffffff
            eta = struct.unpack('<f', struct.pack('<I', eta_bits))[0]
            need(math.isfinite(eta) and eta >= 0 and (magnitude == 0 or magnitude >= 0x00800000),
                 'Checkpoint eta violates admitted finite-normal/zero policy')
            waiting = 'await_decision'
        elif event == 5:
            count, decision = divmod(value, 4)
            need(waiting == 'await_decision' and count == len(checkpoints)+1 and count <= 200,
                 'Nonsequential or misplaced checkpoint branch')
            need(count == sum(s['logical_mode'] == 1 and s['callback_cycle'] is not None for s in stages),
                 'Checkpoint/Hq callback count mismatch')
            if decision == 1:
                strict = struct.unpack('<f',struct.pack('<f',5e-7))[0]
                need(eta <= strict, 'Online-candidate branch contradicts captured eta')
            if decision == 2:
                need(len(updates) == 200, 'Cap branch before 200 completed updates')
            if decision == 3:
                need(not updates, 'Zero-RHS branch after an update')
            checkpoints.append(dict(checkpoint=count, completed_updates=len(updates), cycle=cycle,
                                    decision=DECISIONS[decision], decision_code=decision,
                                    eta_bits=eta_bits, eta=eta))
            waiting = 'after_restart' if decision == 0 else 'await_terminal'
            eta_low = eta_bits = None
        elif event == 8:
            need(active is None and 1 <= value <= 4, 'Terminal request overlaps H or has invalid reason')
            need(waiting not in ('await_eta_high','await_decision'), 'Terminal request splits the uninterrupted eta/decision markers')
            if waiting == 'await_terminal':
                need(value == {1:1,2:2,3:4}[checkpoints[-1]['decision_code']], 'Immediate terminal request contradicts selected branch')
            if value != 3:
                need(waiting == 'await_terminal' and checkpoints, 'Non-error terminal lacks checkpoint decision')
                need({1:1,2:2,4:3}[value] == checkpoints[-1]['decision_code'], 'Terminal/decision mismatch')
            terminal_request = m
        elif event == 9:
            need(terminal_request is not None and 1 <= value <= 4, 'Missing terminal request or invalid final reason')
            need(value in (terminal_request['value'],3), 'Final reason must agree or report consensus error')
            terminal = m
    if terminal:
        classification = 'TERMINAL_PRE_UNBLOCK_OBSERVED'
    elif terminal_request:
        classification = 'TERMINAL_CONSENSUS_PENDING'
    elif active:
        classification = 'H_CALLBACK_NOT_YET_OBSERVED'
    elif startup:
        classification = 'PARTIAL_ROOT_PROGRESS'
    else:
        classification = 'NO_QFP_MARKERS'
    return dict(schema='strict-full-QFP-log-evidence-v1', status='PASS_PROGRESS_LOG_SYNTAX_ONLY',
                classification=classification, source_candidate_sha256=CANDIDATE_SHA256,
                log_identity=identity, marker_count=len(markers), last_marker=markers[-1] if markers else None,
                startup=startup, H_stages=stages, active_H=active, completed_updates=updates,
                checkpoints=checkpoints, waiting_for=waiting, terminal_requested=terminal_request,
                terminal_pre_unblock=terminal,
                observed_counts=dict(H_launches=len(stages), H_callbacks=sum(s['callback_cycle'] is not None for s in stages),
                                     Hp_callbacks=sum(s['logical_mode']==0 and s['callback_cycle'] is not None for s in stages),
                                     Hq_callbacks=sum(s['logical_mode']==1 and s['callback_cycle'] is not None for s in stages),
                                     updates=len(updates), checkpoints=len(checkpoints)),
                native_execution_proven=False, numerical_acceptance=False, readback_proven=False,
                performance_claimed=False, deadlock_proven=False, instrumentation_overhead_unmeasured=True,
                source_binding_is_expected_schema_not_receipt_authentication=True)


def parse_bytes(raw):
    return parse_stream(io.BytesIO(raw))


def main():
    ap=argparse.ArgumentParser();ap.add_argument('log',type=Path);args=ap.parse_args()
    try:
        need(args.log.is_file() and not args.log.is_symlink(), 'Expected regular existing log')
        with args.log.open('rb') as stream:
            result=parse_stream(stream)
    except (EvidenceError,OSError) as error:
        print(json.dumps(dict(status='FAIL_PROGRESS_LOG_EVIDENCE',error=str(error),
                              numerical_acceptance=False,performance_claimed=False)))
        return 2
    print(json.dumps(result,indent=2,sort_keys=True,allow_nan=False));return 0


if __name__ == '__main__':
    raise SystemExit(main())
