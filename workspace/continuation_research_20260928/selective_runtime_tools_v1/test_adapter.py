"""Synthetic/no-network custody regression. Never prepare or run real payloads."""
import argparse
import ast
import copy
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import adapter as a
import provenance as p
import remote_runtime as r

PORTABLE=a.load(a.WINDOW/'selective_portable_v1/contract.py','selective_contract_test_only')
PARENT_TEST=a.WINDOW/'cho105_runtime_tools_v1/test_adapter.py'
assert p.ident(PARENT_TEST.read_bytes())['sha256']=='c6a2599f42026c5040728b489062669251cd6dc3b532fb8bebdb56945c19978b'
# Reuse only the closed fake build/compile data constructor, not its test imports.
old_source=PARENT_TEST.read_text();begin=old_source.index('def synthetic():');end=old_source.index('\ndef put(',begin)
OLD_P=a.load(a.WINDOW/'cho105_runtime_tools_v1/provenance.py','synthetic_abi29_parent_proof')
old_ns={'p':OLD_P,'encode':lambda x:json.dumps(x,sort_keys=True).encode()}
exec(compile(old_source[begin:end],str(PARENT_TEST)+'::fake-data-only','exec'),old_ns)

def encode(value):return json.dumps(value,sort_keys=True).encode()
def put(root,files):
    for name,raw in files.items():
        path=Path(root)/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(raw)

def synthetic_pair():
    """Actual frozen method/source bytes, fake compiled images and fake custody.

    Each admission and static result is explicitly test-only; no actual output
    is claimed. Inputs are read only and no solver/SDK code is executed.
    """
    arms=[]
    common_source=(a.WINDOW/'selective_accumulation_review_v1/source-review-v1.json').read_bytes()
    for pol,name in enumerate(('candidate-allcomp-v1','candidate-selective-v1')):
        files,_,_,_=old_ns['synthetic']()
        def doc(name,value):files[name]=encode(value)
        folder=a.WINDOW/'selective_accumulation_v1'/name
        for name in ('manifest.json','inputs.npz','matrix-arrays.npz'):files['fixture/'+name]=(folder/name).read_bytes()
        files['candidate-manifest.json']=files['fixture/manifest.json']
        candidate=json.loads(files['candidate-manifest.json'])
        for name in ('driver.py','contract.py'):files[name]=(a.WINDOW/'selective_portable_v1'/name).read_bytes()
        files['harness-freeze.json']=(a.WINDOW/'selective_portable_v1/FREEZE.json').read_bytes()
        files['process_support.py']=(a.OLD/'process_support.py').read_bytes()
        aliases={'provenance/compile-operation.json':'operation.json','provenance/compile-status.json':'logs/compile.status.json',
          'provenance/compile-memory.json':'memory.json','provenance/compile-load-headroom.json':'load-headroom.json',
          'provenance/compiled-inventory.json':'compiled-inventory.json','candidate-manifest.json':'candidate-manifest.json','elf_gate.py':'elf_gate.py'}
        builds={n:p.ident(raw) for n,raw in files.items() if n.startswith('build/')}
        receipt=dict(job='synthetic-policy-'+str(pol),returncode=0,files={old:p.ident(files[name]) for name,old in aliases.items()})
        receipt['files'].update(builds);receipt['files'].update({'source/'+n:pin for n,pin in candidate['sources'].items()})
        doc('provenance/compile-receipt.json',receipt);receipt_sha=p.ident(files['provenance/compile-receipt.json'])['sha256']
        ack=dict(status='PASS_EXACT_RECEIPT_ACKNOWLEDGED',job=receipt['job'],receipt_sha256=receipt_sha,
                 all_jobs_received=True,shutdown_requested=False,deadline_uptime=None)
        doc('provenance/compile-ack.json',ack)
        static=dict(schema='cho105-selective-static-audit-v1',status='PASS_LOCAL_CHO105_POLICY_ALL35_INITIALIZED_ELF_STATIC_AUDIT',
          abi=30,accumulation_policy=pol,compiler_params=p.params(pol),stored_compute_images=35,initialized_matrix_objects=315,
          source_manifest_sha256=p.CANDIDATE_SHAS[pol],source_review_sha256=p.SOURCE_REVIEW_SHA,
          build_inventory={n[6:]:pin for n,pin in builds.items()},source_inventory=candidate['sources'],
          all_initializers_verified=True,all_transpose_plans_verified=True,max_low_memory_end=42032,max_low_load_end=42032,
          arith_status_objects=35,arith_status_bytes_per_image=32,all_arith_status_initializers_zero=True)
        evidence={'compile-receipt.json':files['provenance/compile-receipt.json'],'compile-ack.json':files['provenance/compile-ack.json'],
                  'source-review.json':common_source,'static.json':encode(static)}
        index={}
        for i,(name,raw) in enumerate(sorted(evidence.items())):
            alias='provenance/evidence-%03d.dat'%i;files[alias]=raw;index[name]=dict(packaged_path=alias,identity=p.ident(raw))
        doc('provenance/evidence-index.json',index)
        admission=dict(schema='cho105-sdk-selective-compile-admission-v1',status='PASS_ACTUAL_COMPILE_ADMISSION',arm='sdk',abi=30,
          accumulation_policy=pol,compiler_params=p.params(pol),source_manifest_sha256=p.CANDIDATE_SHAS[pol],input_archive_sha256=p.INPUT_SHA,matrix_archive_sha256=p.MATRIX_SHA,
          stored_compute_images=35,initialized_matrix_objects=315,all_initializers_verified=True,all_transpose_plans_verified=True,
          transpose_plan_proof_scope='authenticated-source-replay-not-direct-ELF-plan-proof',full_runtime_matrix_persistence_verified=False,
          compile_ack_verified=True,max_low_memory_end=42032,max_low_load_end=42032,compile_job=receipt['job'],compile_namespace='/home/ubuntu/test-policy-'+str(pol),
          compile_receipt_sha256=receipt_sha,compile_ack_sha256=p.ident(files['provenance/compile-ack.json'])['sha256'],
          static_audit_sha256=p.ident(encode(static))['sha256'],source_review_sha256=p.SOURCE_REVIEW_SHA,
          build_inventory=static['build_inventory'],source_inventory=candidate['sources'],evidence_files={n:p.ident(raw) for n,raw in evidence.items()})
        doc('admission.json',admission)
        m=dict(arm='sdk',params=p.params(pol),accumulation_policy=pol,compile_job=receipt['job'],compile_receipt_sha256=receipt_sha,
               initializer_replay_status=static['status'])
        arms.append(dict(files=files,manifest=m,admission=admission,evidence=evidence,static=static,source=json.loads(common_source)))
    binding=dict(schema='cho105-selective-prospective-auditor-binding-v1',status='PASS_ROOT_REVIEWED_PRELAUNCH_BINDING',
       audit_source=p.AUDIT_ID,parent_audit_sha256=p.PARENT_AUDIT_SHA,portable_contract=p.HARNESS_PINS['contract.py'],
       local_reference_sha256=p.REFERENCE_SHA,runtime_outcomes_observed=False,policies={})
    for pol,arm in enumerate(arms):
        adm=arm['admission']
        binding['policies'][str(pol)]={k:adm[k] for k in ('accumulation_policy','source_manifest_sha256','static_audit_sha256','source_review_sha256','compile_receipt_sha256','compile_ack_sha256')}
        binding['policies'][str(pol)].update(admission_sha256=p.ident(arm['files']['admission.json'])['sha256'],source_pins=p.SOURCE_PINS)
    raw=encode(binding);sha=p.ident(raw)['sha256']
    for arm in arms:
        arm['files']['prelaunch-binding.json']=raw
        arm['manifest'].update(binding_sha256=sha,files={n:p.ident(raw) for n,raw in arm['files'].items()})
    return arms,binding,raw,sha

def session(pol,admission):
    return dict(status=PORTABLE.STATUS,arm='sdk',accumulation_policy=pol,error=None,stop_error=None,
       sdk_stop_returned=True,readback_complete=True,counters=dict(constructors=1,loads=1,runs=1,h2d=1,launches=1,d2h=85,stops=1),
       runtime_sessions_requested=1,H_applications_cap=400,compiler_invocations=0,expected_output_h2d=0,matrix_h2d=0,
       automatic_retry=False,native_execution_proven=False,performance_claimed=False,full_solver_qualified=False,
       numerical_acceptance=False,unread_static_tail_bytes_observed=False,input_h2d_only=True,external_native_custody_required=True,
       independent_terminal_numerical_clock_audit_required=True,full_runtime_matrix_persistence_verified=True,
       all_dynamic_initial_terminal_words_preserved=True,readback_protocol=PORTABLE.PROTOCOL,provenance=admission)

class Tests(unittest.TestCase):
    def setUp(self):
        self.blocks=[patch('subprocess.Popen',side_effect=AssertionError('No subprocess/network in synthetic tests')),
                     patch('socket.socket',side_effect=AssertionError('No socket in synthetic tests')),
                     patch.object(a,'_parent_prepare',side_effect=AssertionError('No preparation in source-only tests'))]
        for block in self.blocks:block.start()
    def tearDown(self):
        for block in reversed(self.blocks):block.stop()
    def test_pinned_sources(self):
        a.authenticated_dependencies()
        for name,pin in p.HARNESS_PINS.items():self.assertEqual(p.ident((a.WINDOW/'selective_portable_v1'/name).read_bytes()),pin)
        self.assertEqual(p.ident((a.WINDOW/'selective_portable_v1/FREEZE.json').read_bytes())['sha256'],p.HARNESS_FREEZE_SHA)
        self.assertEqual(p.ident((a.WINDOW/'selective_audit_v1/audit_terminal.py').read_bytes()),p.AUDIT_ID)
    def test_complete_bound_and_publication_alarm(self):
        self.assertEqual(a.bounds(3600),r.bounds(3600));b=a.bounds(3600)
        self.assertEqual(b['whole_operation_seconds'],4800)
        self.assertEqual(180+b['outer_seconds']+42+30+b['publication_margin_seconds']+b['retrieval_seconds']+b['acknowledgement_seconds']+168,4800)
        self.assertIn("time.time()+manifest['bounds']['whole_operation_seconds']<manifest['deadline_epoch']",a.bootstrap_source())
        self.assertIn("signal.setitimer(signal.ITIMER_REAL,min(manifest['bounds']['publication_margin_seconds'],remaining))",a.bootstrap_source())
        self.assertEqual(a.DEADLINE,1790629200)
        for bad in (True,3600.,3599,5400):
            with self.assertRaises(ValueError):a.bounds(bad)
    def test_expanded_self_contained_no_extra_payload(self):
        raw=a.remote_source();ast.parse(raw)
        self.assertNotIn(b'continuation_research_',raw);self.assertNotIn(b'_PARENT',raw)
        self.assertEqual(raw.count(b'def verify_session('),1)
        self.assertIn(b"'--accumulation-policy',str(manifest['accumulation_policy'])",raw)
        self.assertIn(b'd2h=85',raw);self.assertNotIn(b'audit_terminal.py',raw)
        source=a.adapted_source();self.assertIn("files['prelaunch-binding.json']=_BINDING_RAW",source)
        self.assertNotIn("'fixture/reference.npz'",source);self.assertNotIn("'fixture/host-matrix.npz'",source)
    def test_inherited_collector_ack_unchanged(self):
        parent=a.load(a.PARENT,'qualified_parent_custody_test')
        m=dict(job='synthetic-runtime',namespace='/home/ubuntu/synthetic-runtime')
        for progress in (False,True):self.assertEqual(a.collector_source(m,progress),parent.collector_source(m,progress))
        self.assertEqual(a.acknowledgement_source(m,'0'*64),parent.acknowledgement_source(m,'0'*64))
    def test_both_synthetic_payload_joins(self):
        arms,_,_,_=synthetic_pair()
        with tempfile.TemporaryDirectory(dir=a.HERE) as folder:
            for pol,arm in enumerate(arms):
                root=Path(folder)/str(pol);put(root,arm['files'])
                result=p.validate(root,arm['manifest']);self.assertEqual(result['accumulation_policy'],pol)
    def test_binding_and_policy_mutations(self):
        arms,binding,raw,sha=synthetic_pair();self.assertEqual(p.check_binding(raw,sha),binding)
        for changed in (True,1.,-1,2,None):
            with self.assertRaises(ValueError):p.policy(changed)
        for path,value in [('runtime_outcomes_observed',True),('audit_source',dict(p.AUDIT_ID,bytes=0)),('local_reference_sha256','0'*64)]:
            bad=copy.deepcopy(binding);bad[path]=value;blob=encode(bad)
            with self.assertRaises(ValueError):p.check_binding(blob,p.ident(blob)['sha256'])
        with self.assertRaises(ValueError):p.check_binding(raw,'0'*64)
        bad=copy.deepcopy(binding);del bad['policies']['1'];blob=encode(bad)
        with self.assertRaises(ValueError):p.check_binding(blob,p.ident(blob)['sha256'])
        for pol,arm in enumerate(arms):
            for key,value in [('accumulation_policy',1-pol),('abi',29),('max_low_memory_end',True),('stored_compute_images',34),('static_audit_sha256','0'*64)]:
                bad=copy.deepcopy(arm['admission']);bad[key]=value
                with self.assertRaises(ValueError):p.check_admission(bad,pol,binding)
    def test_reference_payload_missing_aux_and_false_receipt_rejected(self):
        arms,_,_,_=synthetic_pair()
        with tempfile.TemporaryDirectory(dir=a.HERE) as folder:
            root=Path(folder);arm=arms[1];put(root,arm['files'])
            bad=copy.deepcopy(arm['manifest']);bad['files']['fixture/reference.npz']=p.ident(b'forbidden')
            with self.assertRaises(ValueError):p.validate(root,bad)
            bad=copy.deepcopy(arm['manifest']);del bad['files']['build/east/out0.elf']
            with self.assertRaises(ValueError):p.validate(root,bad)
            bad=copy.deepcopy(arm['manifest']);bad['compile_receipt_sha256']='0'*64
            with self.assertRaises(ValueError):p.validate(root,bad)
    def test_all35_arithmetic_static_policy_rejections(self):
        arms,_,_,_=synthetic_pair()
        for pol,arm in enumerate(arms):
            for key,value in [('accumulation_policy',1-pol),('arith_status_objects',34),('arith_status_bytes_per_image',31),('all_arith_status_initializers_zero',False)]:
                bad=copy.deepcopy(arm['static']);bad[key]=value
                with self.assertRaises(ValueError):p.check_independent_proofs(arm['admission'],bad,arm['source'],pol)
    def test_both_actual_style_evidence_folders_required(self):
        arms,_,raw,sha=synthetic_pair()
        with tempfile.TemporaryDirectory(dir=a.HERE) as folder:
            root=Path(folder);put(root,{'binding.json':raw})
            paths=[]
            for pol,arm in enumerate(arms):
                target=root/str(pol);put(target,dict(arm['evidence'],**{'admission.json':arm['files']['admission.json']}));paths.append(target/'admission.json')
            self.assertEqual(a.check_pair(root/'binding.json',sha,*paths)[0],raw)
            # An absent second admission blocks before _parent_prepare is reached.
            with self.assertRaises((ValueError,FileNotFoundError)):a.check_pair(root/'binding.json',sha,paths[0],root/'missing.json')
            with self.assertRaises(ValueError):a.check_pair(root/'binding.json',sha,*reversed(paths))
            (paths[1].parent/'static.json').write_bytes(b'changed')
            with self.assertRaises(ValueError):a.check_pair(root/'binding.json',sha,*paths)
    def test_session_equivalence_and_local_module_resolution(self):
        arms,_,raw,sha=synthetic_pair()
        loaded=a.load(a.HERE/'remote_runtime.py','selective_local_collection_path_test')
        with tempfile.TemporaryDirectory(dir=a.HERE) as folder:
            for pol,arm in enumerate(arms):
                root=Path(folder)/str(pol)
                put(root,{'contract.py':arm['files']['contract.py'],'admission.json':arm['files']['admission.json'],'binding.json':raw})
                def check(value):return loaded.verify_session(value,pol,contract_path=root/'contract.py',admission_path=root/'admission.json',binding_path=root/'binding.json',binding_sha=sha)
                value=session(pol,arm['admission']);self.assertEqual(check(value),PORTABLE.verify_session(value,pol))
                for key,changed in [('numerical_acceptance',True),('matrix_h2d',1),('readback_complete',False),('H_applications_cap',401),('accumulation_policy',1-pol)]:
                    bad=copy.deepcopy(value);bad[key]=changed
                    with self.assertRaises(ValueError):check(bad)
                    with self.assertRaises(ValueError):PORTABLE.verify_session(bad,pol)
                with self.assertRaises(ValueError):loaded.verify_session(value,pol,contract_path=root/'contract.py',admission_path=root/'admission.json',binding_path=root/'binding.json',binding_sha='0'*64)
    def test_preparation_deadline_rejected_before_writes(self):
        with patch.object(a.time,'time',return_value=a.DEADLINE-4799):
            with self.assertRaises(ValueError):a.prepare(0,'unused','0'*64,'a','b','c','d','e','f','13.49.240.46','v1',3600)
    def test_explicit_required_prepare_cli(self):
        with patch('sys.argv',['adapter.py','prepare','--output','unused']):
            with self.assertRaises(ValueError):a.main()

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,required=True);args=parser.parse_args()
    args.output.mkdir(parents=True,exist_ok=False)
    stream=io.StringIO();result=unittest.TextTestRunner(stream=stream,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests))
    (args.output/'tests.txt').write_text(stream.getvalue(),encoding='utf8')
    report=dict(status='PASS_SOURCE_ONLY_SYNTHETIC_TESTS' if result.wasSuccessful() else 'FAIL_SOURCE_ONLY_SYNTHETIC_TESTS',
       groups=result.testsRun,failures=len(result.failures),errors=len(result.errors),network=False,actual_prepare=False,compiler=False,runtime=False,
       sources={name:p.ident((a.HERE/name).read_bytes()) for name in ('adapter.py','provenance.py','remote_runtime.py','test_adapter.py')})
    (args.output/'result.json').write_text(json.dumps(report,indent=2),encoding='utf8');print(json.dumps(report))
    raise SystemExit(0 if result.wasSuccessful() else 2)
