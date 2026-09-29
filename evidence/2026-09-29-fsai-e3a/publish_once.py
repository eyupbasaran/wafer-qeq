"""Publish one new private design branch; no retries, release or remote science."""
from datetime import datetime, timezone
import base64
import hashlib
import json
import os
from pathlib import Path
import subprocess
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
REPO = ROOT/'github_publication_20260929_v1/repository'
GH = 'C:/Program Files/GitHub CLI/gh.exe'
PROJECT = 'eyupbasaran/wafer-qeq'
BRANCH = 'research/fsai-native-transport-design-v1'
E2 = '2563792aced2e122bc2858f1c428a7774fadbe3f'
CAPTURE = HERE/'publication-capture-v1'
DEADLINE = datetime.fromisoformat('2026-09-29T21:15:00+00:00')

def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()

def save(path, value):
    with path.open('x', encoding='utf-8') as f:
        json.dump(value, f, indent=2); f.write('\n')

def main():
    CAPTURE.mkdir()
    start = time.monotonic()
    def call(name, command, seconds, mutation=False):
        assert time.monotonic()-start+seconds < 480, '480s publication cap'
        assert (DEADLINE-datetime.now(timezone.utc)).total_seconds() > seconds+90, 'Closure reserve'
        save(CAPTURE/(name+'.intent.json'), dict(command=command, limit_seconds=seconds,
            mutation=mutation, started_utc=datetime.now(timezone.utc).isoformat(), no_retry=True))
        out = CAPTURE/(name+'.stdout.txt'); err = CAPTURE/(name+'.stderr.txt')
        env = dict(os.environ, GIT_TERMINAL_PROMPT='0', GCM_INTERACTIVE='Never', GH_PROMPT_DISABLED='1')
        expired = False
        with out.open('xb') as stdout, err.open('xb') as stderr:
            p = subprocess.Popen(command, cwd=REPO, env=env, stdin=subprocess.DEVNULL,
                stdout=stdout, stderr=stderr, creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
            try:
                p.wait(timeout=seconds)
            except subprocess.TimeoutExpired:
                expired=True; p.kill(); p.wait(timeout=10)
        save(CAPTURE/(name+'.result.json'), dict(pid=p.pid, returncode=p.returncode,
            timed_out=expired, local_client_terminated=p.poll() is not None,
            mutation=mutation, remote_state_not_implied_by_local_exit=True,
            stdout_sha256=sha(out), stderr_sha256=sha(err),
            finished_utc=datetime.now(timezone.utc).isoformat()))
        print(name, p.returncode, flush=True)
        assert not expired and p.returncode == 0, 'STOP; reconcile saved state, do not retry '+name
        return out.read_text(encoding='utf-8')

    assert not call('local-clean',['git','status','--porcelain'],15).strip()
    assert call('local-branch',['git','branch','--show-current'],15).strip() == BRANCH
    assert call('origin-check',['git','remote','get-url','origin'],15).strip() in (
        'https://github.com/eyupbasaran/wafer-qeq.git',
        'https://github.com/eyupbasaran/wafer-qeq',
        'git@github.com:eyupbasaran/wafer-qeq.git')
    assert not (REPO/'.github/workflows').exists(), 'No new automatic workflow execution'
    commit = call('local-head',['git','rev-parse','HEAD'],15).strip()
    assert call('local-parent',['git','rev-parse','HEAD^'],15).strip() == E2
    info = json.loads(call('private-before',[GH,'repo','view',PROJECT,'--json','isPrivate,url'],30))
    assert info['isPrivate']
    assert not call('remote-absent',['git','ls-remote','origin','refs/heads/'+BRANCH],45).strip()
    path = 'workspace/fsai_native_transport_design_20260929_v1/SHA256_MANIFEST.json'
    manifest = REPO/path
    payload = json.loads(manifest.read_bytes())
    for rel, pin in payload['files'].items():
        file = manifest.parent/rel
        assert sha(file) == pin['sha256'] and file.stat().st_size == pin['bytes'], rel
    save(CAPTURE/'publication-intent.json', dict(repository=info['url'], branch=BRANCH,
        commit=commit, parent=E2, design_manifest_sha256=sha(manifest),
        no_force_push=True, no_release=True, no_remote_science=True))
    call('branch-push',['git','push','--set-upstream','origin','HEAD:refs/heads/'+BRANCH],90,True)
    refs = call('refs-verify',['git','ls-remote','origin','refs/heads/'+BRANCH,
        'refs/heads/research/fsai-cho-feasibility-v1',
        'refs/tags/research-fsai-cho-e2-2026-09-29'],45)
    bound = {line.split()[1]:line.split()[0] for line in refs.splitlines()}
    assert bound['refs/heads/'+BRANCH] == commit
    assert bound['refs/heads/research/fsai-cho-feasibility-v1'] == E2
    assert bound['refs/tags/research-fsai-cho-e2-2026-09-29'] == E2
    remote = json.loads(call('manifest-verify',[GH,'api',
        f'repos/{PROJECT}/contents/{path}?ref={commit}'],45))
    assert remote['encoding'] == 'base64'
    data = base64.b64decode(remote['content'])
    assert hashlib.sha256(data).hexdigest() == sha(manifest)
    assert data == manifest.read_bytes()
    final = json.loads(call('private-after',[GH,'repo','view',PROJECT,'--json','isPrivate,url'],30))
    assert final['isPrivate']
    result = dict(status='VERIFIED_PRIVATE_BRANCH_AND_MANIFEST', repository=final['url'],
        branch=BRANCH, commit=commit, parent=E2, branch_url=final['url']+'/tree/'+BRANCH,
        design_manifest_sha256=sha(manifest), local_design_files_verified=len(payload['files']),
        evidence='Remote branch SHA and downloaded manifest exact bytes verified; Git content addressing binds the commit tree. No full second download.',
        old_E2_branch_and_tag_unchanged=True, native_science_launched=False,
        verified_utc=datetime.now(timezone.utc).isoformat(), elapsed_seconds=time.monotonic()-start)
    save(HERE/'GITHUB_PUBLICATION_RECEIPT.json', result)
    print(json.dumps(result), flush=True)

if __name__ == '__main__':
    main()
