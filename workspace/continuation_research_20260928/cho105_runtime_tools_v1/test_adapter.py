"""Synthetic custody regression only. Never prepares an actual runtime package."""
import ast
import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import adapter as a
import provenance as p
import remote_runtime as r

PORTABLE=a.load(a.WINDOW/'cho105_portable_v1/contract.py','cho105_contract_test_only')

def encode(x):return json.dumps(x,sort_keys=True).encode()

def synthetic():
    files={'driver.py':b'driver','contract.py':b'contract','fixture/manifest.json':b'{}',
       'fixture/inputs.npz':b'cold input','fixture/matrix-arrays.npz':b'matrix',
       'process_support.py':b'process helper','elf_gate.py':b'elf gate',
       'remote_runtime.py':b'runner','provenance.py':b'proof'}
    def doc(name,value):files[name]=encode(value)
    sources={('matrix/pe_%04d.csl'%i):p.ident(('source'+str(i)).encode()) for i in range(35)}
    sources.update({name:p.ident(name.encode()) for name in ['kernel.csl','layout.csl']+['other%d.csl'%i for i in range(7)]})
    candidate=dict(schema='cho105-sdk-resident-cold-qeq-source-v1',abi=29,compiler_params=p.PARAMS,
       initial_q='zero',reference_q_input=False,max_updates=200,max_h=400,sources=sources)
    doc('candidate-manifest.json',candidate);files['fixture/manifest.json']=files['candidate-manifest.json']
    builds={}
    for folder,count in [('bin',35),('east',6),('west',8)]:
        for i in range(count):
            name='build/'+folder+'/out%d.elf'%i;files[name]=(name+'synthetic').encode();builds[name]=p.ident(files[name])
    doc('provenance/compile-operation.json',dict(status='PASS_COMPILED_OPERATOR_STATIC_MEMORY_ONLY',compile_invocations=1,
       runtime_sessions_requested=0,static_memory_end=42032,max_low_load_end=42032))
    doc('provenance/compile-status.json',dict(status='PASS_COMMAND',returncode=0,known_terminated=True,termination=None,
       timeout=False,trace_limit_exceeded=False,simlog_limit_exceeded=False,hostlog_limit_exceeded=False,
       monitor_error=None,spawn_error=None,descendants_after_leader_exit=[]))
    doc('provenance/compile-memory.json',dict(stored_compute_images=35,max_low_memory_end=42032))
    doc('provenance/compile-load-headroom.json',dict(max_low_load_end=42032,reserve_bytes=1024))
    doc('provenance/compiled-inventory.json',builds)
    aliases={'provenance/compile-operation.json':'operation.json','provenance/compile-status.json':'logs/compile.status.json',
       'provenance/compile-memory.json':'memory.json','provenance/compile-load-headroom.json':'load-headroom.json',
       'provenance/compiled-inventory.json':'compiled-inventory.json','candidate-manifest.json':'candidate-manifest.json','elf_gate.py':'elf_gate.py'}
    receipt=dict(job='synthetic-compile',returncode=0,files={old:p.ident(files[name]) for name,old in aliases.items()})
    receipt['files'].update(builds);receipt['files'].update({'source/'+n:pin for n,pin in sources.items()})
    doc('provenance/compile-receipt.json',receipt);receipt_sha=p.ident(files['provenance/compile-receipt.json'])['sha256']
    ack=dict(status='PASS_EXACT_RECEIPT_ACKNOWLEDGED',job=receipt['job'],receipt_sha256=receipt_sha,
             all_jobs_received=True,shutdown_requested=False,deadline_uptime=None)
    doc('provenance/compile-ack.json',ack)
    candidate_sha=p.ident(files['candidate-manifest.json'])['sha256']
    source=dict(status='PASS_INDEPENDENT_ABI29_SOURCE_COMPILE_ONLY_REVIEW',candidate_manifest_sha256=candidate_sha,
                owners=35,matrix_arrays_checked=315)
    source_sha=p.ident(encode(source))['sha256']
    static=dict(status='PASS_LOCAL_CHO105_ALL35_INITIALIZED_ELF_STATIC_AUDIT',abi=29,stored_compute_images=35,
       initialized_matrix_objects=315,source_manifest_sha256=candidate_sha,source_review_sha256=source_sha,
       build_inventory={n[6:]:pin for n,pin in builds.items()},source_inventory=sources,
       all_initializers_verified=True,all_transpose_plans_verified=True,max_low_memory_end=42032,max_low_load_end=42032)
    evidence={'compile-receipt.json':files['provenance/compile-receipt.json'],
              'compile-ack.json':files['provenance/compile-ack.json'],'source-review.json':encode(source),'static.json':encode(static)}
    index={}
    for i,(name,raw) in enumerate(sorted(evidence.items())):
        alias='provenance/evidence-%03d.dat'%i;files[alias]=raw;index[name]=dict(packaged_path=alias,identity=p.ident(raw))
    doc('provenance/evidence-index.json',index)
    hp={name:p.ident(files[name]) for name in ('driver.py','contract.py')}
    doc('harness-freeze.json',dict(portable=hp))
    pins=dict(CANDIDATE_SHA=candidate_sha,INPUT_SHA=p.ident(files['fixture/inputs.npz'])['sha256'],
       MATRIX_SHA=p.ident(files['fixture/matrix-arrays.npz'])['sha256'],FATAL_SUPPORT_SHA=p.ident(files['process_support.py'])['sha256'],
       HARNESS_PINS=hp,HARNESS_FREEZE_SHA=p.ident(files['harness-freeze.json'])['sha256'],
       STATIC_SHA=p.ident(encode(static))['sha256'],SOURCE_REVIEW_SHA=source_sha)
    admission=dict(schema='cho105-sdk-resident-compile-admission-v1',status='PASS_ACTUAL_COMPILE_ADMISSION',arm='sdk',abi=29,
       source_manifest_sha256=candidate_sha,input_archive_sha256=pins['INPUT_SHA'],matrix_archive_sha256=pins['MATRIX_SHA'],
       stored_compute_images=35,initialized_matrix_objects=315,all_initializers_verified=True,all_transpose_plans_verified=True,
       transpose_plan_proof_scope='authenticated-source-replay-not-direct-ELF-plan-proof',full_runtime_matrix_persistence_verified=False,
       compile_ack_verified=True,max_low_memory_end=42032,max_low_load_end=42032,compile_job=receipt['job'],
       compile_receipt_sha256=receipt_sha,compile_ack_sha256=p.ident(files['provenance/compile-ack.json'])['sha256'],
       static_audit_sha256=pins['STATIC_SHA'],source_review_sha256=source_sha,
       build_inventory=static['build_inventory'],source_inventory=sources,evidence_files={n:p.ident(raw) for n,raw in evidence.items()})
    doc('admission.json',admission)
    m=dict(arm='sdk',params=p.PARAMS,compile_job=receipt['job'],compile_receipt_sha256=receipt_sha,
           initializer_replay_status=static['status'],files={n:p.ident(raw) for n,raw in files.items()})
    return files,m,pins,admission

def put(root,files):
    for name,raw in files.items():
        path=root/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(raw)

class Tests(unittest.TestCase):
    def setUp(self):
        self.net=patch('subprocess.Popen',side_effect=AssertionError('No process/network action in custody tests'));self.net.start()
    def tearDown(self):self.net.stop()
    def test_source_pins_and_closed_portable(self):
        a.authenticated_dependencies()
        for name,pin in p.HARNESS_PINS.items():self.assertEqual(p.ident((a.WINDOW/'cho105_portable_v1'/name).read_bytes()),pin)
        self.assertEqual(p.ident((a.WINDOW/'cho105_portable_v1/FREEZE.json').read_bytes())['sha256'],p.HARNESS_FREEZE_SHA)
        self.assertEqual(p.ident((a.WINDOW/'cho105_review_v1/elf-audit-v2/result.json').read_bytes())['sha256'],p.STATIC_SHA)
    def test_exact_bounds_and_deadline(self):
        self.assertEqual(a.bounds(3600),r.bounds(3600));self.assertEqual(a.DEADLINE,1790629200)
        b=a.bounds(3600);self.assertEqual(b['whole_operation_seconds'],sum(b[k] for k in
           ('outer_seconds','publication_margin_seconds','retrieval_seconds','acknowledgement_seconds')))
        self.assertLessEqual(b['whole_operation_seconds'],4500)
        for bad in (True,3600.,3599,5400):
            with self.assertRaises(ValueError):a.bounds(bad)
    def test_remote_expansion_self_contained(self):
        raw=a.remote_source();ast.parse(raw)
        self.assertNotIn(b'_BASE',raw);self.assertNotIn(b'continuation_research_20260926',raw)
        self.assertEqual(raw.count(b'def verify_session('),1)
        self.assertIn(b'fabric_width=12,offset_x=4,offset_y=1',raw)
        self.assertIn(b'H_applications_max=400',raw)
    def test_custody_templates_unchanged_except_complete_reserve(self):
        prior=a.load(a.LEGACY/'runtime_control_tools_v2/adapter.py','old_custody_test')
        before=prior.bootstrap_source()
        before=a.once(before,"time.time()+manifest['bounds']['outer_seconds']+manifest['bounds']['publication_margin_seconds']<manifest['deadline_epoch']",
                      "time.time()+manifest['bounds']['whole_operation_seconds']<manifest['deadline_epoch']")
        self.assertEqual(a.bootstrap_source(),before)
        m=dict(job='synthetic-runtime',namespace='/home/ubuntu/synthetic-runtime')
        for progress in (False,True):self.assertEqual(a.collector_source(m,progress),prior.collector_source(m,progress))
        self.assertEqual(a.acknowledgement_source(m,'0'*64),prior.acknowledgement_source(m,'0'*64))
    def test_actual_prepare_source_allowlist_and_relative_evidence(self):
        source=a.adapted_source();ast.parse(source)
        self.assertIn("admission.parent/Path(name)",source)
        self.assertIn("'fixture/matrix-arrays.npz':fixture/'matrix-arrays.npz'",source)
        self.assertNotIn("'fixture/initialization.npz'",source)
        self.assertNotIn("'fixture/host-matrix.npz'",source)
        self.assertIn("remote_source() if n=='remote_runtime.py'",source)
    def test_synthetic_provenance_and_reject_missing_aux_image(self):
        files,m,pins,_=synthetic()
        with tempfile.TemporaryDirectory(dir=a.HERE,prefix='synthetic-custody-') as folder,patch.multiple(p,**pins):
            root=Path(folder);put(root,files);self.assertEqual(p.validate(root,m)['abi'],29)
            bad=copy.deepcopy(m);del bad['files']['build/east/out0.elf']
            with self.assertRaises(ValueError):p.validate(root,bad)
    def test_forbidden_payload_extra_and_false_receipt(self):
        files,m,pins,_=synthetic()
        with tempfile.TemporaryDirectory(dir=a.HERE,prefix='synthetic-custody-') as folder,patch.multiple(p,**pins):
            root=Path(folder);put(root,files)
            bad=copy.deepcopy(m);bad['files']['fixture/reference.npz']=p.ident(b'forbidden')
            with self.assertRaises(ValueError):p.validate(root,bad)
            bad=copy.deepcopy(m);bad['compile_receipt_sha256']='0'*64
            with self.assertRaises(ValueError):p.validate(root,bad)
    def test_admission_mutations(self):
        _,_,pins,admission=synthetic()
        with patch.multiple(p,**pins):
            for key,value in [('stored_compute_images',34),('initialized_matrix_objects',314),('compile_ack_verified',False),
                              ('max_low_memory_end',True),('static_audit_sha256','0'*64)]:
                bad=copy.deepcopy(admission);bad[key]=value
                with self.assertRaises(ValueError):p.check_admission(bad)
            bad=copy.deepcopy(admission);bad['evidence_files']['C:/absolute.json']=next(iter(bad['evidence_files'].values()))
            with self.assertRaises(ValueError):p.check_admission(bad)
    def test_portable_and_stdlib_session_equivalence(self):
        files,_,pins,admission=synthetic()
        value=dict(status='PASS_CHO105_RESIDENT_READBACK_ABI29_ONLY',arm='sdk',error=None,stop_error=None,
           sdk_stop_returned=True,readback_complete=True,counters=dict(constructors=1,loads=1,runs=1,h2d=1,launches=1,d2h=83,stops=1),
           runtime_sessions_requested=1,H_applications_cap=400,compiler_invocations=0,expected_output_h2d=0,matrix_h2d=0,
           automatic_retry=False,native_execution_proven=False,performance_claimed=False,full_solver_qualified=False,
           numerical_acceptance=False,unread_static_tail_bytes_observed=False,input_h2d_only=True,external_native_custody_required=True,
           independent_terminal_numerical_clock_audit_required=True,full_runtime_matrix_persistence_verified=True,
           all_dynamic_initial_terminal_words_preserved=True,readback_protocol='cho105_abi29_all_dynamic_full_static_initial_final_v1',provenance=admission)
        with tempfile.TemporaryDirectory(dir=a.HERE,prefix='synthetic-session-') as folder,patch.multiple(p,**pins),\
             patch.multiple(PORTABLE,SOURCE_SHA=pins['CANDIDATE_SHA'],INPUT_SHA=pins['INPUT_SHA'],MATRIX_SHA=pins['MATRIX_SHA']),\
             patch.object(r,'module',return_value=p):
            root=Path(folder);put(root,{'contract.py':files['contract.py'],'admission.json':files['admission.json']})
            check=lambda v:r.verify_session(v,root/'contract.py',root/'admission.json')
            self.assertEqual(check(value),PORTABLE.verify_session(value))
            for key,changed in [('numerical_acceptance',True),('matrix_h2d',1),('readback_complete',False),('runtime_sessions_requested',2),('H_applications_cap',401)]:
                bad=copy.deepcopy(value);bad[key]=changed
                with self.assertRaises(ValueError):check(bad)
                with self.assertRaises(ValueError):PORTABLE.verify_session(bad)
    def test_local_collection_paths_and_actual_admission_read_only(self):
        admission=a.WINDOW/'cho105_admission_v1/evidence-v1/admission.json'
        self.assertEqual(p.ident(admission.read_bytes())['sha256'],'67a040de9475766b09ee9244f2870a1c61469f4395afc8aaedca4a613caeeaec')
        value=dict(status='PASS_CHO105_RESIDENT_READBACK_ABI29_ONLY',arm='sdk',error=None,stop_error=None,
           sdk_stop_returned=True,readback_complete=True,counters=dict(constructors=1,loads=1,runs=1,h2d=1,launches=1,d2h=83,stops=1),
           runtime_sessions_requested=1,H_applications_cap=400,compiler_invocations=0,expected_output_h2d=0,matrix_h2d=0,
           automatic_retry=False,native_execution_proven=False,performance_claimed=False,full_solver_qualified=False,
           numerical_acceptance=False,unread_static_tail_bytes_observed=False,input_h2d_only=True,external_native_custody_required=True,
           independent_terminal_numerical_clock_audit_required=True,full_runtime_matrix_persistence_verified=True,
           all_dynamic_initial_terminal_words_preserved=True,readback_protocol='cho105_abi29_all_dynamic_full_static_initial_final_v1',
           provenance=json.loads(admission.read_bytes()))
        # Synthetic session in memory; actual immutable admission is only read.
        loaded=a.load(a.HERE/'remote_runtime.py','local_collection_resolution_test')
        self.assertEqual(loaded.verify_session(value,contract_path=a.WINDOW/'cho105_portable_v1/contract.py',
                                              admission_path=admission),PORTABLE.verify_session(value))

if __name__=='__main__':unittest.main()
