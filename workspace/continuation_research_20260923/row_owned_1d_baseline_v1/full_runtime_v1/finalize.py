"""Local saved-terminal join; external runtime custody adapter is deliberately deferred."""
import numpy as np
import contract as c
import check_session
from prepare_fixture import load_auditor


def audit_saved_output(output,expected_capture,fixture,expected_provenance,problem=None):
    """Pure local audit. A caller must authenticate expected IDs before invoking.

    This function never claims native execution from self-reported capture flags.
    The future outer controller must join the actual compile/runtime receipt,
    complete returned inventory, local ELF/CSR replay, and exact ACK separately.
    """
    auditor=load_auditor()
    if problem is None:problem=auditor.load_problem()
    expected_input=np.concatenate((problem['chi32_permuted'].reshape(25,40,3),
        problem['B32_permuted'].reshape(25,40,3)),axis=2).view('u4')
    c.need(np.array_equal(fixture['pilot_input_bits'],expected_input),'Fixture matches independent cold chi/B')
    for n in c.PREFIX:
        c.need(np.array_equal(fixture[n],problem['prefix'][n].reshape(fixture[n].shape)),'Fixture matches independently pinned prefix '+n)
    session,terminal=check_session.check_session(output,expected_capture,fixture,expected_provenance)
    numerical=auditor.audit_terminal(terminal,problem)
    return dict(status='PASS_LOCAL_RAW_AND_TERMINAL_AUDIT_COMPLETED',terminal_outcome=numerical['status'],
        native_execution_proven=False,hardware_execution=False,full_solver_qualified=False,
        performance_claimed=False,exact_compile_and_runtime_custody_join_pending=True,
        native_endpoint_candidate_pending_custody=bool(numerical.get('online_and_independent_endpoint_pass',False)),
        runtime_sessions_executed_by_this_audit=0,network_connections=0,
        session=session,numerical=numerical)
