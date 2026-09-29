"""Separate deferred ACK using the unchanged original remote code and recovered local evidence."""
import argparse
import ast
import json
from pathlib import Path
import recovered_evidence as e

HERE=Path(__file__).resolve().parent


def adapter_source():
    original=e.original_ack()
    text=e.read(e.r.ORIGINAL/'acknowledge_once.py').decode()
    node=next(n for n in ast.parse(text).body if isinstance(n,ast.FunctionDef) and n.name=='acknowledge')
    source=ast.get_source_segment(text,node)
    anchor='local_verified_files=proof[\'files\'],'
    e.need(source.count(anchor)==1,'One local ACK intent binding point')
    source=source.replace(anchor,anchor+" recovery_provenance=proof['recovery_provenance'],",1)
    # The remote query, process bound and all ACK transition checks are unchanged.
    scope=dict(original.__dict__)
    scope.update(HERE=HERE,verify_local=e.admit)
    exec(compile(source,'recovered-local-ack-adapter','exec'),scope)
    return original,source,scope['acknowledge']


def review(receipt):
    proof=e.admit(receipt);original,source,_=adapter_source()
    e.need(original.SSH==e.r.bindings()[0]['command'],'Original authorized host command')
    compile(original.remote_query(receipt),'unchanged-remote-ack','exec')
    return dict(status='PASS_LOCAL_RECOVERED_ACK_REVIEW_ONLY',receipt_sha256=receipt,
        files=proof['files'],recovery_provenance=proof['recovery_provenance'],
        original_remote_ack_unchanged=True,adapter_source=e.item(source.encode()),network_connections=0)


def acknowledge(receipt):
    review(receipt)
    return adapter_source()[2](receipt)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--receipt-sha256',required=True)
    mode=parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--review',action='store_true');mode.add_argument('--acknowledge-approved',action='store_true')
    args=parser.parse_args()
    if args.review:print(json.dumps(review(args.receipt_sha256),indent=2))
    else:raise SystemExit(acknowledge(args.receipt_sha256))
