"""Build a small lossless selection of reports, not a raw-data or science replay."""
from pathlib import Path
import hashlib, json, subprocess

HERE=Path(__file__).resolve().parent
REPO=HERE.parents[1]
SNAPSHOT='5272cc8678edba025f5a361977e10d5410e6d853'
SOURCES=[
 'workspace/window_closure_20261001_v1/HANDOFF.md',
 'workspace/window_closure_20261001_v1/CLOSURE.json',
 'workspace/stopping_contract_review_20261001_v1/REVIEW.md',
 'workspace/lattice_exact_filter_20261001_v1/CORRECTNESS.md',
 'workspace/lattice_exact_filter_20261001_v1/RESULT.md',
 'workspace/lattice_exact_filter_20261001_v1/PROTOCOL.md',
 'workspace/lattice_solver_integration_20261001_v1/RESULT.md',
 'workspace/lattice_solver_integration_20261001_v1/PROTOCOL.md',
 'workspace/lattice_solver_integration_20261001_v1/METHOD_COSTS.json',
 'workspace/lattice_endpoint_controls_20261001_v1/RESULT.md',
 'workspace/library_controls_20261001_v1/RESULT.md',
 'workspace/controller_lifecycle_intervention_20261001_v1/RESULT.md',
 'workspace/certified_gate_timing_20261001_v1/RESULT.md',
 'workspace/certified_own_history_20261001_v1/RESULT.md',
 'workspace/prospective_neutrality_20261001_v1/RESULT.md',
 'workspace/lattice_restoration_20261001_v1/RESULT.md',
 'workspace/lattice_restoration_20261001_v1/README.md',
 'workspace/lattice_restoration_20261001_v1/RESULT_V3.json',
 'workspace/continuation_research_20260928/dense_longrun_1700_v1/terminal_audit_v1/ACCEPTED_SOLVE_V1.md',
 'workspace/continuation_research_20260928/dense_longrun_1700_v1/terminal_audit_v1/CONTROL_COMPARISON_FEASIBILITY_V1.md',
 'workspace/fsai_native_compile_20260929_v2/RESULT.md',
 'workspace/continuation_research_20260928/selective_accumulation_review_v1/POLICY1_REPLICATION_CUSTODY_AND_FINAL_COMPARISON_V1.md',
]
def digest(raw): return hashlib.sha256(raw).hexdigest()
def main():
    target=HERE/'REVIEW_PACKET.txt';manifest=HERE/'PACKET_MANIFEST.json'
    assert not target.exists() and not manifest.exists()
    prompt=(HERE/'PROMPT_TR.md').read_bytes()
    parts=[b'QEq research review packet as of 1 October 2026\n',
           b'CURATED COMPLETE REPORTS ONLY; NOT ALL RAW NUMERICAL EVIDENCE.\n',
           ('Scientific snapshot: '+SNAPSHOT+'\n\n').encode(),prompt]
    rows=[]
    for name in SOURCES:
        p=REPO/name;raw=p.read_bytes();raw.decode('utf8')
        committed=subprocess.run(['git','show',SNAPSHOT+':'+name],cwd=REPO,
            capture_output=True,check=True,timeout=20).stdout
        assert raw==committed,('source changed',name)
        row=dict(path=name,bytes=len(raw),sha256=digest(raw),commit=SNAPSHOT)
        rows.append(row)
        parts.append(('\n\n===== FULL SOURCE: '+name+' =====\n'
            'SHA256: '+row['sha256']+'\n\n').encode())
        parts.append(raw)
        parts.append(('\n===== END SOURCE: '+name+' =====\n').encode())
    packet=b''.join(parts)
    assert len(packet)<512*1024, 'Do not silently truncate; reconsider selection explicitly'
    with target.open('xb') as f:f.write(packet)
    result=dict(schema='pro-review-reading-packet-v1',scientific_snapshot=SNAPSHOT,
        prompt=dict(path='PROMPT_TR.md',bytes=len(prompt),sha256=digest(prompt)),
        sources=rows,source_count=len(rows),packet_bytes=len(packet),packet_sha256=digest(packet),
        complete_raw_evidence=False,source_text_truncated=False,new_science=False)
    with manifest.open('x',encoding='utf8') as f:json.dump(result,f,indent=2)
    print(json.dumps({k:v for k,v in result.items() if k not in ('sources','prompt')},indent=2))
if __name__=='__main__':main()
