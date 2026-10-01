"""Preserve known preparation failure; repair Windows case-insensitive output collision."""
from common import *
need(read(HERE/'qualification-capture-v1/result.json')['known_terminated'],'Failed preparation known terminated')
need('FileExistsError' in (HERE/'qualification-capture-v1/stderr.txt').read_text(),'Known exclusive-output collision')
source=HERE/'qualify_pipeline.py';s=source.read_text()
s=s.replace("compile((HERE/'qualify.py').read_bytes(),'same-engine-qualification','exec')", "compile((HERE/'qualify.py').read_text().replace(\"HERE/'qualification.json'\",\"HERE/'engine-qualification-v2.json'\"),'same-engine-qualification','exec')")
s=s.replace("HERE/'synthetic-v1'", "HERE/'synthetic-v2'").replace("HERE/'QUALIFICATION.json'", "HERE/'PIPELINE_QUALIFICATION_V2.json'")
need('engine-qualification-v2.json' in s and 'synthetic-v2' in s,'Explicit distinct output namespaces')
with (HERE/'qualify_pipeline_v2.py').open('x',encoding='utf8') as f:f.write(s)
save(HERE/'PREPARATION_REPAIR.json',dict(cause='Windows treats qualification.json and QUALIFICATION.json as the same path. All30 synthetic endpoints completed; final exclusive-write receipt failed. No real science launched.',failed_source_sha256=sha(source),failed_capture_sha256=sha(HERE/'qualification-capture-v1/result.json'),new_source_sha256=sha(HERE/'qualify_pipeline_v2.py'),old_evidence_preserved=True,numerical_changes=False))
