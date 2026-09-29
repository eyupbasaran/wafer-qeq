"""Versioned local-only exact-block newline correction; preserve original v1.

The pinned parent has11 CRLF lines and1098 bareLF lines. The removed434-byte
block consists of11 bareLF lines. Require exactly one matching encoding and
retain the original whole-file byte-equality, closed-tree and reachability gates.
"""
import argparse
import hashlib
import json
from pathlib import Path
import types

HERE=Path(__file__).resolve().parent
SOURCE=HERE/'review_sdk_deadqready.py'
PIN='3b2d47a8a35ab821d6fb6c6d010c58f3dc8054aa6a0eb8f0ea618aa6d6bd9d20'
OLD="""    branch=BRANCH.encode()
    if b'\\r\\n' in before:branch=branch.replace(b'\\n',b'\\r\\n')
"""
NEW="""    options=[BRANCH.encode(),BRANCH.encode().replace(b'\\n',b'\\r\\n')]
    matches=[value for value in options if before.count(value)==1]
    need(len(matches)==1,'Unique exact LF-or-CRLF deletion block')
    branch=matches[0]
"""


def main():
    raw=SOURCE.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=PIN:raise ValueError('Preserved v1 checker identity')
    text=raw.decode('utf8')
    if text.count(OLD)!=1:raise ValueError('Exactly one reviewed checker correction')
    mod=types.ModuleType('independent_deadqready_v2');mod.__file__=str(SOURCE)
    exec(compile(text.replace(OLD,NEW,1),str(SOURCE),'exec'),mod.__dict__)
    parser=argparse.ArgumentParser()
    parser.add_argument('--candidate',type=Path,required=True);parser.add_argument('--candidate-sha256',required=True)
    parser.add_argument('--output',type=Path,required=True);args=parser.parse_args()
    mod.need(not args.output.exists(),'Fresh v2 output')
    result=mod.review(args.candidate,args.candidate_sha256)
    result['reviewer_correction']=dict(original_checker_sha256=PIN,
        correction='Select unique exact LF or CRLF block; whole-file byte-delta gate unchanged',
        original_failure_capture='deadqready-review-capture-v1',
        adapter_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    with args.output.open('x',encoding='utf8') as stream:json.dump(result,stream,indent=2,allow_nan=False)
    print(json.dumps(result))


if __name__=='__main__':main()
