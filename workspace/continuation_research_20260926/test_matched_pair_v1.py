import copy
import json
from pathlib import Path
import unittest
import audit_matched_pair_v1 as a

HERE=Path(__file__).resolve().parent


class TerminalTests(unittest.TestCase):
    def records(self):
        root=HERE/'dense_natural_runtime_v1'
        paths=('retrieval-v1/retrieved/logs/runtime.status.json','retrieval-v1/retrieved/operation.json',
            'acknowledgement-v1/result.json','acknowledgement-v1/stdout.txt','acknowledgement-v1/transport-result.json')
        data=[json.loads((root/p).read_bytes()) for p in paths]
        return data+[data[2]['job'],data[2]['receipt_sha256']]

    def test_real_dense_terminal_custody_fields(self):
        a.clean_terminal(*self.records())

    def test_failure_and_fatal_never_pass(self):
        for key,value in (('timeout',True),('simulator_fatal','fatal'),('known_terminated',False),
                          ('returncode',2),('descendants_after_leader_exit',[999])):
            data=self.records(); data[0][key]=value
            with self.assertRaises(ValueError): a.clean_terminal(*data)

    def test_operation_scope_mutations_rejected(self):
        for key,value in (('compile_invocations',1),('runtime_sessions_requested',2),
                          ('simulator_fatal','fatal'),('all_input_files_preserved',False)):
            data=self.records(); data[1][key]=value
            with self.assertRaises(ValueError): a.clean_terminal(*data)

    def test_unreceived_wrong_receipt_or_shutdown_rejected(self):
        for key,value in (('all_jobs_received',False),('receipt_sha256','0'*64),('shutdown_requested',True),
                          ('remote_evidence_modified',True),('deadline_uptime',1)):
            data=self.records(); data[2][key]=value; data[3]=copy.deepcopy(data[2])
            with self.assertRaises(ValueError): a.clean_terminal(*data)

    def test_ACK_output_mismatch_rejected(self):
        data=self.records(); data[3]['job']='other'
        with self.assertRaises(ValueError): a.clean_terminal(*data)

    def test_uncertain_or_retried_ACK_rejected(self):
        for key,value in (('automatic_retry',True),('ssh_processes_requested',2),
                          ('ssh_processes_requested',True),('returncode',255),('ssh_known_terminated',False)):
            data=self.records(); data[4][key]=value
            with self.assertRaises(ValueError): a.clean_terminal(*data)

    def test_actual_local_dependency_hashes(self):
        self.assertEqual(len(a.pinned_dependencies()),6)


if __name__=='__main__': unittest.main()
