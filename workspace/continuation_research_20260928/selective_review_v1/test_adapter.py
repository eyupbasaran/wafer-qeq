"""Read-only independent compile-adapter tests. No prepare/package/dispatch.

Only source rendering, real frozen candidate reads and in-memory metadata
mutations are exercised. All production process/network/write entrypoints are
blocked. This file does not grant compilation or runtime admission.
"""
import ast
import contextlib
import copy
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import socket
import subprocess
import sys
from unittest import mock

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
TOOLS = ROOT/'continuation_research_20260928/selective_compile_tools_v1'
CAND = ROOT/'continuation_research_20260928/selective_accumulation_v1'


def need(ok, message):
    if not ok:
        raise AssertionError(message)


def rejected(fn, fragment=None):
    try:
        fn()
    except (ValueError, KeyError, TypeError) as exc:
        if fragment:
            need(fragment in str(exc), (fragment, str(exc)))
    else:
        raise AssertionError('Expected rejection')


def forbidden(*args, **kwargs):
    raise AssertionError('Forbidden production action reached')


def load(path):
    spec = importlib.util.spec_from_file_location('selective_compile_independent_test', path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main():
    checks = []
    with contextlib.ExitStack() as stack:
        for obj, name in ((subprocess, 'run'), (subprocess, 'Popen'),
                          (socket, 'socket'), (socket, 'create_connection')):
            stack.enter_context(mock.patch.object(obj, name, forbidden))
        a = load(TOOLS/'adapter.py')
        c, ack = a.dependencies()
        for obj, name in ((a, 'prepare'), (a, 'acknowledge'), (c, 'package'),
                          (c, 'prepare'), (c, 'launch'), (c, 'run_once'),
                          (c, 'collect'), (c, 'save'), (c, 'save_bytes')):
            stack.enter_context(mock.patch.object(obj, name, forbidden))
        need(c.DEADLINE == 1790629200 and c.BOOT == 'f8e6ec29-0289-483e-b26e-de0fb325fd54', 'Current window/boot')
        checks.append('authenticated dependencies and current deadline/boot')
        for bad in (True, False, '0', 0.0, -1, 2, None):
            rejected(lambda bad=bad: a.configure(bad))
        checks.append('typed explicit policy rejects bool/string/float/out-of-range')

        candidates = [CAND/'candidate-allcomp-v1', CAND/'candidate-selective-v1']
        source_sets = []
        for policy, candidate in enumerate(candidates):
            a.configure(policy)
            cm, raw, files = a.validate_candidate(c, candidate)
            need(len(files) == 46 and len(cm['sources']) == 44, 'Closed code-only files')
            need(sum(k.startswith('source/matrix/') for k in files) == 35, '35 matrix source modules')
            need(not any(k.endswith('.npz') or 'reference' in k.lower() for k in files), 'No reference/input arrays in compiler payload')
            need(a.PARAMS['accumulation_policy'] == policy, 'Explicit compiler policy')
            source_sets.append({k: v for k, v in files.items() if k.startswith('source/')})
            rejected(lambda: a.validate_candidate(c, candidates[1-policy]), 'Exact reviewed paired manifest')
            checks.append('policy%d exact candidate, closed44/35, compiler-only46 and cross-arm rejection' % policy)
            native = a.remote_source(c).decode()
            tree = ast.parse(native)
            command_calls = [n for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == 'command']
            need(len(command_calls) == 1, 'Exactly one bounded compiler process in supervisor')
            need("m['compile_seconds']" in ast.unparse(command_calls[0]), 'Compiler command uses authenticated bound')
            need("'--fabric-dims=12,9'" in native and "memory['stored_compute_images']==35" in native, 'Compile geometry')
            need("candidate['policy_id']==m['accumulation_policy']=="+str(policy) in native, 'Compiler arm binding')
            need("'--params='+','.join" in native and repr(a.PARAMS) in native, 'Complete explicit parameters')
            need('SdkRuntime' not in native and 'cs_python' not in native and 'simulator' not in native.lower(), 'No runtime or simulator action')
            checks.append('policy%d rendered supervisor single compiler and policy/geometry binding' % policy)

            original_regular = c.regular
            def mutate_manifest(update):
                changed = copy.deepcopy(cm); update(changed)
                newraw = json.dumps(changed, sort_keys=True).encode()
                def regular(path):
                    return newraw if path == candidate/'manifest.json' else original_regular(path)
                pins = dict(a.CANDIDATE_PINS); pins[policy] = c.ident(newraw)['sha256']
                with mock.patch.object(c, 'regular', regular), mock.patch.object(a, 'CANDIDATE_PINS', pins):
                    rejected(lambda: a.validate_candidate(c, candidate))
            for update in (
                lambda x: x.update(policy_id=bool(policy)),
                lambda x: x['compiler_params'].update(accumulation_policy=bool(policy)),
                lambda x: x['compiler_params'].update(pcols=4),
                lambda x: x.update(abi=29),
                lambda x: x.update(initial_q='checkpoint'),
                lambda x: x.update(reference_q_input=True),
                lambda x: x.update(checkpoint_period=8),
                lambda x: x.update(online_tolerance=1e-6),
                lambda x: x['sources'].pop('matrix/pe_0034.csl'),
                lambda x: x['artifacts']['inputs.npz'].update(sha256='0'*64),
            ):
                mutate_manifest(update)
            checks.append('policy%d semantic mutations fail even with test-only substituted manifest pin' % policy)
            def altered_source(path):
                data = original_regular(path)
                return data+b'\n' if path == candidate/'source/kernel.csl' else data
            with mock.patch.object(c, 'regular', altered_source):
                rejected(lambda: a.validate_candidate(c, candidate), 'Exact paired source')
            checks.append('policy%d source byte mutation rejected' % policy)

            meta = dict(adapter=c.ident(c.regular(TOOLS/'adapter.py')), dependencies=a.PINS,
                        manifest=dict(adapter=c.ident(c.regular(TOOLS/'adapter.py')), arm='sdk',
                                      params=copy.deepcopy(a.PARAMS), execution_policy=a.POLICY,
                                      fault_model=a.FAULT, runtime_inputs_packaged=False,
                                      accumulation_policy=policy, candidate_manifest_sha256=a.CANDIDATE_PINS[policy],
                                      namespace='/home/ubuntu/qeq-cho105policy-'+a.POLICY_NAMES[policy]+'-20260928-compile-v1',
                                      files={'remote_compile.py':c.ident(a.remote_source(c))}))
            with mock.patch.object(c, 'prepared', lambda _:copy.deepcopy(meta)):
                need(a.prepared(c, HERE/'NONEXISTENT_PREPARED') == meta, 'Valid in-memory prepared metadata')
            for update in (
                lambda x: x['manifest'].update(accumulation_policy=bool(policy)),
                lambda x: x['manifest'].update(accumulation_policy=1-policy),
                lambda x: x['manifest']['params'].update(accumulation_policy=bool(policy)),
                lambda x: x['manifest']['params'].update(pcols=4),
                lambda x: x['manifest'].update(candidate_manifest_sha256=a.CANDIDATE_PINS[1-policy]),
                lambda x: x['manifest'].update(runtime_inputs_packaged=True),
                lambda x: x['manifest'].update(namespace=x['manifest']['namespace'].replace('-v1','-v2')),
                lambda x: x['manifest'].update(execution_policy='runtime'),
                lambda x: x['manifest']['files']['remote_compile.py'].update(sha256='0'*64),
                lambda x: x['adapter'].update(sha256='0'*64),
            ):
                bad = copy.deepcopy(meta);update(bad)
                with mock.patch.object(c, 'prepared', lambda _, bad=bad:bad):
                    rejected(lambda: a.prepared(c, HERE/'NONEXISTENT_PREPARED'))
            checks.append('policy%d prepared metadata rejects bool/cross-arm/source/params/namespace/scope mutations' % policy)
        need(source_sets[0] == source_sets[1], 'Matched common source scaffold')
        checks.append('both policy source inventories byte-identical')

        boot = a.bounded_bootstrap(c)
        ast.parse(boot)
        need("time.time()+2400<manifest['deadline_epoch']" in boot, 'Whole-operation deadline reserve')
        need('signal.setitimer(signal.ITIMER_REAL,min(120,remaining))' in boot, 'Publication timeout bound')
        inherited = c.regular(a.BASE/'bootstrap.py').decode()
        expected = inherited.replace("time.time()+1680<manifest['deadline_epoch'],'Compilation and publication fit deadline'", "time.time()+2400<manifest['deadline_epoch'],'Whole compile/retrieval/ACK reservation fits deadline'").replace('signal.setitimer(signal.ITIMER_REAL,remaining)', 'signal.setitimer(signal.ITIMER_REAL,min(120,remaining))')
        need(boot == expected, 'Only declared bootstrap changes')
        checks.append('bootstrap retains all guard/boot checks; only reserve2400 and publication120 changed')

        # Exercise original control.prepared entirely through a read-only in-memory
        # overlay. Dummy bytes are neither a package nor executable bootstrap.
        output = HERE/'NONEXISTENT_PREPARATION'
        dummy_package, dummy_boot = b'not-an-archive', b'not-a-bootstrap'
        p = dict(controller=c.ident(c.regular(TOOLS/'control.py')), command=c.ssh('13.49.240.46'),
                 package=c.ident(dummy_package), bootstrap=c.ident(dummy_boot),
                 manifest=dict(boot_id=c.BOOT, deadline_epoch=c.DEADLINE))
        original_regular = c.regular
        def overlay(value, package=dummy_package, bootraw=dummy_boot):
            def regular(path):
                if path == output/'preparation.json':return json.dumps(value).encode()
                if path == output/'package.tar.gz':return package
                if path == output/'bootstrap.py':return bootraw
                return original_regular(path)
            return regular
        with mock.patch.object(c, 'regular', overlay(p)):
            need(c.prepared(output) == p, 'Valid synthetic control metadata')
        for update in (lambda x:x['manifest'].update(boot_id='wrong'),
                       lambda x:x['manifest'].update(deadline_epoch=1790629201),
                       lambda x:x['command'].__setitem__(-2,'ubuntu@127.0.0.1'),
                       lambda x:x['controller'].update(sha256='0'*64)):
            bad=copy.deepcopy(p);update(bad)
            with mock.patch.object(c,'regular',overlay(bad)):
                rejected(lambda:c.prepared(output))
        with mock.patch.object(c,'regular',overlay(p,package=b'changed')):
            rejected(lambda:c.prepared(output),'Frozen prepared package/bootstrap')
        checks.append('inherited control rejects changed boot/deadline/host/controller/opaque bytes')

        # Main dispatch uses a mock sentinel only. Equality and expired deadline
        # must reject before even that sentinel, while one-second margin passes.
        for policy in (0,1):
            argv=['adapter.py','launch','--output',str(output),'--accumulation-policy',str(policy)]
            for delta, allowed in ((2401,True),(2400,False),(2399,False),(-1,False)):
                calls=[]
                with mock.patch.object(sys,'argv',argv), mock.patch.object(a,'dependencies',lambda:(c,ack)), \
                     mock.patch.object(a,'prepared',lambda *_:None), mock.patch.object(a.time,'time',lambda:c.DEADLINE-delta), \
                     mock.patch.object(c,'launch',lambda _:calls.append('mock-only') or {'mock':True}), contextlib.redirect_stdout(io.StringIO()):
                    if allowed:a.main()
                    else:rejected(a.main,'Whole policy compile/retrieval/ACK reservation fits')
                need(bool(calls)==allowed,'Deadline before dispatch')
        checks.append('both policies fail at/after exact2400 reservation boundary before dispatch')

        source = (TOOLS/'adapter.py').read_text()
        need("p.add_argument('--accumulation-policy',type=int,choices=(0,1),required=True)" in source, 'Required explicit CLI policy')
        need("c.need(version=='v1'" in source, 'Fresh fixed single namespace')
        need(not output.exists(), 'No local preparation created')
        checks.append('explicit CLI, fixed v1 and no preparation/write actions')
        result = dict(status='PASS_READ_ONLY_COMPILE_ADAPTER_TESTS',checks=len(checks),details=checks,
                      adapter_sha256=hashlib.sha256((TOOLS/'adapter.py').read_bytes()).hexdigest(),
                      controller_sha256=hashlib.sha256((TOOLS/'control.py').read_bytes()).hexdigest(),
                      prepare_invocations=0,package_invocations=0,subprocess_invocations=0,
                      network_connections=0,compiler_invocations=0,runtime_invocations=0,
                      source_manifest_sha256_by_policy={str(k):v for k,v in a.CANDIDATE_PINS.items()})
        print(json.dumps(result,indent=2,allow_nan=False))


if __name__ == '__main__':
    main()
