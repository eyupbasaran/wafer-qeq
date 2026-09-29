"""Locate preserved original paths in the Git and complete archive indexes."""
import argparse
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parent.parent


def main(query):
    base=ROOT/'evidence'/'2026-09-29'/'inventory'
    found={}
    for kind in ('git_path_map','complete_path_map'):
        for part in sorted((base/kind).glob('part-*.jsonl')):
            with part.open(encoding='utf-8') as f:
                for line in f:
                    r=json.loads(line)
                    if query.lower() in r['original_path'].lower():
                        item=found.setdefault(r['original_path'],dict(original_path=r['original_path'],sha256=r['sha256'],bytes=r['bytes']))
                        item.update({k:r[k] for k in ('git_path','zip_path') if k in r})
    for item in found.values():print(json.dumps(item,ensure_ascii=False))
    print(json.dumps({'matched_original_paths':len(found),'scientific_executions':0}))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('query');main(p.parse_args().query)
