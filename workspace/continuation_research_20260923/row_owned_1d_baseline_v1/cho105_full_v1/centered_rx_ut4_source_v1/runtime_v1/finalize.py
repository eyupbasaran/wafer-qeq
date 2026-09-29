"""Saved raw-session/terminal audit, deliberately independent of remote custody."""
import numpy as np
import contract as c
import check_session
from prepare_fixture import load_auditor,source_arrays
def audit_saved_output(output,expected_capture,fixture,expected_provenance,problem=None):
    auditor=load_auditor()
    if problem is None:problem=auditor.load_problem()
    expected=np.concatenate((problem['chi32_permuted'].reshape(5,7,3),problem['B32_permuted'].reshape(5,7,3)),axis=2).view('u4')
    c.need(np.array_equal(fixture['aux_input_bits'],expected),'Original uncentered chi/B matches independent problem')
    for n in c.PREFIX:
        extent=4 if n=='csr_rowptr' else 16
        c.need(np.array_equal(fixture[n][:,:,:extent],problem['prefix'][n].reshape(5,7,extent)),'Independent CSR prefix '+n)
    session,terminal=check_session.check_session(output,expected_capture,fixture,expected_provenance)
    numerical=auditor.audit_terminal(terminal,problem)
    return dict(status='PASS_LOCAL_RAW_AND_TERMINAL_AUDIT_COMPLETED',terminal_outcome=numerical['status'],
        native_execution_proven=False,hardware_execution=False,full_solver_qualified=False,performance_claimed=False,
        exact_compile_and_runtime_custody_join_pending=True,native_endpoint_candidate_pending_custody=bool(numerical.get('online_and_independent_endpoint_pass',False)),
        runtime_sessions_executed_by_this_audit=0,network_connections=0,session=session,numerical=numerical,
        native_center_cache_exported=False,native_centering_trajectory_replayed=False,original_problem_endpoint_gates_unchanged=True)
