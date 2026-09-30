"""Storage-only preflight and source freeze; does not launch science."""
from datetime import datetime,timezone
from pathlib import Path
import shutil
import audit
from common import ROOT,HERE,need,sha,read,save

def main():
    local=Path(__file__).resolve().parent;ext=audit.EXTERNAL
    failure=read(HERE/'evidence-v1/candidates-terminal.json');cap=read(HERE/'campaign-capture-v1/result.json')
    need(failure['record_count']==0 and failure['evidence_bytes']==0 and cap['known_terminated'] and cap['returncode']==2,'Known zero-solve failure')
    need(shutil.disk_usage(ext).free>=4*1024**3,'Unchanged free-space floor at destination')
    need(not any(ext.iterdir()),'Fresh empty evidence root')
    for p in (HERE/'common.py',ext/'evidence-v1/result.json'):
        need(audit.source_path(audit.source_key(p))==p.resolve(),'Source-root round trip')
    need(audit.gate([.7,.71,.72],[1,1.01,1.02])['robust_gate'],'Unchanged gate passes strong fixture')
    need(not audit.gate([.99,1,1.01],[1,1.01,1.02])['robust_gate'],'Unchanged gate rejects overlap')
    for rel,h in read(HERE/'CAMPAIGN_FREEZE.json')['files'].items():need(sha(ROOT/rel)==h,'Frozen source '+rel)
    files={p.relative_to(ROOT).as_posix():sha(p) for p in local.iterdir() if p.is_file() and p.suffix in ('.py','.md')}
    for p in (HERE/'campaign-capture-v1/result.json',HERE/'evidence-v1/candidates-terminal.json',HERE/'CAMPAIGN_FREEZE.json'):
        files[p.relative_to(ROOT).as_posix()]=sha(p)
    save(local/'OPERATIONAL_FREEZE.json',dict(files=files,external_root=str(ext),free_bytes=shutil.disk_usage(ext).free,
        zero_solve_failure_preserved=True,numerical_or_measurement_change=False,utc=datetime.now(timezone.utc).isoformat()))
    print('PASS_STORAGE_ONLY_PREFLIGHT',len(files),shutil.disk_usage(ext).free,flush=True)

if __name__=='__main__':main()
