"""Bounded synthetic custody tests. No SSH, SDK, compiler or simulator calls."""
import copy
import ast
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from types import SimpleNamespace
import adapter as a
import provenance as p
import remote_runtime as r

def encode(value):return json.dumps(value,sort_keys=True).encode()

def synthetic():
    files={'driver.py':b'portable driver','contract.py':b'portable contract',
        'fixture/manifest.json':b'{}','fixture/inputs.npz':b'input-only',
        'fixture/matrix.npz':b'matrix-only','process_support.py':b'fatal-aware supervisor',
        'elf_gate.py':b'ELF inspector','remote_runtime.py':b'runtime runner','provenance.py':b'proof gate',
        'build/bin/image.elf':b'synthetic ELF'}
    def doc(name,value):files[name]=encode(value)
    freeze={n:p.ident(files[n]) for n in ('driver.py','contract.py')}
    doc('harness-freeze.json',dict(portable=freeze))
    sources={'kernel.csl':p.ident(b'fixed source')}
    candidate=dict(arm='sdk',params=dict(pcols=40,prows=25),compiler_params=p.PARAMS,sources=sources)
    doc('candidate-manifest.json',candidate)
    doc('provenance/compile-operation.json',dict(status='PASS_COMPILED_OPERATOR_STATIC_MEMORY_ONLY',
        compile_invocations=1,runtime_sessions_requested=0,static_memory_end=47000,max_low_load_end=47000))
    doc('provenance/compile-status.json',dict(status='PASS_COMMAND',returncode=0,known_terminated=True,termination=None,
        timeout=False,trace_limit_exceeded=False,simlog_limit_exceeded=False,hostlog_limit_exceeded=False,
        monitor_error=None,spawn_error=None,descendants_after_leader_exit=[]))
    doc('provenance/compile-memory.json',dict(stored_compute_images=1000,max_low_memory_end=47000))
    doc('provenance/compile-load-headroom.json',dict(max_low_load_end=47000,reserve_bytes=1024))
    builds={'build/bin/image.elf':p.ident(files['build/bin/image.elf'])}
    doc('provenance/compiled-inventory.json',builds)
    aliases={'provenance/compile-operation.json':'operation.json','provenance/compile-status.json':'logs/compile.status.json',
        'provenance/compile-memory.json':'memory.json','provenance/compile-load-headroom.json':'load-headroom.json',
        'provenance/compiled-inventory.json':'compiled-inventory.json','candidate-manifest.json':'candidate-manifest.json','elf_gate.py':'elf_gate.py'}
    receipt=dict(job='compile-test',returncode=0,files={old:p.ident(files[n]) for n,old in aliases.items()})
    receipt['files'].update(builds);receipt['files'].update({'source/'+n:pin for n,pin in sources.items()})
    doc('provenance/compile-receipt.json',receipt);receipt_sha=p.ident(files['provenance/compile-receipt.json'])['sha256']
    ack=dict(status='PASS_EXACT_RECEIPT_ACKNOWLEDGED',job='compile-test',receipt_sha256=receipt_sha,
        all_jobs_received=True,shutdown_requested=False,deadline_uptime=None)
    doc('provenance/compile-ack.json',ack)
    files['provenance/evidence-001.dat']=b'synthetic auditor';files['provenance/evidence-002.dat']=b'synthetic assembler'
    auditor=p.ident(files['provenance/evidence-001.dat']);assembler=p.ident(files['provenance/evidence-002.dat'])
    proof=dict(status='PASS_SDK_BRIDGE_COMPILED_MATRIX_AND_SOURCE_PLAN_ONLY',historical_regression=False,producer=auditor,
        new_bridge_build_qualified=True,compute_images=1000,matrix_objects=9000,source_plan_owners=1000,
        direct_compiled_transpose_initializer_proof=False,candidate_manifest=p.ident(files['candidate-manifest.json']),
        compile_receipt_sha256=receipt_sha)
    doc('provenance/evidence-000.dat',proof);proof_pin=p.ident(files['provenance/evidence-000.dat'])
    evidence={'C:/synthetic/elf-result.json':proof_pin,'C:/synthetic/audit.py':auditor,'C:/synthetic/admission.py':assembler}
    doc('provenance/evidence-index.json',{name:dict(packaged_path='provenance/evidence-%03d.dat'%i,identity=pin) for i,(name,pin) in enumerate(evidence.items())})
    pins=dict(FIXTURE_SHA=p.ident(files['fixture/manifest.json'])['sha256'],INPUT_SHA=p.ident(files['fixture/inputs.npz'])['sha256'],
        MATRIX_SHA=p.ident(files['fixture/matrix.npz'])['sha256'],CANDIDATE_SHA=p.ident(files['candidate-manifest.json'])['sha256'],
        FATAL_SUPPORT_SHA=p.ident(files['process_support.py'])['sha256'],HARNESS_PINS=freeze,
        HARNESS_FREEZE_SHA=p.ident(files['harness-freeze.json'])['sha256'],AUDIT_SOURCE_SHA=auditor['sha256'],ASSEMBLER_SOURCE_SHA=assembler['sha256'])
    admission=dict(schema='sdk-ordinary-two-h-compile-admission-v1',status='PASS_ACTUAL_COMPILE_ADMISSION',arm='sdk',
        all_initializers_verified=True,compile_ack_verified=True,stored_compute_images=1000,initialized_matrix_objects=9000,
        max_low_memory_end=47000,max_low_load_end=47000,all_transpose_plans_verified=True,
        transpose_plan_proof_scope='authenticated-source-replay-not-direct-ELF-plan-proof',direct_compiled_transpose_initializer_proof=False,
        full_runtime_matrix_persistence_verified=False,fixture_manifest_sha256=pins['FIXTURE_SHA'],matrix_archive_sha256=pins['MATRIX_SHA'],
        input_archive_sha256=pins['INPUT_SHA'],compile_receipt_sha256=receipt_sha,compile_job='compile-test',
        compile_ack_sha256=p.ident(files['provenance/compile-ack.json'])['sha256'],source_manifest_sha256=pins['CANDIDATE_SHA'],
        build_inventory={n[6:]:v for n,v in builds.items()},source_inventory=sources,evidence_files=evidence,
        initializer_replay_result_sha256=proof_pin['sha256'],assembler_source=assembler)
    doc('admission.json',admission)
    manifest=dict(arm='sdk',params=p.PARAMS,compile_receipt_sha256=receipt_sha,compile_job='compile-test',
        initializer_replay_status=proof['status'],files={n:p.ident(v) for n,v in files.items()})
    return files,manifest,pins

def validate_fixture(files,manifest,pins):
    with tempfile.TemporaryDirectory(prefix='sdk-custody-synthetic-') as folder:
        root=Path(folder)
        for name,value in files.items():
            path=root/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(value)
        with patch.multiple(p,**pins):return p.validate(root,manifest)

class CustodyTests(unittest.TestCase):
    def test_final_portable_and_admission_producer_pins(self):
        harness=a.WINDOW/'sdk_bridge_harness_v1'
        self.assertEqual(p.ident((harness/'FREEZE.json').read_bytes())['sha256'],p.HARNESS_FREEZE_SHA)
        freeze=json.loads((harness/'FREEZE.json').read_bytes())
        self.assertEqual(freeze['portable'],p.HARNESS_PINS)
        for name,pin in p.HARNESS_PINS.items():self.assertEqual(p.ident((harness/name).read_bytes()),pin)
        for name,digest in [('audit.py',p.AUDIT_SOURCE_SHA),('admission.py',p.ASSEMBLER_SOURCE_SHA)]:
            self.assertEqual(p.ident((a.WINDOW/'sdk_bridge_elf_audit_v1'/name).read_bytes())['sha256'],digest)

    def test_actual_prepare_on_synthetic_custody(self):
        files,manifest,pins=synthetic()
        aliases={'provenance/compile-operation.json':'operation.json','provenance/compile-status.json':'logs/compile.status.json',
            'provenance/compile-memory.json':'memory.json','provenance/compile-load-headroom.json':'load-headroom.json',
            'provenance/compiled-inventory.json':'compiled-inventory.json','candidate-manifest.json':'candidate-manifest.json','elf_gate.py':'elf_gate.py',
            'provenance/compile-receipt.json':'retrieval-manifest.json','build/bin/image.elf':'build/bin/image.elf'}
        with tempfile.TemporaryDirectory(prefix='sdk-prepare-synthetic-') as folder:
            root=Path(folder);control=root/'compile';target=control/'retrieval-v1/retrieved'
            fixture=root/'fixture';harness=root/'harness';output=root/'runtime'
            def put(path,value):path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(value)
            for name,alias in aliases.items():put(target/alias,files[name])
            put(control/'acknowledgement-v1/result.json',files['provenance/compile-ack.json'])
            for name in ('manifest.json','inputs.npz'):put(fixture/name,files['fixture/'+name])
            put(harness/'FREEZE.json',files['harness-freeze.json'])
            for name in ('driver.py','contract.py'):put(harness/name,files[name])
            admission=root/'admission.json';put(admission,files['admission.json'])
            cm=dict(arm='sdk',job='compile-test',namespace='/home/ubuntu/synthetic-compile')
            returned=dict(operation_returncode=0,operation=json.loads(files['provenance/compile-operation.json']),
                receipt_sha256=manifest['compile_receipt_sha256'])
            ack=SimpleNamespace(verify=lambda path: (dict(manifest=cm),returned))
            compiler_identity=dict(name='synthetic',bytes=1,sha256='0'*64)
            index=json.loads(files['provenance/evidence-index.json'])
            redirect={str(Path(name)):files[row['packaged_path']] for name,row in index.items()}
            redirect[str(a.OLD/'process_support.py')]=files['process_support.py']
            redirect[str(a.WORKSPACE/'continuation_research_20260912/full3000_operator_v1/partition_candidate_v1/input-v1/arrays.npz')]=files['fixture/matrix.npz']
            regular=a.c.regular
            def local_read(path):return redirect[str(Path(path))] if str(Path(path)) in redirect else regular(path)
            with patch.multiple(a.p,**pins),patch.object(a,'compile_verifier',return_value=(ack,compiler_identity)),patch.object(a.c,'regular',side_effect=local_read):
                result=a.prepare('sdk',control,admission,harness,fixture,output,'13.49.240.46','v999',3600)
                self.assertEqual(result['status'],'PASS_LOCAL_RUNTIME_PREPARATION_ONLY')
                value=a.prepared(output)
                self.assertEqual(value['manifest']['params'],p.PARAMS)
                self.assertEqual(value['manifest']['bounds'],a.bounds(3600))
                self.assertEqual(value['manifest']['arm'],'sdk')
                self.assertEqual(value['network_connections'],0)
                self.assertNotIn('fixture/oracle-LOCAL-ONLY.npz',value['manifest']['files'])

    def test_sdk_compile_verifier_signature(self):
        marker=object();ack=object();calls=[]
        sdk=SimpleNamespace(dependencies=lambda:(marker,ack),prepared=lambda controller,output:calls.append((controller,output)))
        original=a.load
        def local_load(path,name):
            if name=='sdk_bridge_runtime_compile_verifier':return sdk
            return original(path,name)
        with patch.object(a,'load',side_effect=local_load):
            got,_=a.compile_verifier(Path('synthetic-compile'))
        self.assertIs(got,ack);self.assertEqual(calls,[(marker,Path('synthetic-compile'))])

    def test_actual_runner_memory_call_full_sdk_parameters(self):
        tree=ast.parse((a.HERE/'remote_runtime.py').read_text())
        calls=[n for n in ast.walk(tree) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and
               isinstance(n.func.value,ast.Name) and n.func.value.id=='elf' and n.func.attr=='inspect_build']
        self.assertEqual(len(calls),1);seen=[]
        elf=SimpleNamespace(inspect_build=lambda *args,**kwargs:seen.append((args,kwargs)) or {'synthetic':True})
        expression=ast.Expression(calls[0]);ast.fix_missing_locations(expression)
        result=eval(compile(expression,'actual-memory-call','eval'),{'elf':elf,'ROOT':Path('synthetic'), 'manifest':dict(params=p.PARAMS)})
        self.assertEqual(result,{'synthetic':True})
        self.assertEqual(seen,[((Path('synthetic')/'build',p.PARAMS),dict(fabric_width=47,offset_x=4,offset_y=1))])

    def test_syntax_and_authentication(self):
        a.authenticated_dependencies()
        for path in a.HERE.glob('*.py'):compile(path.read_bytes(),str(path),'exec')
        compile(a.adapted_source(),'adapted-local-controller','exec')

    def test_fixed_sdk_bounds(self):
        self.assertEqual(a.bounds(3600),r.bounds(3600))
        self.assertEqual(a.bounds(3600),dict(runtime_seconds=3600,runner_seconds=3780,outer_seconds=3840,
            publication_margin_seconds=180,trace_limit_bytes=16777216,hostlog_limit_bytes=16777216,simlog_limit_bytes=1048576))
        for value in (True,0,3600.0,3599,5400):
            with self.assertRaises(ValueError):a.bounds(value)
            with self.assertRaises(ValueError):r.bounds(value)

    def test_unchanged_custody_transports(self):
        base=a.load(a.BASE/'adapter.py','test_previous_runtime_adapter')
        self.assertEqual(a.bootstrap_source(),base.bootstrap_source())
        self.assertEqual(a.acknowledgement_source({},'0'*64),base.acknowledgement_source({},'0'*64))
        for progress in (False,True):
            m=dict(job='test',namespace='/home/ubuntu/test')
            self.assertEqual(a.collector_source(m,progress),base.collector_source(m,progress))

    def test_no_restart_or_shutdown_bootstrap(self):
        code=a.bootstrap_source()
        self.assertIn("operation['compile_invocations']==0",code)
        self.assertIn("prior.get('phase')=='received'",code)
        self.assertIn("No outstanding managed job",code)
        self.assertIn("manifest['bounds']['outer_seconds']",code)
        self.assertNotIn("guard+['received'",code)
        self.assertNotIn("guard+['cancel'",code)

    def test_source_anchor_drift_rejected(self):
        for source in ('','xx'):
            with self.assertRaises(ValueError):a.once(source,'x','y')

    def test_complete_synthetic_join(self):
        value=validate_fixture(*synthetic())
        self.assertEqual(value['arm'],'sdk')
        self.assertFalse(value['native_correctness_proven'])
        self.assertFalse(value['performance_claimed'])

    def test_missing_oracle_extra_rejected(self):
        files,m,pins=synthetic();files['fixture/oracle.npz']=b'forbidden reference'
        m['files']['fixture/oracle.npz']=p.ident(files['fixture/oracle.npz'])
        with self.assertRaisesRegex(ValueError,'allowlist'):validate_fixture(files,m,pins)

    def test_admission_semantic_mutations_rejected(self):
        mutations=[('schema','another'),('compile_ack_verified',False),('initialized_matrix_objects',8999),
            ('stored_compute_images',999),('max_low_memory_end',48129),('max_low_load_end',48129),
            ('all_transpose_plans_verified',False),('direct_compiled_transpose_initializer_proof',True),
            ('full_runtime_matrix_persistence_verified',True),('input_archive_sha256','0'*64),
            ('source_inventory',{}),('build_inventory',{})]
        for key,value in mutations:
            with self.subTest(key=key):
                files,m,pins=synthetic();ad=json.loads(files['admission.json']);ad[key]=value
                files['admission.json']=encode(ad);m['files']['admission.json']=p.ident(files['admission.json'])
                with self.assertRaises(ValueError):validate_fixture(files,m,pins)

    def test_historical_or_incomplete_matrix_proof_rejected(self):
        for key,value in [('historical_regression',True),('new_bridge_build_qualified',False),('compute_images',999),
            ('matrix_objects',8999),('source_plan_owners',999),('direct_compiled_transpose_initializer_proof',True)]:
            files,m,pins=synthetic();proof=json.loads(files['provenance/evidence-000.dat']);proof[key]=value
            files['provenance/evidence-000.dat']=encode(proof);newpin=p.ident(files['provenance/evidence-000.dat'])
            index=json.loads(files['provenance/evidence-index.json']);index['C:/synthetic/elf-result.json']['identity']=newpin
            files['provenance/evidence-index.json']=encode(index)
            ad=json.loads(files['admission.json']);ad['evidence_files']['C:/synthetic/elf-result.json']=newpin
            ad['initializer_replay_result_sha256']=newpin['sha256'];files['admission.json']=encode(ad)
            m['files']={n:p.ident(v) for n,v in files.items()}
            with self.subTest(key=key):
                with self.assertRaises(ValueError):validate_fixture(files,m,pins)

    def test_unfrozen_harness_rejected(self):
        files,m,pins=synthetic();pins['HARNESS_PINS']=None
        with self.assertRaisesRegex(ValueError,'frozen'):validate_fixture(files,m,pins)

    def test_canonical_paths(self):
        for name in ('build/bin/pe.elf','provenance/evidence-000.dat'):p.safe(name)
        for name in ('../escape','/absolute','a\\b','a/../b','a//b','C:/secret','.'):
            with self.assertRaises(ValueError):p.safe(name)

    def test_stdlib_session_matches_portable_contract(self):
        path=a.WINDOW/'sdk_bridge_harness_v1/contract.py'
        contract=a.load(path,'sdk_bridge_session_equivalence_contract')
        admission=dict(schema='sdk-ordinary-two-h-compile-admission-v1',status='PASS_ACTUAL_COMPILE_ADMISSION',arm='sdk',
            source_manifest_sha256=contract.SOURCE_SHA,fixture_manifest_sha256=contract.FIXTURE_SHA,input_archive_sha256=contract.INPUT_SHA,
            execution_policy=contract.POLICY,fault_model=contract.FAULT_MODEL,stored_compute_images=1000,initialized_matrix_objects=9000,
            all_initializers_verified=True,all_transpose_plans_verified=True,compile_ack_verified=True,
            transpose_plan_proof_scope='authenticated-source-replay-not-direct-ELF-plan-proof',full_runtime_matrix_persistence_verified=False,
            max_low_memory_end=47000,max_low_load_end=47000,compile_receipt_sha256='a'*64,compile_ack_sha256='b'*64,
            build_inventory={'image':dict(bytes=1,sha256='c'*64)},source_inventory={'kernel':dict(bytes=1,sha256='d'*64)},
            evidence_files={'receipt':dict(bytes=1,sha256='a'*64),'ack':dict(bytes=1,sha256='b'*64)})
        value=dict(status=contract.STATUS,arm='sdk',error=None,stop_error=None,sdk_stop_returned=True,readback_complete=True,
            counters=dict(constructors=1,loads=1,runs=1,h2d=2,launches=1,d2h=63,stops=1),compiler_invocations=0,
            expected_output_h2d=0,matrix_h2d=0,automatic_retry=False,native_execution_proven=False,performance_claimed=False,
            full_runtime_matrix_persistence_verified=False,unread_static_tail_bytes_observed=False,input_h2d_only=True,
            external_native_custody_required=True,independent_terminal_numerical_clock_audit_required=True,
            readback_protocol=contract.PROTOCOL,provenance=admission)
        with tempfile.TemporaryDirectory(prefix='sdk-session-synthetic-') as folder:
            ap=Path(folder)/'admission.json';ap.write_bytes(encode(admission))
            proof=SimpleNamespace(HARNESS_PINS={'contract.py':p.ident(path.read_bytes())})
            with patch.object(r,'module',return_value=proof):
                self.assertEqual(r.verify_session(value,path,ap),contract.verify_session(value))
                self.assertEqual(len(contract.plan()),63)
                variants=[]
                for key in value['counters']:
                    bad=copy.deepcopy(value);bad['counters'][key]+=1;variants.append(bad)
                bad=copy.deepcopy(value);bad['counters']['constructors']=True;variants.append(bad)
                for key in ('automatic_retry','native_execution_proven','performance_claimed','full_runtime_matrix_persistence_verified',
                    'unread_static_tail_bytes_observed','sdk_stop_returned','readback_complete','input_h2d_only',
                    'external_native_custody_required','independent_terminal_numerical_clock_audit_required'):
                    bad=copy.deepcopy(value);bad[key]=not bad[key];variants.append(bad)
                for key in ('compiler_invocations','expected_output_h2d','matrix_h2d'):
                    bad=copy.deepcopy(value);bad[key]=1;variants.append(bad)
                for bad in variants:
                    with self.assertRaises(ValueError):contract.verify_session(bad)
                    with self.assertRaises(ValueError):r.verify_session(bad,path,ap)
                bad=copy.deepcopy(value);bad['provenance']['extra']='mutated'
                with self.assertRaises(ValueError):r.verify_session(bad,path,ap)

if __name__=='__main__':unittest.main()
