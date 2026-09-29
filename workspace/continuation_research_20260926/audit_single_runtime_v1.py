"""Local exact single-arm numerical/clock audit, pending remote receipt ACK."""
import argparse
import importlib.util
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / 'operator_harness_v2'))
import pipeline

PINS = {'dense': '8b8f47f7c6e1a197a840d305cf67f99f603a6d9b486f70276cc2e8e0507aabdb',
        'sparse': '37c87f1c8645a4708d09495a08a9f8e5bc3b680caf4eeba94d2663a05cebf38f'}


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--arm', choices=tuple(PINS), required=True)
    args = p.parse_args()
    folder = HERE / (args.arm + '_natural_runtime_v1')
    path = HERE / 'runtime_control_tools_v2/adapter.py'
    spec = importlib.util.spec_from_file_location('single_arm_adapter', path)
    adapter = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(adapter)
    custody = adapter.acknowledge(folder, verify_only=True)
    retrieved = json.loads((folder / 'retrieval-v1/result.json').read_bytes())
    if retrieved['operation_returncode'] != 0:
        raise ValueError('Runtime failure is not a successful numerical arm')
    admission = HERE / (args.arm + '-natural-compile-admission-v1.json')
    result, values = pipeline.joined_audit(folder / 'retrieval-v1/retrieved/output',
        HERE / 'operator_harness_v1/fixture-v1', args.arm, admission, PINS[args.arm])
    result['local_closed_receipt_verification'] = custody
    result['runtime_receipt_sha256'] = retrieved['receipt_sha256']
    result['remote_ACK_still_required'] = True
    with (folder / 'numerical-audit-v1.json').open('x', encoding='utf8') as f:
        json.dump(result, f, indent=2, allow_nan=False)
    print(json.dumps({k: result[k] for k in ('status', 'arm', 'all6000_output_words_exact',
        'all40000_terminal_status_words_exact', 'root_common_bracket_cycles',
        'local_clock_summary', 'runtime_receipt_sha256')}, indent=2))


if __name__ == '__main__':
    main()
