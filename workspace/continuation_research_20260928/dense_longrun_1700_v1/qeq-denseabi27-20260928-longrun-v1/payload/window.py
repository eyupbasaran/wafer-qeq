"""Prospective operation policy. No default window, process, write or network."""
import hashlib
import ipaddress
import json
import math
import re

INSTANCE = 'i-05427334d0e0bf830'
GUARD_SHA = 'bff325b489fb89b08be88da4b1449e1fc4e8952556f77cfa5fcff39e49d7dc83'
ADMISSION_SHA = 'b03119a35a18662d3266cf237ad3048d60cbfb104b73fcbfa7eb1bc190bd0ef6'


def need(ok, label):
    if not ok: raise ValueError(label)


def identity(raw):
    need(type(raw) is bytes, 'Bytes only')
    return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def closed_json(raw):
    def pairs(items):
        out = {}
        for key, value in items:
            need(key not in out, 'Duplicate JSON key'); out[key] = value
        return out
    def bad(value): raise ValueError('Nonfinite JSON '+value)
    return json.loads(raw, object_pairs_hook=pairs, parse_constant=bad)


def bounds(runtime_seconds):
    """Structural safety envelope, not authority or a completion prediction."""
    need(type(runtime_seconds) is int and 0 < runtime_seconds <= 7*86400,
         'Explicit positive runtime bound within implementation safety ceiling')
    b = dict(runtime_seconds=runtime_seconds,
        launch_transport_seconds=180, bootstrap_preflight_seconds=180,
        runner_seconds=runtime_seconds+300, outer_seconds=runtime_seconds+360,
        bootstrap_termination_seconds=45, guard_finish_seconds=30,
        publication_margin_seconds=180, retrieval_seconds=240,
        acknowledgement_seconds=120, local_safety_seconds=300,
        command_termination_margin_seconds=45,
        trace_limit_bytes=16*1048576, hostlog_limit_bytes=16*1048576,
        simlog_limit_bytes=1048576)
    # Runner includes its command cleanup/setup/postcheck allowance. Bootstrap
    # cleanup is a distinct two-group fallback; count it separately.
    b['whole_operation_seconds'] = sum(b[k] for k in (
        'launch_transport_seconds','bootstrap_preflight_seconds','outer_seconds',
        'bootstrap_termination_seconds','guard_finish_seconds','publication_margin_seconds',
        'retrieval_seconds','acknowledgement_seconds','local_safety_seconds'))
    need(b['whole_operation_seconds'] == runtime_seconds+1635, 'Closed reservation arithmetic')
    return b


def validate(raw, expected_sha256, now, require_launch_fit):
    """Root supplies SHA independently after explicit future user authorization.

    A caller-provided document is not self-authenticating. Retrieval/ACK may use
    the same authenticated historical operation after its launch window closes;
    `require_launch_fit=False` never authorizes a new science launch.
    """
    need(type(expected_sha256) is str and re.fullmatch('[0-9a-f]{64}',expected_sha256), 'Externally supplied window SHA')
    need(type(raw) is bytes and len(raw) <= 16384 and identity(raw)['sha256'] == expected_sha256, 'Exact externally authorized window record')
    need(type(now) in (int,float) and math.isfinite(now), 'Explicit clock observation')
    need(type(require_launch_fit) is bool, 'Explicit launch-fit mode')
    a = closed_json(raw)
    keys = {'schema','status','authorization_reference','not_before_epoch','deadline_epoch','runtime_seconds',
        'instance_id','boot_id','ip','job','namespace','guard_sha256','admission_sha256','provenance_binding_sha256',
        'automatic_retry','shutdown_requested','physical_hardware_allowed'}
    need(type(a) is dict and set(a) == keys, 'Closed future authorization record')
    need(a['schema'] == 'dense-abi27-explicit-future-window-v1' and
         a['status'] == 'EXPLICIT_USER_AUTHORIZATION_RECORDED', 'Explicit future authorization kind')
    need(type(a['authorization_reference']) is str and 1 <= len(a['authorization_reference']) <= 1024,
         'Root-reviewed user authorization reference')
    for name in ('not_before_epoch','deadline_epoch'):
        need(type(a[name]) is int and a[name] > 0, 'Typed calendar bound '+name)
    b = bounds(a['runtime_seconds'])
    need(a['not_before_epoch'] < a['deadline_epoch'] and
         a['not_before_epoch']+b['whole_operation_seconds'] < a['deadline_epoch'], 'Entire operation fits declared window')
    need(a['instance_id'] == INSTANCE and a['guard_sha256'] == GUARD_SHA and a['admission_sha256'] == ADMISSION_SHA,
         'Existing instance and exact preserved admission/guard')
    need(type(a['boot_id']) is str and re.fullmatch('[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}',a['boot_id']), 'Externally observed boot ID')
    need(type(a['ip']) is str and str(ipaddress.IPv4Address(a['ip'])) == a['ip'], 'Pinned explicit IPv4')
    need(type(a['job']) is str and re.fullmatch('qeq-denseabi27-[a-z0-9][a-z0-9-]{0,79}',a['job']), 'Fresh explicit job')
    need(a['namespace'] == '/home/ubuntu/'+a['job'], 'Exact fresh namespace/job mapping')
    need(type(a['provenance_binding_sha256']) is str and re.fullmatch('[0-9a-f]{64}',a['provenance_binding_sha256']), 'Externally frozen provenance binding')
    for name in ('automatic_retry','shutdown_requested','physical_hardware_allowed'):
        need(a[name] is False, 'Unexpanded operation scope '+name)
    if require_launch_fit:
        need(a['not_before_epoch'] <= now and now+b['whole_operation_seconds'] < a['deadline_epoch'],
             'No new work before authorization starts or without whole-operation reserve')
    return a, b
