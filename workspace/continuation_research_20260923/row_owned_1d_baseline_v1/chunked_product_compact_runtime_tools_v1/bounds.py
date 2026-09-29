"""Pure prospective bound calculation; no selected default and no operation creation."""
def operation_bounds(runtime_seconds):
    if type(runtime_seconds) is not int or not 1<=runtime_seconds<=2400:
        raise ValueError('Explicit integer runtime_seconds in [1,2400] required')
    return dict(runtime_seconds=runtime_seconds,runner_seconds=runtime_seconds+180,
        outer_seconds=runtime_seconds+240,transport_seconds=runtime_seconds+480,
        overall_seconds=runtime_seconds+900,
        overall_margin_scope='900 seconds reserves local retrieval/verification and separate ACK; not an enforced ACK deadline',
        chosen_prospectively_required=True,fit_remaining_horizon_required=True,
        automatic_launch=False,automatic_retry=False)
