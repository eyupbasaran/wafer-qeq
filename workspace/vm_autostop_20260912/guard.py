#!/usr/bin/python3
"""Explicit-job EC2 autostop guard. Stdlib only; fail closed on uncertainty."""
import argparse
import copy
import datetime
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time

BASE = Path('/var/lib/waferqeq-vm-guard')
INSTANCE = 'i-05427334d0e0bf830'
DELAY = 1800
ID = re.compile(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,79}\Z')
SHA = re.compile(r'[0-9a-f]{64}\Z')


def need(ok, message):
    if not ok:
        raise ValueError(message)


def initial(boot):
    return dict(schema=1, boot_id=boot, requested=False, deadline_uptime=None,
                phase='idle', reason='not_armed', jobs={}, manual_receipt=None)


def transition(original, config, boot, now, busy, action='tick', values=None):
    """Pure state machine, including dry-run simulation in unit tests."""
    s = copy.deepcopy(original)
    v = values or {}
    need(s['schema'] == 1 and isinstance(s['jobs'], dict), 'Invalid guard state')
    if s['boot_id'] != boot:
        s.update(boot_id=boot, requested=False, deadline_uptime=None,
                 phase='idle', reason='reboot_disarmed')
        for job in s['jobs'].values():
            if job['phase'] == 'active':
                job['phase'] = 'interrupted'
    need(s['phase'] != 'poweroff_requested' or action == 'status',
         'Poweroff already requested; this guard cannot revoke an OS shutdown')
    if action == 'begin':
        name = v['job']
        need(bool(ID.fullmatch(name)) and name not in s['jobs'], 'Unique safe job ID required')
        need(len(s['jobs']) < 1000, 'Job ledger full; explicit maintenance required')
        s['jobs'][name] = dict(phase='active', boot_id=boot, exit_code=None, receipt_sha256=None)
        s.update(requested=False, deadline_uptime=None, phase='idle', reason='job_started')
    elif action == 'finish':
        job = s['jobs'][v['job']]
        need(job['phase'] in ('active', 'interrupted'), 'Job is not active/interrupted')
        job.update(phase='awaiting_results', exit_code=v['exit_code'])
        s.update(requested=False, deadline_uptime=None, phase='idle', reason='results_not_acknowledged')
    elif action == 'received':
        job = s['jobs'][v['job']]
        need(job['phase'] == 'awaiting_results', 'Finish the job before acknowledging retrieval')
        need(bool(SHA.fullmatch(v['receipt'])), 'SHA-256 retrieval receipt required')
        job.update(phase='received', receipt_sha256=v['receipt'])
        s.update(requested=True, deadline_uptime=None, reason='results_acknowledged')
    elif action == 'arm':
        need(bool(SHA.fullmatch(v['receipt'])), 'SHA-256 retrieval receipt required')
        need(all(j['phase'] == 'received' for j in s['jobs'].values()), 'Outstanding job or results')
        s.update(requested=True, deadline_uptime=None, manual_receipt=v['receipt'], reason='manual_arm')
    elif action == 'cancel':
        s.update(requested=False, deadline_uptime=None, phase='idle', reason='cancelled')
    else:
        need(action in ('tick', 'status'), 'Unknown action')
    if action == 'status':
        return s, False
    if not s['requested']:
        return s, False
    blockers = []
    if config.get('shutdown_behavior') != 'stop' or not config.get('verified_evidence'):
        blockers.append('STOP_SETTING_UNVERIFIED')
    if config.get('instance_id') != INSTANCE:
        blockers.append('INSTANCE_MISMATCH')
    for name, j in s['jobs'].items():
        if j['phase'] != 'received':
            blockers.append('job:' + name + ':' + j['phase'])
    blockers.extend(busy)
    if blockers:
        s.update(phase='blocked', reason=';'.join(blockers), deadline_uptime=None)
        return s, False
    if s['deadline_uptime'] is None:
        s.update(phase='countdown', reason='waiting_30_minutes', deadline_uptime=now + DELAY)
        return s, False
    if action == 'tick' and now >= s['deadline_uptime']:
        s.update(phase='poweroff_requested', reason='30_minutes_elapsed')
        return s, True
    return s, False


def atomic_json(path, value):
    tmp = path.with_name(path.name + '.new-' + str(os.getpid()))
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, 'w', encoding='utf8') as f:
        json.dump(value, f, indent=2, allow_nan=False)
        f.write('\n'); f.flush(); os.fsync(f.fileno())
    os.replace(tmp, path)
    d = os.open(path.parent, os.O_DIRECTORY)
    try: os.fsync(d)
    finally: os.close(d)


def load_json(path):
    def pairs(items):
        result = {}
        for k, v in items:
            need(k not in result, 'Duplicate JSON key'); result[k] = v
        return result
    need(path.is_file() and not path.is_symlink() and path.stat().st_uid == 0,
         'Expected root-owned regular guard file')
    return json.loads(path.read_text(), object_pairs_hook=pairs)


def busy_reasons():
    """Conservative fallback, not a universal detector for unregistered work."""
    found = []
    for entry in Path('/proc').iterdir():
        if not entry.name.isdigit() or int(entry.name) == os.getpid():
            continue
        try:
            comm = (entry / 'comm').read_text().strip()
            stat = (entry / 'stat').read_text()
        except FileNotFoundError:
            continue
        if stat[stat.rfind(')') + 2:].startswith('Z '):
            continue
        if re.match(r'(?i)(python|cs_python|cslc|simfab|simulator|apptainer|singularity|Runner\.Worker)', comm):
            found.append('process:' + entry.name + ':' + comm)
    who = subprocess.run(['/usr/bin/who'], check=True, capture_output=True, text=True, timeout=5)
    if who.stdout.strip():
        found.append('interactive_login')
    return sorted(found)


def parser():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--dry-run', action='store_true', help='Never writes state or requests poweroff')
    sub = p.add_subparsers(dest='action', required=True)
    for action in ('status', 'tick', 'cancel'): sub.add_parser(action)
    q = sub.add_parser('begin'); q.add_argument('job')
    q = sub.add_parser('finish'); q.add_argument('job'); q.add_argument('--exit-code', type=int, required=True)
    q = sub.add_parser('received'); q.add_argument('job'); q.add_argument('--receipt', required=True)
    q = sub.add_parser('arm'); q.add_argument('--receipt', required=True)
    q = sub.add_parser('confirm-stop')
    q.add_argument('--instance-id', required=True)
    q.add_argument('--evidence', required=True, help='Describe the actual AWS Stop-setting verification')
    return p


def main():
    args = parser().parse_args()
    need(os.geteuid() == 0, 'Use sudo for guard state commands')
    import fcntl
    need(BASE.is_dir() and not BASE.is_symlink() and BASE.stat().st_uid == 0, 'Root-owned guard state directory')
    with (BASE / 'state.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        # DMI supplies this Nitro VM identity without AWS credentials or network.
        actual = Path('/sys/devices/virtual/dmi/id/board_asset_tag').read_text().strip()
        need(actual == INSTANCE, 'Wrong EC2 instance: refuse all state changes')
        boot = Path('/proc/sys/kernel/random/boot_id').read_text().strip()
        now = float(Path('/proc/uptime').read_text().split()[0])
        config = load_json(BASE / 'config.json')
        old = load_json(BASE / 'state.json') if (BASE / 'state.json').exists() else initial(boot)
        busy = busy_reasons()
        if args.action == 'confirm-stop':
            need(args.instance_id == INSTANCE and 10 <= len(args.evidence) <= 1000,
                 'Exact instance and a real verification description required')
            config.update(shutdown_behavior='stop', verified_evidence=args.evidence,
                          verified_at=datetime.datetime.now(datetime.timezone.utc).isoformat())
            new, fire = transition(old, config, boot, now, busy, 'cancel')
            new['reason'] = 'stop_verified_explicit_arm_required'
            if not args.dry_run: atomic_json(BASE / 'config.json', config)
        else:
            new, fire = transition(old, config, boot, now, busy, args.action, vars(args))
        result = dict(state=new, shutdown_setting_verified=config.get('shutdown_behavior') == 'stop'
                      and bool(config.get('verified_evidence')), busy=busy, dry_run=args.dry_run,
                      would_request_poweroff=fire, remaining_seconds=None if new['deadline_uptime'] is None
                      else max(0, round(new['deadline_uptime'] - now)))
        if not args.dry_run and new != old:
            atomic_json(BASE / 'state.json', new)
            with (BASE / 'events.jsonl').open('a', encoding='utf8') as log:
                log.write(json.dumps(dict(at=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                          action=args.action, phase=new['phase'], reason=new['reason'])) + '\n')
                log.flush(); os.fsync(log.fileno())
        print(json.dumps(result, indent=2), flush=True)
        if fire and not args.dry_run:
            # Serialize the last check and request against managed begin commands.
            late = busy_reasons()
            if late:
                new.update(phase='blocked', requested=True, deadline_uptime=None, reason=';'.join(late))
                atomic_json(BASE / 'state.json', new)
                return 0
            try:
                subprocess.run(['/usr/bin/systemctl', 'poweroff', '--no-block'], check=True, timeout=15)
            except BaseException:
                # Never retry an uncertain poweroff request automatically.
                new.update(phase='idle', requested=False, deadline_uptime=None, reason='poweroff_request_failed_or_unknown')
                atomic_json(BASE / 'state.json', new)
                raise
    return 0


if __name__ == '__main__':
    try: sys.exit(main())
    except Exception as exc:
        print('FAIL_CLOSED: ' + str(exc), file=sys.stderr)
        sys.exit(2)
