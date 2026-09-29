"""Synthetic bytes only. No actual package/admission, NPZ decode or SDK session."""
import ast
import copy
import importlib.util
import json
from pathlib import Path
import socket
import subprocess
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('dense_future_contract', HERE/'contract.py')
c = importlib.util.module_from_spec(spec); spec.loader.exec_module(c)


def encoded(value): return json.dumps(value, sort_keys=True, allow_nan=False).encode()


def fake_admission():
    a = {name: False for name in c.ADMISSION_KEYS}
    a.update(schema='geometric-resident-qeq-compile-admission-v1', status='PASS_ACTUAL_COMPILE_ADMISSION',
        arm='dense', arithmetic_policy='all-neumaier', ABI=27, stored_compute_images=1000,
        stored_auxiliary_images=14, initialized_matrix_objects=4000, initialized_bytes_checked=7982000,
        max_low_memory_end=46000, max_low_load_end=46000, source_file_count=1004, build_file_count=1018,
        runtime_sessions_requested=0, source_manifest_sha256=c.SOURCE_SHA, fixture_manifest_sha256=c.FIXTURE_SHA,
        initializer_archive_sha256=c.INIT_SHA, cold_input_sha256=c.INPUT_SHA, compile_receipt_sha256=c.RECEIPT_SHA,
        compile_ack_sha256=c.ACK_SHA, static_audit_sha256=c.STATIC_SHA,
        compile_job='qeq-operator3000-dense-compile-v4-20260926',
        compile_namespace='/home/ubuntu/qeq-operator3000-20260926-dense-compile-v4', readback_protocol=c.PROTOCOL,
        all_initializers_verified=True, compile_ack_verified=True, rpc_exports_verified=True,
        future_runtime_authorization_required=True,
        assembler=dict(bytes=1,sha256=c.ASSEMBLER_SHA),
        producer_identities={n:dict(bytes=1,sha256=s) for n,s in c.PRODUCER_SHA.items()},
        source_inventory={f'owner/{i}.csl':c.identity(b'x') for i in range(1004)},
        build_inventory={f'bin/{i}.elf':c.identity(b'y') for i in range(1018)},
        evidence_files={n:c.identity(b'z') for n in c.EVIDENCE_NAMES})
    for name,sha in [('compile-receipt.json',c.RECEIPT_SHA),('ack-result.json',c.ACK_SHA),('static-audit.json',c.STATIC_SHA)]:
        a['evidence_files'][name]['sha256'] = sha
    return a


def trust(a):
    return dict(schema='dense-abi27-provenance-binding-v1', ABI=27, arm='dense', admission=c.identity(encoded(a)),
        assembler=a['assembler'], source_manifest=dict(bytes=1,sha256=c.SOURCE_SHA),
        portable_freeze=dict(bytes=1,sha256=c.FREEZE_SHA), producer_identities=a['producer_identities'])


def synthetic_session(a):
    r = dict(status='PASS_RESIDENT_READBACK_ABI27_ONLY',arm='dense',error=None,stop_error=None,
        sdk_stop_returned=True,readback_complete=True,counters=dict(constructors=1,loads=1,runs=1,h2d=1,launches=1,d2h=28,stops=1),
        input_h2d_only=True,compiler_invocations=0,expected_output_h2d=0,matrix_h2d=0,automatic_retry=False,
        capture=dict(path='capture.npz',**c.identity(b'mock aggregate, not NPZ')),
        provenance=a,host_seconds=4.0,external_native_custody_required=True,
        independent_terminal_numerical_clock_audit_required=True,native_execution_proven=False,
        performance_claimed=False,full_solver_qualified=False,H_applications_cap=400,readback_protocol=c.PROTOCOL,
        full_runtime_CSR_persistence_verified=False,full_runtime_metadata_persistence_verified=False,
        unread_static_tail_bytes_observed=False)
    rows = c.read_plan(); records=[]; files={'capture.npz':b'mock aggregate, not NPZ'}
    for row in rows:
        path='raw/'+row['key']+'.npz'
        # Opaque mock bytes deliberately contain nonzero upper16 values.
        files[path]=bytes.fromhex('0200a5a5')+row['key'].encode()
        records.append(dict(**row,path=path,complete=True,**c.identity(files[path])))
    ops=[dict(operation=n,complete=True,host_seconds=0.0) for n in ('constructor','load','run')]
    ops += [dict(operation='d2h',complete=True,host_seconds=0.0,**row) for row in rows[:7]]
    ops += [dict(operation='h2d',complete=True,host_seconds=0.0,symbol='pilot_input_bits',extent=6),
            dict(operation='d2h',complete=True,host_seconds=0.0,**rows[7]),
            dict(operation='launch',complete=True,host_seconds=0.0,symbol='start')]
    ops += [dict(operation='d2h',complete=True,host_seconds=0.0,**row) for row in rows[8:]]
    ops.append(dict(operation='stop',complete=True,host_seconds=0.0))
    events=[]
    for op in ops:
        for stage in ('begin','end'):
            events.append(dict(stage=stage,operation=op['operation'],key=op.get('key'),symbol=op.get('symbol'),
                utc='synthetic-custody-time',host_elapsed_seconds=len(events)*0.01))
    meta=dict(result=r,records=records,operations=ops,events=events,read_plan=rows,
        wire_order='COL_MAJOR; reshape(height,width,extent) order F; preserve full raw u32 wire for u16 reads')
    files['result.json']=encoded(r); files['capture.json']=encoded(meta)
    return files,r,meta


def synthetic_audit(session,reason=1,passed=True):
    n=dict(terminal=dict(reason=reason),audit_schema='geometric-resident-ABI27-endpoint-v1',arm='dense',
        native_execution_proven=False,full_solver_qualified=False,
        endpoint_acceptance_evaluated=reason!=3,online_and_independent_endpoint_pass=passed,
        status={1:'PASS_SOURCE_LEVEL_ONLINE_AND_ENDPOINT' if passed else 'FAIL_INDEPENDENT_ENDPOINT_GATES',
                2:'AUDITED_ITERATION_CAP_OUTCOME',3:'AUDITED_REPORTED_ERROR_OUTCOME',4:'AUDITED_ZERO_RHS_CHECKPOINT_FAILURE'}[reason],
        thresholds=dict(online_residual=5e-7,offline_residual=1e-6,charge_max_abs=1e-6,scaled_neutrality=2**-24),
        final_Hq_exact_replay_from_actual_q=True,intermediate_H_products_replayed=False,
        completed_scientific_nonacceptance=reason in (2,4))
    return dict(status='PASS_LOCAL_RAW_ABI27_AUDIT_PENDING_NATIVE_CUSTODY',arm='dense',numerical=n,
        session_result=session['session_result'],session_metadata=session['session_metadata'],
        recorded_provenance=session['recorded_provenance'],actual_compile_admission_verified_here=False,
        actual_source_ELF_binding_verified_here=False,external_receipt_ACK_fatal_and_process_custody_required=True,
        native_execution_proven=False,full_solver_qualified=False,publication_claim=False)


class Contract(unittest.TestCase):
    def setUp(self):
        self.a=fake_admission(); self.t=trust(self.a); self.tr=encoded(self.t)
        self.ts=c.identity(self.tr)['sha256']; self.files,self.r,self.m=synthetic_session(self.a)

    def checked(self,files=None):
        files=self.files if files is None else files
        return c.verify_session(list(files),files.__getitem__,encoded(self.a),self.tr,self.ts)

    def modified(self,change):
        f=copy.deepcopy(self.files); r=copy.deepcopy(self.r); m=copy.deepcopy(self.m)
        change(r,m); m['result']=r; f['result.json']=encoded(r); f['capture.json']=encoded(m)
        with self.assertRaises((ValueError,KeyError)): self.checked(f)

    def test_source_matches_frozen_portable_plan(self):
        source=HERE.parents[1]/'continuation_research_20260926/resident_integration_v1/portable-v1/contract.py'
        tree=ast.parse(source.read_bytes())
        values={n.targets[0].id:ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign)
                and isinstance(n.targets[0],ast.Name) and n.targets[0].id in ('COMMON','MATRIX')}
        self.assertEqual(values,dict(COMMON=c.COMMON,MATRIX=c.MATRIX)); self.assertEqual(len(c.read_plan()),28)
        self.assertEqual(c.identity(source.read_bytes())['sha256'],c.PRODUCER_SHA['contract'])

    def test_closed_admission_matches_producer_source(self):
        source=HERE.parent/'dense_admission_tools_v1/assemble.py'
        self.assertEqual(c.identity(source.read_bytes())['sha256'],c.ASSEMBLER_SHA)
        tree=ast.parse(source.read_bytes()); namespace={}
        # Execute only the two literal set expressions, no import or producer function.
        for node in tree.body:
            if isinstance(node,ast.Assign) and isinstance(node.targets[0],ast.Name) and node.targets[0].id in ('ADMISSION_KEYS','EVIDENCE_NAMES'):
                namespace[node.targets[0].id]=eval(compile(ast.Expression(node.value),'<literal-only>','eval'),{'__builtins__':{},'set':set})
        self.assertEqual(namespace,dict(ADMISSION_KEYS=c.ADMISSION_KEYS,EVIDENCE_NAMES=c.EVIDENCE_NAMES))
        pins_node=next(n.value for n in tree.body if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and n.targets[0].id=='PINS')
        pins={ast.literal_eval(k):ast.literal_eval(v.elts[1]) for k,v in zip(pins_node.keys,pins_node.values)}
        self.assertEqual(pins,c.PRODUCER_SHA)

    def test_identity_and_json_guards(self):
        for raw in (b'{"a":1,"a":2}',b'{"a":NaN}'):
            with self.assertRaises(ValueError): c.closed_json(raw)
        for name in ('../escape','/abs','C:/abs','a\\b','a//b'):
            with self.assertRaises(ValueError): c.safe(name)
        with self.assertRaises(ValueError): c.pin(dict(bytes=True,sha256='0'*64))

    def test_trust_external_sha_and_all_producers(self):
        c.trust_document(self.tr,self.ts)
        with self.assertRaises(ValueError): c.trust_document(self.tr,'0'*64)
        for key in ('assembler','source_manifest','portable_freeze'):
            t=copy.deepcopy(self.t); t[key]['sha256']='0'*64; raw=encoded(t)
            with self.assertRaises(ValueError): c.trust_document(raw,c.identity(raw)['sha256'])
        for name in c.PRODUCER_SHA:
            t=copy.deepcopy(self.t); t['producer_identities'][name]['sha256']='0'*64; raw=encoded(t)
            with self.assertRaises(ValueError): c.trust_document(raw,c.identity(raw)['sha256'])

    def test_admission_rejects_bool_counts_and_claims(self):
        c.admission(encoded(self.a),self.t)
        for key in ('ABI','stored_compute_images','runtime_sessions_requested'):
            a=copy.deepcopy(self.a); a[key]=False
            with self.assertRaises(ValueError): c.admission(encoded(a),trust(a))
        for key in ('numerical_acceptance','runtime_admitted','full_runtime_CSR_persistence_verified'):
            a=copy.deepcopy(self.a); a[key]=True
            with self.assertRaises(ValueError): c.admission(encoded(a),trust(a))

    def test_session_28_read_success_has_no_runtime_sessions_field(self):
        out=self.checked(); self.assertEqual(out['d2h'],28); self.assertFalse(out['native_execution_proven'])
        self.assertNotIn('runtime_sessions_requested',self.r)
        self.modified(lambda r,m:r.update(runtime_sessions_requested=1))

    def test_every_counter_typed_and_exact(self):
        for key in self.r['counters']:
            self.modified(lambda r,m,k=key:r['counters'].update({k:True}))
            self.modified(lambda r,m,k=key:r['counters'].update({k:2}))

    def test_incomplete_stop_failure_retry_wrong_abi(self):
        for key,value in [('sdk_stop_returned',False),('stop_error','error'),('error','error'),
            ('readback_complete',False),('automatic_retry',True),('readback_protocol','abi30'),('H_applications_cap',401)]:
            self.modified(lambda r,m,k=key,v=value:r.update({k:v}))

    def test_static_prefix_limits_remain_false(self):
        for key in ('full_runtime_CSR_persistence_verified','full_runtime_metadata_persistence_verified','unread_static_tail_bytes_observed'):
            self.modified(lambda r,m,k=key:r.update({k:True}))

    def test_closed_raw_files_and_hashes(self):
        f=dict(self.files); f['solution.npz']=b'forbidden'
        with self.assertRaises(ValueError): self.checked(f)
        f=dict(self.files); f.pop('raw/initial_csr_columns.npz')
        with self.assertRaises(KeyError): self.checked(f)
        f=dict(self.files); f['raw/initial_csr_columns.npz']+=b'changed'
        with self.assertRaises(ValueError): self.checked(f)

    def test_operation_order_and_h2d_scope(self):
        self.modified(lambda r,m:m['operations'][10].update(symbol='supplied_q'))
        self.modified(lambda r,m:m['operations'][12].update(symbol='second_start'))
        self.modified(lambda r,m:m['operations'][-1].update(complete=False))
        self.modified(lambda r,m:m['operations'].reverse())

    def test_raw_record_type_path_and_event_guards(self):
        self.modified(lambda r,m:r['provenance'].update(runtime_sessions_requested=False))
        self.modified(lambda r,m:m['read_plan'][0].update(x=False))
        self.modified(lambda r,m:m['records'][0].update(x=False))
        self.modified(lambda r,m:m['records'][0].update(path='../raw.npz'))
        self.modified(lambda r,m:m['events'][-1].update(stage='begin'))
        self.modified(lambda r,m:m['events'][-1].update(host_elapsed_seconds=0))

    def test_upper_half_policy_not_imposed(self):
        # All fake raw transfers contain a5a5 high halves and are byte preserved.
        # No claim that mock NPZ bytes were decoded: frozen auditor still required.
        out=self.checked(); self.assertTrue(out['raw_archives_hashed']); self.assertFalse(out['raw_values_decoded_here'])

    def test_numerical_reason_one_pending_not_native_acceptance(self):
        session=self.checked(); raw=encoded(synthetic_audit(session))
        out=c.classify_audit(raw,c.identity(raw)['sha256'],session)
        self.assertEqual(out['status'],'NUMERICALLY_ACCEPTED_PENDING_OUTER_CUSTODY')
        self.assertFalse(out['full_solver_qualified']); self.assertFalse(out['native_execution_proven'])

    def test_cap_error_zero_failure_preserved_nonacceptance(self):
        session=self.checked()
        for reason in (1,2,3,4):
            raw=encoded(synthetic_audit(session,reason,False)); out=c.classify_audit(raw,c.identity(raw)['sha256'],session)
            self.assertEqual(out['status'],'AUDITED_NUMERICAL_NONACCEPTANCE')
            self.assertFalse(out['numerical_endpoint_pass'])

    def test_cap_cannot_be_promoted_and_audit_must_join(self):
        session=self.checked()
        for reason in (2,3,4):
            raw=encoded(synthetic_audit(session,reason,True))
            with self.assertRaises(ValueError): c.classify_audit(raw,c.identity(raw)['sha256'],session)
        a=synthetic_audit(session); a['session_result']['sha256']='0'*64; raw=encoded(a)
        # Avoid aliasing the expected session identity when mutating audit data.
        original=self.checked()
        with self.assertRaises(ValueError): c.classify_audit(raw,c.identity(raw)['sha256'],original)

    def test_wrong_threshold_auditor_status_or_pin(self):
        session=self.checked()
        for mutate in (lambda a:a['numerical']['thresholds'].update(offline_residual=1e-5),
                       lambda a:a.update(status='PASS_ABI30'),lambda a:a.update(full_solver_qualified=True)):
            a=synthetic_audit(session); mutate(a); raw=encoded(a)
            with self.assertRaises(ValueError): c.classify_audit(raw,c.identity(raw)['sha256'],session)
        raw=encoded(synthetic_audit(session))
        with self.assertRaises(ValueError): c.classify_audit(raw,'0'*64,session)

    def package_case(self,mutator=None):
        # Fake identifiers are substituted only inside this synthetic test scope.
        # No real scientific payload or admission is constructed on disk.
        producers={name:('fake producer '+name).encode() for name in c.PRODUCER_SHA}
        producers['assembler']=b'fake assembler'
        fixture={name:('fake '+name).encode() for name in ('manifest.json','inputs.npz','initialization.npz')}
        freeze=encoded({n+'.py':c.identity(producers[n]) for n in ('driver','contract')})
        producers['portable_freeze']=freeze
        sources={f'owner/{i}.csl':c.identity(b'x') for i in range(1004)}
        candidate=encoded(dict(sources=sources,arm='dense',cold_start=True))
        overrides=dict(ASSEMBLER_SHA=c.identity(producers['assembler'])['sha256'],SOURCE_SHA=c.identity(candidate)['sha256'],
            FREEZE_SHA=c.identity(freeze)['sha256'],FIXTURE_SHA=c.identity(fixture['manifest.json'])['sha256'],
            INPUT_SHA=c.identity(fixture['inputs.npz'])['sha256'],INIT_SHA=c.identity(fixture['initialization.npz'])['sha256'],
            RECEIPT_SHA=c.identity(b'z')['sha256'],ACK_SHA=c.identity(b'z')['sha256'],STATIC_SHA=c.identity(b'z')['sha256'])
        with patch.multiple(c,**overrides), patch.dict(c.PRODUCER_SHA,{n:c.identity(raw)['sha256'] for n,raw in producers.items() if n not in ('assembler','portable_freeze')},clear=True):
            a=fake_admission(); a['assembler']=c.identity(producers['assembler'])
            a['producer_identities']={n:c.identity(producers[n]) for n in c.PRODUCER_SHA}
            t=trust(a); t['source_manifest']=c.identity(candidate); t['portable_freeze']=c.identity(freeze)
            files={'admission/admission.json':encoded(a),'candidate-manifest.json':candidate,
                   'portable/FREEZE.json':freeze,'portable/driver.py':producers['driver'],'portable/contract.py':producers['contract']}
            files.update({'fixture/'+n:raw for n,raw in fixture.items()})
            files.update({'source/'+n:b'x' for n in a['source_inventory']})
            files.update({'build/'+n:b'y' for n in a['build_inventory']})
            files.update({'admission/'+n:b'z' for n in a['evidence_files']})
            if mutator:mutator(files,producers)
            raw=encoded(t)
            return c.verify_package(list(files),files.__getitem__,raw,c.identity(raw)['sha256'],list(producers),producers.__getitem__)

    def test_synthetic_package_positive(self):
        out=self.package_case(); self.assertEqual(out['files'],2047)
        self.assertFalse(out['runtime_authorized']); self.assertFalse(out['runtime_launched'])

    def test_synthetic_package_rejects_extras_mismatch_and_wrong_producer(self):
        for mutate in (lambda f,p:f.update({'reference.npz':b'forbidden'}),
                       lambda f,p:f.update({'oracle.py':b'forbidden'}),
                       lambda f,p:f.update({'fixture/solution.npz':b'forbidden'}),
                       lambda f,p:f.update({'fixture/inputs.npz':b'changed'}),
                       lambda f,p:f.update({'source/owner/0.csl':b'changed'}),
                       lambda f,p:f.update({'build/bin/0.elf':b'changed'}),
                       lambda f,p:p.update({'assembler':b'wrong producer'})):
            with self.assertRaises(ValueError):self.package_case(mutate)


if __name__ == '__main__':
    with patch.object(socket,'socket',side_effect=AssertionError('No network in tests')), \
         patch.object(subprocess,'Popen',side_effect=AssertionError('No child process in tests')):
        unittest.main()
