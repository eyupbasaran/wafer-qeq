"""One atomic private fast-forward for review additions and upload receipt."""
import datetime as dt
import hashlib
import json
from pathlib import Path
import re
import subprocess

R = Path(__file__).resolve().parent
W = R.parent
REPO = W/'github_publication_20260929_v1/repository'
BRANCH = 'research/openmm-review-handoff-20261002-v1'
D = 'research/2026-10-02-openmm-review-handoff'


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def run(name,args):
    assert not (R/(name+'.command.json')).exists(), 'Inspect before any uncertain recovery'
    with (R/(name+'.command.json')).open('x',encoding='utf-8') as f:
        json.dump({'utc':dt.datetime.now(dt.timezone.utc).isoformat(),'args':args},f,indent=2)
    with (R/(name+'.stdout')).open('xb') as out,(R/(name+'.stderr')).open('xb') as err:
        p = subprocess.run(args,cwd=REPO,stdout=out,stderr=err,timeout=120)
    assert p.returncode==0,name+' failed; do not blindly retry'
    print(name+' passed',flush=True)
    return (R/(name+'.stdout')).read_text(encoding='utf-8').rstrip('\r\n')


def refs(text):
    return {line.split('\t')[1]:line.split('\t')[0] for line in text.splitlines()}


def main():
    assert (dt.datetime.fromisoformat('2026-10-02T09:00:00+00:00')-dt.datetime.now(dt.timezone.utc)).total_seconds()>600
    stage = json.loads((R/'STAGE_RECEIPT.json').read_text())
    for row in stage['files']:
        assert sha(REPO/row['repository_path'])==row['sha256']
    for path in [REPO/D/'ADDENDUM_README.md']:
        for target in re.findall(r'\]\(([^)]+)\)',path.read_text()):
            if not target.startswith(('http:','https:','#')):
                assert (path.parent/target.split('#')[0]).exists(),target
    baseline = json.loads((R/'GIT_BASELINE.json').read_text())
    assert run('head',['git','rev-parse','HEAD'])==baseline['head']
    assert run('branch',['git','branch','--show-current'])==BRANCH
    for line in run('status',['git','status','--porcelain','--untracked-files=all']).splitlines():
        p = line[3:]
        assert p in ['README.md','PUBLICATION_STATUS.md'] or p.startswith(D+'/'),p
    before = refs(run('refs-before',['git','ls-remote','--heads','--tags','origin']))
    assert before==refs(baseline['remote_refs'])
    run('add',['git','add','--','README.md','PUBLICATION_STATUS.md',D])
    run('commit',['git','commit','-m','Preserve review upload receipt, two-case comparison and final custody audit'])
    commit = run('new-head',['git','rev-parse','HEAD'])
    assert run('clean',['git','status','--porcelain'])==''
    run('push',['git','push','--atomic','origin','HEAD:refs/heads/'+BRANCH,'HEAD:refs/heads/main'])
    after = refs(run('refs-after',['git','ls-remote','--heads','--tags','origin']))
    assert after['refs/heads/main']==after['refs/heads/'+BRANCH]==commit
    assert all(after[k]==v for k,v in before.items() if k not in ['refs/heads/main','refs/heads/'+BRANCH])
    result = {'utc':dt.datetime.now(dt.timezone.utc).isoformat(),'status':'PRIVATE_ADDITIVE_FAST_FORWARD_VERIFIED',
              'commit':commit,'branch':BRANCH,'files':len(stage['files']),
              'all_other_branches_and_all_tags_unchanged':True,'release_assets_unchanged':True,
              'scope':'Post-packet review and custody evidence in the existing private repository; no release replacement or public contact.'}
    with (R/'PUBLICATION_RECEIPT.json').open('x',encoding='utf-8') as f:
        json.dump(result,f,indent=2)
    print(json.dumps(result,indent=2))


if __name__ == '__main__':
    main()
