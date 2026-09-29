"""Actual-ACK readback mechanics plus negative in-memory mutations only."""
import importlib.util
import json
from pathlib import Path
import unittest
from unittest.mock import patch
from uuid import uuid4

HERE=Path(__file__).resolve().parent
def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
a=module('test_admission_audit',HERE/'audit.py')
ad=module('test_admission_assembler',HERE/'admission.py')


class AdmissionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        adapter=a.module('test_actual_ack_adapter',a.ADAPTER,a.ADAPTER_SHA)
        cls.c,cls.ack=adapter.dependencies()
        cls.root=HERE.parent/'prevalidated_executor_v1/dense_compile_v1'
        cls.manifest=a.read(cls.root/'preparation.json')['manifest']
        cls.value=a.read(cls.root/'acknowledgement-v1/result.json')
        cls.receipt=cls.value['receipt_sha256']
        cls.ack_sha=a.ident(a.raw(cls.root/'acknowledgement-v1/result.json'))['sha256']

    def verify(self,record=None,receipt=None,ack_sha=None):
        return ad.verify_ack(a,self.c,self.ack,self.root,self.manifest,
                             self.receipt if receipt is None else receipt,
                             self.ack_sha if ack_sha is None else ack_sha,a.raw if record is None else record)

    def test_01_preserved_real_ack_mechanics(self):
        # This is the old dense compile ACK, not an SDK bridge admission.
        self.assertEqual(self.verify(),self.value)

    def test_02_wrong_receipt_or_hash_rejected(self):
        for kwargs in ({'receipt':'0'*64},{'ack_sha':'0'*64}):
            with self.assertRaises(ValueError):self.verify(**kwargs)

    def test_03_shutdown_and_received_state_mutations(self):
        for field,value in [('shutdown_requested',True),('all_jobs_received',False),('deadline_uptime',123),
                            ('remote_evidence_modified',True),('status','PASS_LOCAL_ACK_REVIEW_ONLY')]:
            changed=dict(self.value,**{field:value});encoded=json.dumps(changed).encode()
            def record(path):
                return encoded if Path(path).parent.name=='acknowledgement-v1' and Path(path).name in ('result.json','stdout.txt') else a.raw(path)
            with self.assertRaises(ValueError):self.verify(record=record,ack_sha=a.ident(encoded)['sha256'])

    def test_04_transport_and_source_mutations(self):
        for name in ('remote-source.py','transport-result.json','intent.json'):
            def record(path):
                data=a.raw(path)
                if Path(path).name!=name:return data
                if name=='remote-source.py':return data+b'\n# mutation'
                obj=json.loads(data)
                if name=='transport-result.json':obj['returncode']=2
                else:obj['ssh_processes_requested']=2
                return json.dumps(obj).encode()
            with self.assertRaises(ValueError):self.verify(record=record)

    def test_05_compile_v2_is_only_reviewed_budget_delta(self):
        v1=a.raw(HERE.parent/'sdk_bridge_compile_tools_v1/adapter.py')
        v2=a.pinned(a.ADAPTER,a.ADAPTER_SHA)
        self.assertEqual(v1.count(b'1680+5820'),1)
        self.assertEqual(v2,v1.replace(b'1680+5820',b'1680+4020'))
        self.assertEqual(self.c.DEADLINE-1680-4020,1790443500)

    def test_06_actual_audit_entrypoint_prepared_signature(self):
        adapter=a.module('signature_actual_sdk_adapter',a.ADAPTER,a.ADAPTER_SHA)
        output=HERE/('signature-test-audit-'+uuid4().hex)
        target=HERE/'never-created-sdk-compile'
        with patch.object(adapter,'dependencies',return_value=(self.c,self.ack)), \
             patch.object(adapter,'prepared',autospec=True,side_effect=RuntimeError('EXPECTED_SIGNATURE_STOP')) as prepared, \
             patch.object(a,'module',side_effect=lambda name,*args:adapter if name=='bridge_pinned_compile_adapter' else object()), \
             patch.object(a,'parent_and_matrix',return_value=(None,None)):
            self.assertEqual(a.run(output,target,'0'*64),2)
            prepared.assert_called_once_with(self.c,target)
        result=a.read(output/'result.json')
        self.assertEqual(result['error'],"RuntimeError('EXPECTED_SIGNATURE_STOP')")
        self.assertFalse(result['native_execution'])

    def test_07_actual_assembler_entrypoint_prepared_signature(self):
        adapter=a.module('signature_admission_sdk_adapter',a.ADAPTER,a.ADAPTER_SHA)
        target=(HERE/'never-created-sdk-compile').resolve()
        output=HERE/('signature-test-admission-'+uuid4().hex+'.json')
        with patch.object(ad,'load_audit',return_value=a), \
             patch.object(adapter,'dependencies',return_value=(self.c,self.ack)), \
             patch.object(adapter,'prepared',autospec=True,side_effect=RuntimeError('EXPECTED_SIGNATURE_STOP')) as prepared, \
             patch.object(a,'module',return_value=adapter):
            with self.assertRaisesRegex(RuntimeError,'EXPECTED_SIGNATURE_STOP'):
                ad.assemble(target,HERE/'absent-replay.json','0'*64,'0'*64,'0'*64,output)
            prepared.assert_called_once_with(self.c,target)
        self.assertFalse(output.exists())


if __name__=='__main__':unittest.main(verbosity=2)
