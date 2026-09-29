"""Compact read-only summary of retained tuning evidence; not a live VM probe."""
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent

def read(path):
    if not path.exists():return None
    if not path.is_file() or path.is_symlink() or path.stat().st_size>1024*1024:
        raise ValueError('Expected bounded regular status: '+str(path))
    return json.loads(path.read_text())

def main():
    answer=dict(scope='Local preserved evidence only; missing completion does not establish live remote state',runs={})
    for name in ('runtime_t2_v1','runtime_t1_v1','runtime_compact_t2_v1','runtime_compact_t1_v1','runtime_compact_t5_v1'):
        root=HERE/name/'runtime-v1';intent=read(root/'intent.json');result=read(root/'result.json')
        record=dict(launch_intent_exists=intent is not None,completion_record_exists=result is not None)
        if result:
            record.update(status=result['status'],wall_seconds=result.get('wall_seconds'),
                receipt_sha256=result.get('receipt_sha256'),error=result.get('error'))
            status=read(root/'retrieved/logs/runtime.status.json')
            if status:record['runtime_command_seconds']=status['wall_seconds']
        answer['runs'][name]=record
    for name in ('comparison-t2-v1','comparison-t1-v1','comparison-compact-v1','comparison-compact1-v1','comparison-compact5-v1'):
        result=read(HERE/name/'result.json')
        if result:answer[name]=result
    print(json.dumps(answer,indent=2))

if __name__=='__main__':main()
