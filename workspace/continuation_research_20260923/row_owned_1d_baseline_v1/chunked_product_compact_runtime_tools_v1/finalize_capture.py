"""Saved compact capture audit only; native custody must be joined separately."""
import audit
import check_session

EXPECTED_OUTPUT_SHA='8545a2e1082f9ab8a90f1ccefc04c35736e9a0a111d167f2b528e4d7fa406b60'
BASELINE_RECEIPT='e97664e914cf54fa16d130ad0e3401a274578cac61be70a9103272b1f112dacc'

def bitwise_gate(output_bits):
    words=audit.bits(output_bits,'Chunked output',output=True)
    actual=audit.digest(words.tobytes());equal=actual==EXPECTED_OUTPUT_SHA
    return dict(status='PASS_ALL3000_OUTPUT_WORDS_IDENTICAL' if equal else 'FAIL_ALL3000_OUTPUT_WORDS_DIFFER',
        all_3000_output_words_bitwise_equal=equal,output_words=3000,
        expected_output_bits_sha256=EXPECTED_OUTPUT_SHA,observed_output_bits_sha256=actual,
        baseline_runtime_receipt_sha256=BASELINE_RECEIPT,criterion_frozen_before_chunked_native_run=True)

def classify(numeric,bitwise):
    audit.need(numeric['status']=='PASS_INDEPENDENT_NUMERICAL_AUDIT_COMPLETED'
        and type(numeric['all_cases_pass_screen']) is bool,'Explicit completed unchanged numerical screen')
    equal=bitwise['all_3000_output_words_bitwise_equal']
    audit.need(type(equal) is bool and bitwise['expected_output_bits_sha256']==EXPECTED_OUTPUT_SHA
        and bitwise['output_words']==3000 and bitwise['baseline_runtime_receipt_sha256']==BASELINE_RECEIPT,
        'Prospective all-word equivalence gate')
    if not equal:return 'COMPACT_CAPTURE_OUTPUT_BITS_DIFFER'
    return 'PASS_COMPACT_CAPTURE_SCREEN_CUSTODY_PENDING' if numeric['all_cases_pass_screen'] else 'COMPACT_CAPTURE_NUMERICALLY_NOT_ACCEPTED'

def finalize_capture(output,expected_capture,q,prefix,fixture_dir):
    protocol,capture=check_session.check_session(output,expected_capture,q,prefix)
    numeric=audit.audit_output(capture['final_output_bits'],capture['final_input_bits'],fixture_dir)
    bitwise=bitwise_gate(capture['final_output_bits'])
    return dict(status=classify(numeric,bitwise),protocol=protocol,numerical=numeric,bitwise=bitwise,
        native_execution_proven=False,custody_pending=True,actual_successful_compile_receipt_and_ack_required=True,
        runtime_receipt_and_ack_required=True,independent_full_elf_and_initializer_replay_required=True,
        gather_replicas_sampled=1,gather_replicas_total=1000,complete_gather_verified=False,
        complete_runtime_matrix_persistence_verified=False,full_solver_qualified=False,performance_claimed=False)
