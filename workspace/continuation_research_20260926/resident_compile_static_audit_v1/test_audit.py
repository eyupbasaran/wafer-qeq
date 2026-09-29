"""Synthetic orchestration and in-memory historical CSR mutations; no runtime."""
import copy
import json
from pathlib import Path
import struct
import tempfile
import types
import unittest
from unittest.mock import patch
import audit


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.init = audit.initializer_audit()
        cls.manifest = json.loads(audit.pinned(audit.CANDIDATE/'manifest.json', audit.CANDIDATE_SHA))
        cls.objects, cls.owners = cls.init.expected(cls.manifest)
        cls.reader = cls.init.parser(cls.objects)
        cls.old = audit.SESSION/'dense_natural_compile_v1/retrieval-v1/retrieved/build/bin/out_0_0.elf'

    def test_exact_resident_manifest_4000_objects(self):
        self.assertEqual(len(self.owners),1000)
        self.assertEqual(sum(map(len,self.owners.values())),4000)
        self.assertEqual(set(self.objects),{'owner_tag','csr_values','csr_columns','csr_rowptr'})

    def test_wrong_scope_rejected(self):
        for key,value in [('schema','matched-full3000-operator-source-v1'),('operator_entries',2),
                          ('arm','sparse'),('cold_start',False),('max_updates',201),
                          ('runtime_contract_ready',True),('RHS',2)]:
            with self.subTest(key=key):
                m=copy.deepcopy(self.manifest);m[key]=value
                with self.assertRaises(ValueError):self.init.expected(m)

    def test_missing_duplicate_owner_bad_abi_rejected(self):
        for mutation in ('missing','duplicate','owner','extent'):
            with self.subTest(mutation=mutation):
                m=copy.deepcopy(self.manifest)
                if mutation=='missing':m['initializers'].pop()
                elif mutation=='duplicate':m['initializers'][-1]=m['initializers'][0]
                elif mutation=='owner':m['initializers'][0]['owner']=1000
                else:m['initializers'][0]['shape']=[1]
                with self.assertRaises(ValueError):self.init.expected(m)

    def test_closed_historical_elf_csr_and_in_memory_mutation(self):
        data=bytearray(audit.raw(self.old))
        parsed=self.init.replay_one(bytes(data),self.reader,self.owners)
        self.assertEqual(len(parsed['objects']),4)
        self.assertEqual(parsed['objects']['csr_values']['bytes'],1327*4)
        data[parsed['objects']['csr_values']['file_offset']]^=1
        with self.assertRaisesRegex(ValueError,'Exact linked initializer'):
            self.init.replay_one(bytes(data),self.reader,self.owners)

    def test_truncated_image_rejected(self):
        with self.assertRaises(ValueError):
            self.init.replay_one(audit.raw(self.old)[:500],self.reader,self.owners)

    def test_missing_compute_owner_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            build=Path(temp);(build/'bin').mkdir()
            (build/'bin/out_0_0.elf').write_bytes(audit.raw(self.old))
            with self.assertRaisesRegex(ValueError,'Exactly1000'):
                self.init.inspect_build(build,self.manifest)

    def test_changed_source_and_relabelled_manifest_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);source=dict(self.manifest['sources'])
            (root/'candidate-manifest.json').write_bytes(audit.raw(audit.CANDIDATE/'manifest.json'))
            with patch.object(audit,'inventory',return_value=source):audit.candidate_join(root)
            bad=dict(source);bad['kernel.csl']=dict(bytes=1,sha256='0'*64)
            def inv(path):return bad if Path(path)==root/'source' else source
            with patch.object(audit,'inventory',side_effect=inv):
                with self.assertRaisesRegex(ValueError,'unchanged'):audit.candidate_join(root)
            value=dict(self.manifest);value['operator_entries']=2
            (root/'candidate-manifest.json').write_text(json.dumps(value))
            with self.assertRaisesRegex(ValueError,'unrelabelled'):audit.candidate_join(root)

    @staticmethod
    def elf(end):
        data=bytearray(120);data[:6]=b'\x7fELF\x02\x01'
        struct.pack_into('<HHIQQQIHHHHHH',data,16,2,0,1,0,64,0,0,64,56,1,64,0,0)
        struct.pack_into('<IIQQQQQQ',data,64,1,6,120,0,0,0,end,1)
        return data

    def test_pt_load_exact_reserve_boundary(self):
        with tempfile.TemporaryDirectory() as temp:
            build=Path(temp);path=build/'a.elf';path.write_bytes(self.elf(48128))
            self.assertEqual(audit.load_headroom(build)['max_low_load_end'],48128)
            path.write_bytes(self.elf(48129))
            with self.assertRaisesRegex(ValueError,'reserve'):audit.load_headroom(build)

    def synthetic_operation(self,base):
        folder=base/'compile';root=folder/'retrieval-v1/retrieved'
        (root/'logs').mkdir(parents=True);(root/'build/bin').mkdir(parents=True)
        (root/'build/bin/mock.elf').write_bytes(self.elf(32000))
        pin=audit.ident(audit.raw(root/'build/bin/mock.elf'))
        image=dict(file='bin/mock.elf',**pin)
        mem=dict(stored_compute_images=1000,max_low_memory_end=32000,images=[image])
        headroom=audit.load_headroom(root/'build')
        package=dict(namespace=audit.NAMESPACE,job=audit.JOB,kind='compile',arm='dense',
            params=audit.PARAMS,automatic_retry=False,candidate_manifest_sha256=audit.CANDIDATE_SHA)
        op=dict(status='PASS_COMPILED_OPERATOR_STATIC_MEMORY_ONLY',compile_invocations=1,
            runtime_sessions_requested=0,automatic_retry=False,solver_accepted=False,performance_claimed=False,
            stored_compute_images=1000,static_memory_end=32000,max_low_load_end=32000,static_reserve_bytes=1024)
        process=dict(status='PASS_COMMAND',returncode=0,known_terminated=True,timeout=False,
            trace_limit_exceeded=False,simlog_limit_exceeded=False,hostlog_limit_exceeded=False,
            monitor_error=None,termination=None,spawn_error=None,descendants_after_leader_exit=[])
        def save(name,value):(root/name).write_text(json.dumps(value),encoding='utf8')
        save('package-manifest.json',package);save('operation.json',op)
        save('logs/compile.status.json',process);save('memory.json',mem)
        save('load-headroom.json',headroom);save('compiled-inventory.json',{'build/bin/mock.elf':pin})
        receipt=dict(job=audit.JOB,returncode=0,files=audit.inventory(root));save('retrieval-manifest.json',receipt)
        sha=audit.ident(audit.raw(root/'retrieval-manifest.json'))['sha256']
        prep=dict(manifest=package);retrieved=dict(receipt_sha256=sha,operation_returncode=0,operation=op);calls=[]
        def prepared(path):
            self.assertEqual(path,folder);calls.append('prepared');return prep
        def verify(path):
            self.assertEqual(path,folder);calls.append('verify-local');return prep,retrieved
        def inspect(build,manifest):
            self.assertEqual(build,root/'build');self.assertIs(manifest,self.manifest);calls.append('csr-inspect')
            return dict(compute_images=1000,initialized_objects_checked=4000,initialized_bytes_checked=7982000,images=[image])
        def meminspect(build,params,fabric_width,offset_x,offset_y):
            self.assertEqual(build,root/'build');self.assertEqual(params,audit.PARAMS)
            self.assertEqual((fabric_width,offset_x,offset_y),(47,4,1));calls.append('memory-inspect');return mem
        deps=(types.SimpleNamespace(prepared=prepared),types.SimpleNamespace(verify=verify),
            types.SimpleNamespace(inspect_build=inspect,scope_adaptation_sha256='a'*64,PARSER_SHA=self.init.PARSER_SHA),
            types.SimpleNamespace(inspect_build=meminspect))
        return folder,root,sha,deps,calls

    def test_actual_run_entrypoint_synthetic_success_scope_flags(self):
        with tempfile.TemporaryDirectory() as temp:
            base=Path(temp);folder,root,sha,deps,calls=self.synthetic_operation(base)
            def candidate(path):
                self.assertEqual(path,root);calls.append('candidate')
                return self.manifest,dict(bytes=1,sha256=audit.CANDIDATE_SHA)
            with patch.object(audit,'HERE',base),patch.object(audit,'dependencies',return_value=deps), \
                 patch.object(audit,'candidate_join',side_effect=candidate):
                self.assertEqual(audit.run(base/'result',folder,sha),0)
            value=json.loads((base/'result/result.json').read_bytes())
            self.assertEqual(value['status'],'PASS_RESIDENT_COMPILE_STATIC_CSR_AND_MEMORY_ONLY')
            self.assertEqual(calls,['prepared','verify-local','candidate','csr-inspect','memory-inspect','candidate'])
            for flag in ('runtime_admitted','ABI27_runtime_admitted','native_execution','actual_ack_verified',
                         'controller_liveness_verified','numerical_endpoint_accepted','performance_claimed'):
                self.assertIs(value[flag],False)

    def test_actual_run_wrong_receipt_fails_before_replay(self):
        with tempfile.TemporaryDirectory() as temp:
            base=Path(temp);folder,root,sha,deps,calls=self.synthetic_operation(base)
            with patch.object(audit,'HERE',base),patch.object(audit,'dependencies',return_value=deps):
                self.assertEqual(audit.run(base/'result',folder,'0'*64),2)
            self.assertEqual(calls,['prepared','verify-local'])

    def test_unreceipted_file_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            folder,root,sha,deps,calls=self.synthetic_operation(Path(temp))
            (root/'unexpected.txt').write_text('synthetic mutation')
            with self.assertRaisesRegex(ValueError,'Closed complete'):
                audit.receipt_join(deps[0],deps[1],folder,sha)

    def test_failed_compile_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            folder,root,sha,deps,calls=self.synthetic_operation(Path(temp))
            op=audit.read(root/'operation.json');op['status']='FAIL_MEMORY'
            (root/'operation.json').write_text(json.dumps(op))
            with self.assertRaisesRegex(ValueError,'Successful single'):
                audit.operation_join(root,dict(operation=op))

    def test_dependency_local_signatures(self):
        c,ack,init,memory=audit.dependencies()
        self.assertEqual(c.prepared.__code__.co_argcount,1)
        self.assertEqual(ack.verify.__code__.co_argcount,1)
        self.assertEqual(init.expected(self.manifest)[0],self.objects)


if __name__=='__main__':unittest.main(verbosity=2)
