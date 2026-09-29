#!/usr/bin/env python3
"""Generate the G13 Q7 attempt-011 builder, qualifier, and 17-member tar locally."""

from __future__ import annotations

import hashlib
import importlib.util
import io
import json
import os
import stat
import sys
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REPO = ROOT / "wafer-qeq-m4"
G12 = "4082134d8c6b6a0137ae0dfb898d2bf026eb7d5e"
G12_TREE = "b5205b43444c042836e550c5dd0378aaaa954ea5"
G11 = "46a24df40d176eef849b004d0426399073ddb784"
G13 = "63b7b66052e047fbe867e852560dc030b9d99f19"
G13_TREE = "8812358521583a564222f47cc2614fce0b659ae8"
P12 = G12[:12]
P13 = G13[:12]
G13_BUNDLE = f"wafer-qeq-m4-g13-{P13}.bundle"
G13_BUNDLE_BYTES = 3_689_768
G13_BUNDLE_SHA256 = "edb36957e599b9b10ddd30ae0c46175f04b9cfc12cb042e59316a967490cd440"
BUILDER = f"m4-run002-q7-build-{P13}-v4.py"
QUALIFIER = f"m4-run002-q7-qualify-{P13}-attempt-011-v4.sh"
PACKAGE_BUILDER = "q7-attempt011-build-package-v1.py"
PACKAGE_TAR = f"wafer-qeq-m4-q7-package-{P13}-attempt-011.tar"
LEDGER = "m4_run002_q7_attempt010_unlaunched_endpoint_drift_ledger_v1.json"

SOURCE_BUILDER = "m4-run002-q7-build-4082134d8c6b-v3.py"
SOURCE_QUALIFIER = "m4-run002-q7-qualify-4082134d8c6b-attempt-010-v3.sh"
SOURCE_PACKAGE_BUILDER = "q7-attempt010-build-package-v1.py"

TARGETS = (BUILDER, QUALIFIER, PACKAGE_BUILDER, PACKAGE_TAR, LEDGER)


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def exact(text: str, old: str, new: str, count: int = 1) -> str:
    found = text.count(old)
    if found != count:
        raise SystemExit(f"PATCH_CARDINALITY_ERROR found={found} expected={count}: {old[:100]!r}")
    return text.replace(old, new)


def read_ascii(name: str) -> str:
    data = (ROOT / name).read_bytes()
    if b"\r" in data or b"\0" in data or not data.endswith(b"\n"):
        raise SystemExit(f"SOURCE_ENCODING_ERROR: {name}")
    return data.decode("ascii")


def file_identity(path: Path) -> tuple[int, str]:
    data = path.read_bytes()
    return len(data), digest(data)


def active_names(text: str) -> str:
    replacements = (
        (SOURCE_BUILDER, BUILDER),
        (SOURCE_QUALIFIER, QUALIFIER),
        (f"wafer-qeq-m4-q7-package-{P12}-attempt-010", f"wafer-qeq-m4-q7-package-{P13}-attempt-011"),
        (f"wafer-qeq-m4-g12-{P12}-q7-attempt-010", f"wafer-qeq-m4-g13-{P13}-q7-attempt-011"),
        (f"m4-run002-q7-preactivation-{P12}-attempt-010", f"m4-run002-q7-preactivation-{P13}-attempt-011"),
        (f"waferqeq-q7-unbound-control-{P12}-attempt-010", f"waferqeq-q7-unbound-control-{P13}-attempt-011"),
        ("ATTEMPT010", "ATTEMPT011"),
        ("Attempt-010", "Attempt-011"),
        ("attempt-010", "attempt-011"),
        ("attempt010", "attempt011"),
    )
    for old, new in replacements:
        text = text.replace(old, new)
    return text


def build_ledger() -> bytes:
    expected = {
        "q7-attempt010-build-package-v1.py": (19390, "d4731a0379ef36ee31822a53fd7a3effa3539917d4dc9717ef14e59675935577"),
        "q7-attempt010-known-hosts-v1": (95, "54a143596ae5edb071e560ae007781fe9618273be6a7c893f8159adb5412cebd"),
        "q7-attempt010-materialize-launch-v1.ps1": (82093, "07306b8949b7da376a04c2ef2de00973b29949a4c85c310975c7888896d28242"),
        "q7-attempt010-one-connection-driver-v1.template.sh": (150826, "9b088df714d34c4bf9ab6814921af4ad3680514b757c6d162c5324ea0dd6a460"),
        "q7-attempt010-one-connection-driver-v1.materialized-v1.sh": (994599, "a2a617deacb8f020feb9e74603b1b17ee4a0f65642c1d397c657f84a9dbbba8f"),
        "q7-attempt010-one-connection-transport-v1.local-harness.ps1": (72910, "952f19e503e022d50678a76e49934492601d9a75dd667fb0d4a991de726f43db"),
        SOURCE_QUALIFIER: (198025, "bcb9549b087d45aca8b00e57e794f69af071031d2735cc68bbd06aaa91425098"),
        f"wafer-qeq-m4-q7-package-{P12}-attempt-010.tar": (624640, "45fcf9611c40269837746d582a25dca54e73c434167599054520e68217a164ff"),
    }
    artifacts = {}
    for name, identity in expected.items():
        path = ROOT / name
        observed = file_identity(path)
        attrs = getattr(path.stat(), "st_file_attributes", 0)
        if observed != identity or not (attrs & stat.FILE_ATTRIBUTE_READONLY):
            raise SystemExit(f"ATTEMPT010_PRESERVATION_ERROR: {name}")
        artifacts[name] = {"bytes": observed[0], "read_only": True, "sha256": observed[1]}
    record = {
        "attempt": 10,
        "classification": "unlaunched-expired-endpoint-drift",
        "frozen_local_artifacts": artifacts,
        "network_activity": {
            "attempt010_ssh_connections": 0,
            "ledger_construction_connections": 0,
        },
        "replacement": {
            "attempt": 11,
            "governance_commit": G13,
            "new_public_ipv4": "13.60.31.131",
            "old_public_ipv4": "16.171.34.189",
            "private_ipv4": "172.31.47.234",
            "utc_window_end": "2026-09-04T23:59:59Z",
            "utc_window_start": "2026-09-02T00:00:00Z",
        },
        "remote_namespace_contract": {
            "basis": "attempt-010 controller Launch mode was never invoked",
            "must_be_asserted_absent_by_attempt011": True,
            "paths": [
                f"/home/ubuntu/wafer-qeq-m4-q7-package-{P12}-attempt-010",
                f"/home/ubuntu/wafer-qeq-m4-g12-{P12}-q7-attempt-010",
                f"/home/ubuntu/wafer-qeq-m4-g12-{P12}-q7-attempt-010-scratch",
                f"/home/ubuntu/wafer-qeq-m4-g12-{P12}-q7-attempt-010/results/m4-run002-q7-preactivation-{P12}-attempt-010",
                f"/home/ubuntu/wafer-qeq-m4-g12-{P12}-q7-attempt-010/provenance/qualifications/m4_sparse_multicast_run002_preactivation_v7.json",
                f"/home/ubuntu/wafer-qeq-m4-g12-{P12}-q7-attempt-010/results/m4-v2-run-002",
                f"/home/ubuntu/waferqeq-q7-unbound-control-{P12}-attempt-010.txt",
            ],
        },
        "schema": "waferqeq.m4-run002-q7-attempt010-unlaunched-endpoint-drift-ledger.v1",
        "status": "sealed-local-nonfailure-ledger",
        "version": 1,
    }
    return (json.dumps(record, sort_keys=True, indent=2, ensure_ascii=True) + "\n").encode("ascii")


def transform_builder() -> bytes:
    text = read_ascii(SOURCE_BUILDER)
    text = active_names(text)
    old_constants = f'''GOVERNANCE_COMMIT = "{G12}"
GOVERNANCE_TREE = "{G12_TREE}"
GOVERNANCE_PARENT_COMMIT = "{G11}"
GOVERNANCE_BUNDLE_NAME = "wafer-qeq-m4-g12-{P12}.bundle"
GOVERNANCE_BUNDLE_BYTES = 3704752
GOVERNANCE_BUNDLE_SHA256 = (
    "535b9e56d33893730e11bbb86d7fe7ccda7172fe3946fa3ced6350147bbf4c90"
)
G11_COMMIT = GOVERNANCE_PARENT_COMMIT
'''
    new_constants = f'''GOVERNANCE_COMMIT = "{G13}"
GOVERNANCE_TREE = "{G13_TREE}"
GOVERNANCE_PARENT_COMMIT = "{G12}"
GOVERNANCE_BUNDLE_NAME = "{G13_BUNDLE}"
GOVERNANCE_BUNDLE_BYTES = {G13_BUNDLE_BYTES}
GOVERNANCE_BUNDLE_SHA256 = (
    "{G13_BUNDLE_SHA256}"
)
G12_COMMIT = GOVERNANCE_PARENT_COMMIT
G11_COMMIT = "{G11}"
'''
    text = exact(text, old_constants, new_constants)
    text = exact(text, "        G11_COMMIT,\n        PRIOR_ACTIVATION_COMMIT,", "        G12_COMMIT,\n        G11_COMMIT,\n        PRIOR_ACTIVATION_COMMIT,")
    text = exact(text, "GOVERNANCE_PARENT_COMMIT != G11_COMMIT", "GOVERNANCE_PARENT_COMMIT != G12_COMMIT")
    text = exact(text, f'f"wafer-qeq-m4-g12-{{GOVERNANCE_COMMIT[:12]}}.bundle"', f'f"wafer-qeq-m4-g13-{{GOVERNANCE_COMMIT[:12]}}.bundle"')
    text = exact(text, "GATE_BYTES = 123462", "GATE_BYTES = 125151")
    text = exact(text, 'GATE_SHA256 = "5fbf48166809c92eccc8692771c178fc3b710734b6b494d50aa207cf28bf73e5"', 'GATE_SHA256 = "52cfa3bdbbb515beb72b1da036b13a5d79dc15087e1215de89a983531d3398a3"')
    text = exact(text, "WRAPPER_BYTES = 114319", "WRAPPER_BYTES = 115985")
    text = exact(text, 'WRAPPER_SHA256 = "8c17777cddd5594f380ca8d879833c9064c64e2a2627f0b66cf6c43a696938dd"', 'WRAPPER_SHA256 = "94d49244383bd337a0b5eb3dc8f1b261691049fe6433e54e93118aa596ca7a03"')
    text = text.replace('{"attempt": 10, "series": "q7"}', '{"attempt": 11, "series": "q7"}')
    # Only the current pre-builder evidence window changes; historical validators do not.
    active_window = r'''        re.fullmatch(
            r"2026-08-(?:1[7-9]|2[0-9]|3[01])T(?:[01][0-9]|2[0-3]):"
            r"[0-5][0-9]:[0-5][0-9]Z",
            utc_text,
        )'''
    text = exact(text, active_window, active_window.replace("2026-08-(?:1[7-9]|2[0-9]|3[01])", "2026-09-(?:0[2-4])"))
    text = exact(text, '        "g12-changes.actual",', '        "g13-changes.actual",\n        "g13-changes.expected",\n        "g12-changes.actual",')
    g12_start = "    g12_entries = (\n"
    g13_entries = '''    g13_entries = (
        ("A", "experiments/006_cho105_sparse_wse/M4_RUN002_ENDPOINT_AND_Q7_WINDOW_ERRATUM_2026-09-02.md"),
        ("M", "experiments/006_cho105_sparse_wse/commands_m4_sparse_multicast_run002.sh"),
        ("M", "experiments/006_cho105_sparse_wse/m4_run002_activation_gate.py"),
        ("M", "tests/test_experiment006_m4_run002_activation_gate.py"),
        ("M", "tests/test_experiment006_m4_run002_wrapper.py"),
    )
'''
    text = exact(text, g12_start, g13_entries + g12_start)
    text = exact(text, '    g12 = "".join(f"{status}\\t{path}\\n" for status, path in g12_entries).encode("utf-8")', '    g13 = "".join(f"{status}\\t{path}\\n" for status, path in g13_entries).encode("utf-8")\n    g12 = "".join(f"{status}\\t{path}\\n" for status, path in g12_entries).encode("utf-8")')
    comparison = '''    if (
        ev["tmp/g12-changes.actual"].data != g12
        or ev["tmp/g12-changes.expected"].data != g12
    ):
'''
    g13_comparison = '''    if (
        ev["tmp/g13-changes.actual"].data != g13
        or ev["tmp/g13-changes.expected"].data != g13
    ):
        fail(f"G13 exact five-path endpoint/window repair ledger differs from parent {G12_COMMIT}")
'''
    text = exact(text, comparison, g13_comparison + comparison)
    # Bind the new G13 erratum into source authentication and the candidate record.
    text = exact(text, '        "q7_namespace_erratum": gate.Q7_QUALIFICATION_NAMESPACE_ERRATUM_RELATIVE,', '        "q7_namespace_erratum": gate.Q7_QUALIFICATION_NAMESPACE_ERRATUM_RELATIVE,\n        "endpoint_window_erratum": gate.ENDPOINT_AND_Q7_WINDOW_ERRATUM_RELATIVE,')
    text = exact(text, '        "q7_namespace_erratum": (gate.KNOWN_Q7_QUALIFICATION_NAMESPACE_ERRATUM_BINDING),', '        "q7_namespace_erratum": (gate.KNOWN_Q7_QUALIFICATION_NAMESPACE_ERRATUM_BINDING),\n        "endpoint_window_erratum": (gate.KNOWN_ENDPOINT_AND_Q7_WINDOW_ERRATUM_BINDING),')
    text = exact(text, '        "q7_qualification_namespace_erratum": binding(\n            snaps["q7_namespace_erratum"],\n            gate.Q7_QUALIFICATION_NAMESPACE_ERRATUM_RELATIVE,\n        ),', '        "q7_qualification_namespace_erratum": binding(\n            snaps["q7_namespace_erratum"],\n            gate.Q7_QUALIFICATION_NAMESPACE_ERRATUM_RELATIVE,\n        ),\n        "endpoint_and_q7_window_erratum": binding(\n            snaps["endpoint_window_erratum"],\n            gate.ENDPOINT_AND_Q7_WINDOW_ERRATUM_RELATIVE,\n        ),')
    text = exact(text, '            q7_qualification_namespace_erratum_snapshot=gate_snapshot(\n                gate, src["q7_namespace_erratum"]\n            ),', '            q7_qualification_namespace_erratum_snapshot=gate_snapshot(\n                gate, src["q7_namespace_erratum"]\n            ),\n            endpoint_and_q7_window_erratum_snapshot=gate_snapshot(\n                gate, src["endpoint_window_erratum"]\n            ),')
    text = exact(text, '(67735, "3a69702f54978cb3ffea08d7f6f93ac347c149ec6ead3c53cdc948360205e77e")', '(69553, "0c293f48a9e25ecf1dd6aaad43bb848991f7e7a7ba8feb299f2e8b8134b066d4")')
    text = exact(text, '(44112, "8f44793d9d7a77f65dbd92e2390c6e180e4d0ffeebb6f9a51ae3af0099f8f930")', '(45640, "27857004d4ab5f3d02f3261af9efb2fb690e252ff7f96ffebd28e8e8d3020a6b")')
    return text.encode("ascii")


def absence_shell_constants() -> str:
    return f'''readonly UNLAUNCHED_ATTEMPT010_PACKAGE='/home/ubuntu/wafer-qeq-m4-q7-package-{P12}-attempt-010'
readonly UNLAUNCHED_ATTEMPT010_ROOT='/home/ubuntu/wafer-qeq-m4-g12-{P12}-q7-attempt-010'
readonly UNLAUNCHED_ATTEMPT010_EVIDENCE="${{UNLAUNCHED_ATTEMPT010_ROOT}}/results/m4-run002-q7-preactivation-{P12}-attempt-010"
readonly UNLAUNCHED_ATTEMPT010_SCRATCH='/home/ubuntu/wafer-qeq-m4-g12-{P12}-q7-attempt-010-scratch'
readonly UNLAUNCHED_ATTEMPT010_UNBOUND_CONTROL='/home/ubuntu/waferqeq-q7-unbound-control-{P12}-attempt-010.txt'
readonly UNLAUNCHED_ATTEMPT010_Q7="${{UNLAUNCHED_ATTEMPT010_ROOT}}/${{Q4_REL}}"
readonly UNLAUNCHED_ATTEMPT010_RUN002_RESULTS="${{UNLAUNCHED_ATTEMPT010_ROOT}}/results/m4-v2-run-002"
'''


def absence_shell_functions() -> str:
    return '''unlaunched_attempt010_absence_digest() {
  local path
  {
    for path in \
      "${UNLAUNCHED_ATTEMPT010_PACKAGE}" "${UNLAUNCHED_ATTEMPT010_ROOT}" \
      "${UNLAUNCHED_ATTEMPT010_EVIDENCE}" "${UNLAUNCHED_ATTEMPT010_SCRATCH}" \
      "${UNLAUNCHED_ATTEMPT010_UNBOUND_CONTROL}" "${UNLAUNCHED_ATTEMPT010_Q7}" \
      "${UNLAUNCHED_ATTEMPT010_RUN002_RESULTS}"; do
      printf 'absent|%s|%s\n' \
        "$([[ ! -e "${path}" && ! -L "${path}" ]] && printf true || printf false)" \
        "${path}"
    done
  } | /usr/bin/sha256sum | /usr/bin/awk '{print $1}'
}

assert_unlaunched_attempt010_absent() {
  local path
  for path in \
    "${UNLAUNCHED_ATTEMPT010_PACKAGE}" "${UNLAUNCHED_ATTEMPT010_ROOT}" \
    "${UNLAUNCHED_ATTEMPT010_EVIDENCE}" "${UNLAUNCHED_ATTEMPT010_SCRATCH}" \
    "${UNLAUNCHED_ATTEMPT010_UNBOUND_CONTROL}" "${UNLAUNCHED_ATTEMPT010_Q7}" \
    "${UNLAUNCHED_ATTEMPT010_RUN002_RESULTS}"; do
    assert_absent "${path}"
  done
}

'''


def transform_qualifier(builder: bytes) -> bytes:
    text = active_names(read_ascii(SOURCE_QUALIFIER))
    text = exact(text, f"readonly G12='{G12}'\nreadonly G12_TREE='{G12_TREE}'", f"readonly G12='{G12}'\nreadonly G12_TREE='{G12_TREE}'\nreadonly G13='{G13}'\nreadonly G13_TREE='{G13_TREE}'")
    old_bundle = f'''readonly BUNDLE='/home/ubuntu/wafer-qeq-m4-g12-{P12}.bundle'
readonly BUNDLE_NAME='wafer-qeq-m4-g12-{P12}.bundle'
readonly EXPECTED_BUNDLE_SHA256='535b9e56d33893730e11bbb86d7fe7ccda7172fe3946fa3ced6350147bbf4c90'
readonly EXPECTED_BUNDLE_BYTES='3704752'
'''
    new_bundle = f'''readonly BUNDLE="${{PACKAGE}}/{G13_BUNDLE}"
readonly BUNDLE_NAME='{G13_BUNDLE}'
readonly EXPECTED_BUNDLE_SHA256='{G13_BUNDLE_SHA256}'
readonly EXPECTED_BUNDLE_BYTES='{G13_BUNDLE_BYTES}'
readonly PRIOR_G12_BUNDLE='/home/ubuntu/wafer-qeq-m4-g12-{P12}.bundle'
'''
    text = exact(text, old_bundle, new_bundle)
    text = exact(text, "readonly FAILED_ATTEMPT009_UNBOUND_CONTROL='/home/ubuntu/waferqeq-q7-unbound-control-4082134d8c6b-attempt-009.txt'\n", "readonly FAILED_ATTEMPT009_UNBOUND_CONTROL='/home/ubuntu/waferqeq-q7-unbound-control-4082134d8c6b-attempt-009.txt'\n" + absence_shell_constants())
    # The attempt-008 digest is historical and must continue binding the shared G12 bundle.
    start = text.index("attempt008_state_digest() {")
    end = text.index("\n}\n", start) + 3
    block = text[start:end].replace('"${BUNDLE}"', '"${PRIOR_G12_BUNDLE}"')
    text = text[:start] + block + text[end:]
    fn = "failed_attempt009_absence_digest() {"
    start = text.index(fn)
    end = text.index("\n}\n", start) + 3
    text = text[:end] + "\n" + absence_shell_functions() + text[end:]
    # Only utc_now is the current acceptance window; two embedded August historical validators remain untouched.
    utc_old = '''  [[ "${observed}" =~ ^2026-08-(1[7-9]|2[0-9]|3[01])T([01][0-9]|2[0-3]):[0-5][0-9]:[0-5][0-9]Z$ ]] \\
    || die "Actual UTC is outside the frozen Q7 acceptance window: ${observed}"'''
    text = exact(text, utc_old, utc_old.replace("2026-08-(1[7-9]|2[0-9]|3[01])", "2026-09-(0[2-4])"))
    text = text.replace("readonly EXPECTED_BUILDER_SHA256='4444380431860378554146b0875a1cef161edc7a17e7a3c16fa354f88a2bfdee'", f"readonly EXPECTED_BUILDER_SHA256='{digest(builder)}'")
    text = text.replace("readonly EXPECTED_BUILDER_BYTES='113871'", f"readonly EXPECTED_BUILDER_BYTES='{len(builder)}'")
    text = exact(text, "readonly EXPECTED_BUILDER_TMP_COUNT='23'", "readonly EXPECTED_BUILDER_TMP_COUNT='25'")
    # Add bundle member 17 to the sorted package contract and authenticate it.
    inventory_tail = "verify_m4_run002_q7_attempt009_prior_attempt007_post_builder_record_canonicalization_failure_closure.py'"
    text = exact(text, inventory_tail, inventory_tail[:-1] + f"\\n{G13_BUNDLE}'")
    text = exact(text, "exact sixteen-file contract", "exact seventeen-file contract")
    verify009 = "verify_file \"${ATTEMPT009_PACKAGE_VERIFIER}\" 29497 '6b3e8568bf16e8515248d6dd1e393a8bfe5b440db58bc7e4d4ce334c1272db87'"
    text = text.replace(verify009, verify009 + f"\nverify_file \"${{BUNDLE}}\" {G13_BUNDLE_BYTES} '{G13_BUNDLE_SHA256}'")
    # Add the explicit G13 diff before preserving the G12 historical delta.
    g12_diff = f'''/usr/bin/git -C "${{ROOT}}" diff-tree --no-commit-id --name-status --no-renames -r "${{G11}}" "${{G12}}" >"${{EVIDENCE}}/tmp/g12-changes.actual"
'''
    g13_diff = f'''/usr/bin/git -C "${{ROOT}}" diff-tree --no-commit-id --name-status --no-renames -r "${{G12}}" "${{G13}}" >"${{EVIDENCE}}/tmp/g13-changes.actual"
printf '%s' $'A\\texperiments/006_cho105_sparse_wse/M4_RUN002_ENDPOINT_AND_Q7_WINDOW_ERRATUM_2026-09-02.md\\nM\\texperiments/006_cho105_sparse_wse/commands_m4_sparse_multicast_run002.sh\\nM\\texperiments/006_cho105_sparse_wse/m4_run002_activation_gate.py\\nM\\ttests/test_experiment006_m4_run002_activation_gate.py\\nM\\ttests/test_experiment006_m4_run002_wrapper.py\\n' >"${{EVIDENCE}}/tmp/g13-changes.expected"
/usr/bin/cmp -s -- "${{EVIDENCE}}/tmp/g13-changes.expected" "${{EVIDENCE}}/tmp/g13-changes.actual" || die 'G13 diff is not the exact five-path endpoint/window repair allowlist.'

'''
    text = exact(text, g12_diff, g13_diff + g12_diff)
    # Switch current-governance references to G13, then restore the historical G12 delta/parent uses.
    text = text.replace("${G12_TREE}", "${G13_TREE}").replace("${G12}", "${G13}")
    text = text.replace('-r "${G11}" "${G13}" >"${EVIDENCE}/tmp/g12-changes.actual"', '-r "${G11}" "${G12}" >"${EVIDENCE}/tmp/g12-changes.actual"')
    text = text.replace('rev-parse HEAD^)" == "${G11}"', 'rev-parse HEAD^)" == "${G12}"')
    text = text.replace('for revision in "${A}" "${G11}" "${G13}"', 'for revision in "${A}" "${G11}" "${G12}" "${G13}"')
    text = text.replace('"${A}" "${G11}" "${G13}"; do', '"${A}" "${G11}" "${G12}" "${G13}"; do')
    # Qualifier current source bindings and activation-gate call.
    add_const = "readonly Q7_QUALIFICATION_NAMESPACE_ERRATUM_REL='experiments/006_cho105_sparse_wse/M4_RUN002_Q7_QUALIFICATION_NAMESPACE_ERRATUM_2026-08-19.md'"
    text = exact(text, add_const, add_const + "\nreadonly ENDPOINT_AND_Q7_WINDOW_ERRATUM_REL='experiments/006_cho105_sparse_wse/M4_RUN002_ENDPOINT_AND_Q7_WINDOW_ERRATUM_2026-09-02.md'")
    verify_erratum = "verify_file \"${ROOT}/${Q7_QUALIFICATION_NAMESPACE_ERRATUM_REL}\" 3121 \\\n+  '216acf3aaead3c99449568d254628d13d58ffb49ec49b7390ad914f46d6a1a37'"
    text = text.replace(verify_erratum, verify_erratum + "\nverify_file \"${ROOT}/${ENDPOINT_AND_Q7_WINDOW_ERRATUM_REL}\" 2256 \\\n+  '4bacbb1585064d4a59d57b0d83cad26e7554ab855f0bb5a69fd633bfab1c3b33'")
    arg = '  --q7-qualification-namespace-erratum "${ROOT}/${Q7_QUALIFICATION_NAMESPACE_ERRATUM_REL}"'
    text = exact(text, arg, arg + '\n  --endpoint-and-q7-window-erratum "${ROOT}/${ENDPOINT_AND_Q7_WINDOW_ERRATUM_REL}"')
    # Establish and preserve the distinct seven-path attempt-010 absence ledger.
    first = 'FAILED_ATTEMPT009_ABSENCE_BEFORE="$(failed_attempt009_absence_digest)"'
    pre = '''assert_unlaunched_attempt010_absent
UNLAUNCHED_ATTEMPT010_ABSENCE_BEFORE="$(unlaunched_attempt010_absence_digest)"
readonly UNLAUNCHED_ATTEMPT010_ABSENCE_BEFORE
[[ "${UNLAUNCHED_ATTEMPT010_ABSENCE_BEFORE}" =~ ^[0-9a-f]{64}$ ]] || die 'Unlaunched attempt-010 absence digest is malformed.'
'''
    text = exact(text, first, pre + first)
    last = 'FAILED_ATTEMPT009_ABSENCE_AFTER="$(failed_attempt009_absence_digest)"'
    post = '''assert_unlaunched_attempt010_absent
UNLAUNCHED_ATTEMPT010_ABSENCE_AFTER="$(unlaunched_attempt010_absence_digest)"
readonly UNLAUNCHED_ATTEMPT010_ABSENCE_AFTER
[[ "${UNLAUNCHED_ATTEMPT010_ABSENCE_AFTER}" == "${UNLAUNCHED_ATTEMPT010_ABSENCE_BEFORE}" ]] || die 'Unlaunched attempt-010 namespace absences changed during attempt-011.'
'''
    text = exact(text, last, post + last)
    return text.encode("ascii")


def render_tar(items: list[tuple[str, bytes]]) -> bytes:
    output = io.BytesIO()
    with tarfile.open(fileobj=output, mode="w:", format=tarfile.GNU_FORMAT) as archive:
        for name, payload in items:
            header = tarfile.TarInfo(name)
            header.size = len(payload)
            header.mode = 0o400
            header.uid = header.gid = 0
            header.uname = header.gname = ""
            header.mtime = 0
            header.type = tarfile.REGTYPE
            archive.addfile(header, io.BytesIO(payload))
    return output.getvalue()


def package_payloads(builder: bytes, qualifier: bytes) -> list[tuple[str, bytes]]:
    spec = importlib.util.spec_from_file_location("p010", ROOT / SOURCE_PACKAGE_BUILDER)
    if spec is None or spec.loader is None:
        raise SystemExit("PACKAGE_BUILDER_IMPORT_ERROR")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    items = []
    for member in module.MEMBERS:
        if member.archive_name == SOURCE_BUILDER:
            items.append((BUILDER, builder))
        elif member.archive_name == SOURCE_QUALIFIER:
            items.append((QUALIFIER, qualifier))
        else:
            items.append((member.archive_name, (ROOT / member.source).read_bytes()))
    items.append((G13_BUNDLE, (ROOT / G13_BUNDLE).read_bytes()))
    return items


def transform_package_builder(builder: bytes, qualifier: bytes, archive: bytes) -> bytes:
    text = active_names(read_ascii(SOURCE_PACKAGE_BUILDER))
    text = text.replace("sixteen-member", "seventeen-member")
    text = exact(text, "QUALIFIER_BYTES = 198_025", f"QUALIFIER_BYTES = {len(qualifier):_}")
    text = exact(text, 'QUALIFIER_SHA256 = "bcb9549b087d45aca8b00e57e794f69af071031d2735cc68bbd06aaa91425098"', f'QUALIFIER_SHA256 = "{digest(qualifier)}"')
    # Update the new current builder member identity.
    text = exact(text, "        113_871,\n        \"4444380431860378554146b0875a1cef161edc7a17e7a3c16fa354f88a2bfdee\",", f"        {len(builder):_},\n        \"{digest(builder)}\",")
    insertion = f'''    Member(
        Path("{G13_BUNDLE}"),
        "{G13_BUNDLE}",
        {G13_BUNDLE_BYTES:_},
        "{G13_BUNDLE_SHA256}",
    ),
'''
    text = exact(text, ")\n\n\ndef fail(message: str) -> None:", insertion + ")\n\n\ndef fail(message: str) -> None:")
    text = exact(text, "EXPECTED_ARCHIVE_BYTES = 624_640", f"EXPECTED_ARCHIVE_BYTES = {len(archive):_}")
    text = exact(text, '"45fcf9611c40269837746d582a25dca54e73c434167599054520e68217a164ff"', f'"{digest(archive)}"')
    text = exact(text, "len(archive_names) != 16", "len(archive_names) != 17")
    text = text.replace("exactly sixteen unique", "exactly seventeen unique")
    text = exact(text, "physical_header_count != 18", "physical_header_count != 19")
    text = text.replace("differs from eighteen", "differs from nineteen")
    text = exact(text, 'f"sha256={hashlib.sha256(output_payload).hexdigest()}"', 'f"sha256={hashlib.sha256(output_payload).hexdigest()}"')
    text = text.replace("members=16", "members=17")
    return text.encode("ascii")


def publish(name: str, data: bytes) -> None:
    path = ROOT / name
    if path.exists() or path.is_symlink():
        raise SystemExit(f"NO_CLOBBER: {name}")
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0)
    fd = os.open(path, flags, 0o400)
    with os.fdopen(fd, "wb") as stream:
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())
    os.chmod(path, stat.S_IREAD)
    if path.read_bytes() != data:
        raise SystemExit(f"PUBLISH_REHASH_ERROR: {name}")


def main() -> None:
    collisions = [name for name in TARGETS if (ROOT / name).exists() or (ROOT / name).is_symlink()]
    if collisions:
        raise SystemExit("NO_CLOBBER_COLLISIONS: " + ", ".join(collisions))
    if file_identity(ROOT / G13_BUNDLE) != (G13_BUNDLE_BYTES, G13_BUNDLE_SHA256):
        raise SystemExit("G13_BUNDLE_IDENTITY_ERROR")
    if os.popen(f'git -C "{REPO}" rev-parse HEAD').read().strip() != G13:
        raise SystemExit("G13_HEAD_ERROR")
    ledger = build_ledger()
    builder = transform_builder()
    qualifier = transform_qualifier(builder)
    items = package_payloads(builder, qualifier)
    archive = render_tar(items)
    package_builder = transform_package_builder(builder, qualifier, archive)
    for name, payload in (
        (LEDGER, ledger),
        (BUILDER, builder),
        (QUALIFIER, qualifier),
        (PACKAGE_BUILDER, package_builder),
        (PACKAGE_TAR, archive),
    ):
        publish(name, payload)
    print("ATTEMPT011_G13_CORE_LOCAL_BUILD_COMPLETE")
    for name in TARGETS:
        data = (ROOT / name).read_bytes()
        print(f"{name}\t{len(data)}\t{digest(data)}")
    print("SSH_EXECUTED=false")


if __name__ == "__main__":
    main()
