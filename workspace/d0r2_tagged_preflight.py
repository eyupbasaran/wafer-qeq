"""Read-only final preclaim qualification for the frozen D0R2 v2 source."""

from __future__ import annotations

import hashlib
import importlib.util
import sys
from pathlib import Path


SOURCE_ROOT = Path("/home/ubuntu/wafer-qeq-d0r2-source-v2")
RUNNER_PATH = SOURCE_ROOT / "tools/run_exp016_d0r2_generic_compat_probe.py"


def digest(module: object, value: object) -> str:
    return hashlib.sha256(module._canonical(value)).hexdigest()


def main() -> int:
    spec = importlib.util.spec_from_file_location(
        "_waferqeq_exp016_d0r2_tagged_preflight",
        RUNNER_PATH,
    )
    if spec is None or spec.loader is None:
        raise RuntimeError("runner import specification is unavailable")
    runner = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = runner
    spec.loader.exec_module(runner)

    plan, plan_identity = runner._load_plan()
    source_first = runner._source_snapshot()
    source_second = runner._source_snapshot()
    control_first = runner._control_snapshot()
    control_second = runner._control_snapshot()
    launcher_first = runner._launcher_custody_snapshot()
    launcher_second = runner._launcher_custody_snapshot()
    repository_first = runner._repository_controls_snapshot()
    repository_second = runner._repository_controls_snapshot()

    git_custody = runner._git_custody(
        plan_identity=plan_identity,
        source_records=source_first,
        repository_controls=repository_first,
    )
    forbidden_keys, forbidden_aliases = runner._forbidden_environment()
    census = runner._process_census()
    unexpected = runner._unexpected_processes(census)
    runner._assert_preclaim_campaign_absent(
        runner.EVIDENCE_ROOT,
        runner.RUN_NAME,
    )

    equalities = {
        "control": control_first == control_second,
        "launcher": launcher_first == launcher_second,
        "repository": repository_first == repository_second,
        "source": source_first == source_second,
    }
    record = {
        "campaign_absent": True,
        "environment": {
            "clean": not forbidden_keys and not forbidden_aliases,
            "forbidden_aliases": forbidden_aliases,
            "forbidden_keys": forbidden_keys,
        },
        "git": git_custody,
        "toolchain_launch_counts": {
            "compiler": 0,
            "runtime": 0,
            "simulator": 0,
            "version_probe": 0,
            "wse": 0,
        },
        "plan": plan_identity,
        "processes": {
            "quiet": not unexpected,
            "same_uid_count": len(census),
            "unexpected_count": len(unexpected),
        },
        "schema": "waferqeq.exp016.d0r2-tagged-preflight.v1",
        "snapshots": {
            "control": {
                "first_sha256": digest(runner, control_first),
                "identical": equalities["control"],
                "second_sha256": digest(runner, control_second),
            },
            "launcher": {
                "first_sha256": digest(runner, launcher_first),
                "identical": equalities["launcher"],
                "second_sha256": digest(runner, launcher_second),
            },
            "repository": {
                "first_sha256": digest(runner, repository_first),
                "identical": equalities["repository"],
                "second_sha256": digest(runner, repository_second),
            },
            "source": {
                "first_sha256": digest(runner, source_first),
                "identical": equalities["source"],
                "second_sha256": digest(runner, source_second),
            },
        },
    }
    sys.stdout.buffer.write(runner._canonical(record) + b"\n")
    qualified = (
        all(equalities.values())
        and record["environment"]["clean"] is True
        and record["processes"]["quiet"] is True
        and plan["run_name"] == runner.RUN_NAME
    )
    return 0 if qualified else 1


if __name__ == "__main__":
    raise SystemExit(main())
