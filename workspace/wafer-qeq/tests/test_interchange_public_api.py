from __future__ import annotations

import waferqeq_interchange
import waferqeq_interchange.qeq_operator_v2 as qeq_operator_v2


def test_interchange_package_reexports_the_frozen_public_api() -> None:
    assert tuple(waferqeq_interchange.__all__) == tuple(qeq_operator_v2.__all__)
    for name in qeq_operator_v2.__all__:
        assert getattr(waferqeq_interchange, name) is getattr(qeq_operator_v2, name)
