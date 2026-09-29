"""Bounded local negative tests; no actual admission publication or remote action."""
import copy
import io
import json
from pathlib import Path
import socket
import subprocess
import unittest
from unittest import mock
import numpy as np  # Preload before blocking all writes and subprocess/network calls.
import assemble as a


class Admission(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.contract=a.module('contract')
        cls.candidate=a.closed_json(a.raw(a.CANDIDATE/'manifest.json'))
        cls.kernel=a.raw(a.CANDIDATE/'source/kernel.csl').decode()
        cls.layout=a.raw(a.CANDIDATE/'source/layout.csl').decode()
        cls.rpc=a.closed_json(a.raw(a.RETURNED/'build/bin/out_rpc.json'))
        cls.prepared=a.closed_json(a.raw(a.COMPILE/'preparation.json'))
        cls.control,cls.ack,_,_=a.dependencies()
        cls.ackblobs={n:a.raw(a.COMPILE/'acknowledgement-v1'/n) for n in a.ACK_CAPTURE_PINS}
        opened=Path.open
        def readonly_open(path,mode='r',*args,**kwargs):
            if any(c in mode for c in 'wax+'):
                raise AssertionError('No file writes during actual read-only verification')
            return opened(path,mode,*args,**kwargs)
        with mock.patch.object(subprocess,'run',side_effect=AssertionError('No subprocess')), \
             mock.patch.object(subprocess,'Popen',side_effect=AssertionError('No subprocess')), \
             mock.patch.object(socket,'create_connection',side_effect=AssertionError('No network')), \
             mock.patch.object(socket.socket,'connect',side_effect=AssertionError('No network')), \
             mock.patch.object(Path,'mkdir',side_effect=AssertionError('No directory publication')), \
             mock.patch.object(Path,'open',readonly_open):
            cls.actual,cls.blobs=a.verify()

    def rpc_check(self,rpc=None,kernel=None,layout=None,exports=None):
        return a.check_rpc(rpc if rpc is not None else self.rpc,
            kernel if kernel is not None else self.kernel,layout if layout is not None else self.layout,
            exports if exports is not None else self.candidate['exports'],self.contract)

    def test_actual_readonly_join_and_explicit_limits(self):
        a.check_admission(self.actual)
        self.assertEqual(self.actual['status'],'PASS_ACTUAL_COMPILE_ADMISSION')
        self.assertEqual(len(self.actual['source_inventory']),1004)
        self.assertEqual(len(self.actual['build_inventory']),1018)
        self.assertEqual(set(self.blobs),a.EVIDENCE_NAMES)
        self.assertTrue(self.actual['compile_ack_verified'])
        self.assertFalse(self.actual['runtime_admitted'])
        self.assertFalse(self.actual['full_runtime_CSR_persistence_verified'])
        self.assertFalse(self.actual['actual_ELF_dynamic_symbol_addresses_replayed'])
        self.assertFalse(any(a.HERE.glob('admission-v*')))

    def test_actual_rpc_join_including_float_pointer_bits(self):
        p=self.rpc_check()
        self.assertEqual((p['array_exports'],p['function_exports'],p['transfer_count']),(20,1,28))
        rows={r['name']:r for r in self.rpc['rpc_symbols']}
        self.assertEqual(rows['precheck_result']['type'],'[*]f32')
        self.assertEqual(self.contract.COMMON['precheck_result'],(4,'u4'))

    def test_rpc_names_ids_and_closed_records(self):
        variants=[]
        q=copy.deepcopy(self.rpc);q['rpc_symbols'].append(copy.deepcopy(q['rpc_symbols'][0]));variants.append(q)
        q=copy.deepcopy(self.rpc);q['rpc_symbols'][0]['name']='unexpected';variants.append(q)
        q=copy.deepcopy(self.rpc);q['rpc_symbols'][0]['id']=True;variants.append(q)
        q=copy.deepcopy(self.rpc);q['rpc_symbols'][0]['id']=q['rpc_symbols'][1]['id'];variants.append(q)
        q=copy.deepcopy(self.rpc);q['rpc_symbols'][0]['id'],q['rpc_symbols'][1]['id']=q['rpc_symbols'][1]['id'],q['rpc_symbols'][0]['id'];variants.append(q)
        q=copy.deepcopy(self.rpc);q['extra']=0;variants.append(q)
        q=copy.deepcopy(self.rpc);q['rpc_symbols'][0]['extra']=0;variants.append(q)
        for q in variants:
            with self.assertRaises((ValueError,KeyError)):
                self.rpc_check(q)

    def test_rpc_types_targets_mutability_and_start(self):
        for name,field,value in (('csr_values','type','[*]u32'),('pilot_input_bits','sym_name','output_ptr'),
            ('input_bits','immutable',False),('start','kind','Var'),('start','type','fn()void')):
            q=copy.deepcopy(self.rpc)
            next(r for r in q['rpc_symbols'] if r['name']==name)[field]=value
            with self.assertRaises(ValueError):self.rpc_check(q)

    def test_source_pointer_extent_and_export_mutations(self):
        for old,new in (('var input_ptr: [*]u32 = &input_bits;','var input_ptr: [*]u32 = &output_bits;'),
            ('var pilot_input_bits = @zeros([6]u32);','var pilot_input_bits = @zeros([7]u32);'),
            ('const CAP: u16 = 1327;','const CAP: u16 = 1328;'),
            ('@export_symbol(start);','@export_symbol(other_start);')):
            self.assertIn(old,self.kernel)
            with self.assertRaises(ValueError):self.rpc_check(kernel=self.kernel.replace(old,new))
        with self.assertRaises(ValueError):self.rpc_check(layout=self.layout.replace('@export_name("csr_values", [*]f32, true);',
            '@export_name("csr_values", [*]u32, true);'))
        with self.assertRaises(ValueError):self.rpc_check(kernel=self.kernel+'\n@export_symbol(extra);')

    def test_manifest_extents_and_portable_prefixes(self):
        q=copy.deepcopy(self.candidate['exports']);q['pilot_status'][1]=23
        with self.assertRaises(ValueError):self.rpc_check(exports=q)
        q=copy.deepcopy(self.candidate['exports']);q['owner_tag'][1]=True
        with self.assertRaises(ValueError):self.rpc_check(exports=q)
        with mock.patch.dict(self.contract.MATRIX,csr_values=(1327,'u4')):
            with self.assertRaises(ValueError):self.rpc_check()

    def test_captured_ack_source_intent_stdout_transport(self):
        a.check_ack(self.ackblobs,self.prepared['manifest'],self.prepared['command'],self.ack.REMOTE)
        for name in ('remote-source.py','stdout.txt','stderr.txt'):
            q=dict(self.ackblobs);q[name]=q[name]+b'\nincorrect'
            with self.assertRaises((ValueError,json.JSONDecodeError)):
                a.check_ack(q,self.prepared['manifest'],self.prepared['command'],self.ack.REMOTE)
        for file,key,value in (('intent.json','timeout_seconds',True),('intent.json','automatic_retry',True),
            ('intent.json','source',dict(bytes=1,sha256='0'*64)),('intent.json','command',['ssh','wrong-host']),
            ('transport-result.json','returncode',False),('transport-result.json','ssh_known_terminated',False),
            ('transport-result.json','ssh_processes_requested',True),('transport-result.json','automatic_retry',True),
            ('result.json','all_jobs_received',1),('result.json','receipt_sha256','0'*64)):
            q=dict(self.ackblobs);v=a.closed_json(q[file]);v[key]=value;q[file]=json.dumps(v).encode()
            with self.assertRaises(ValueError):a.check_ack(q,self.prepared['manifest'],self.prepared['command'],self.ack.REMOTE)

    def test_ack_source_binds_exact_historical_namespace(self):
        m=copy.deepcopy(self.prepared['manifest']);m['namespace']+='-other'
        with self.assertRaises(ValueError):a.check_ack(self.ackblobs,m,self.prepared['command'],self.ack.REMOTE)
        q=dict(self.ackblobs);q['extra.txt']=b'x'
        with self.assertRaises(ValueError):a.check_ack(q,self.prepared['manifest'],self.prepared['command'],self.ack.REMOTE)

    def test_historical_compile_scope_rejects_mutations(self):
        for field,value in (('namespace',a.NAMESPACE+'-other'),('job','other'),('kind','runtime'),('arm','sparse'),
            ('candidate_manifest_sha256','0'*64),('compile_seconds',True),('automatic_retry',0),('boot_id','other')):
            m=copy.deepcopy(self.prepared['manifest']);m[field]=value
            with self.assertRaises(ValueError):a.check_manifest(m)

    def test_admission_typed_counts_pins_namespace_and_limits(self):
        for field,value in (('ABI',True),('ABI',30),('runtime_sessions_requested',False),('stored_compute_images',35),
            ('max_low_memory_end',48129),('compile_ack_verified',1),('compile_namespace',a.NAMESPACE+'-other'),
            ('source_manifest_sha256','0'*64),('cold_input_sha256','0'*64),('full_runtime_CSR_persistence_verified',True),
            ('runtime_admitted',True),('actual_ELF_dynamic_symbol_addresses_replayed',True)):
            q=copy.deepcopy(self.actual);q[field]=value
            with self.assertRaises(ValueError):a.check_admission(q)

    def test_admission_extra_files_and_fields(self):
        q=copy.deepcopy(self.actual);q['extra']=1
        with self.assertRaises(ValueError):a.check_admission(q)
        for field in ('source_inventory','build_inventory','evidence_files'):
            q=copy.deepcopy(self.actual);q[field]['extra.npz']=dict(bytes=1,sha256='0'*64)
            with self.assertRaises(ValueError):a.check_admission(q)
        q=copy.deepcopy(self.actual);q['producer_identities']['driver']['sha256']='0'*64
        with self.assertRaises(ValueError):a.check_admission(q)

    def test_closed_json_and_paths(self):
        for data in (b'{"a":1,"a":2}',b'{"a":NaN}',b'{"a":Infinity}'):
            with self.assertRaises(ValueError):a.closed_json(data)
        for name in ('../x','/x','a/../b','a\\b','C:/x','a//b','./a','.',None):
            with self.assertRaises(ValueError):a.safe(name)

    def test_output_refusal_precedes_verification(self):
        for output in (Path('admission-v1'),a.HERE/'wrong-v1',a.ROOT/'admission-v1',a.HERE):
            with mock.patch.object(a,'verify',side_effect=AssertionError('Must reject before reads')):
                with self.assertRaises(ValueError):a.publish(output)


if __name__=='__main__':
    unittest.main()
