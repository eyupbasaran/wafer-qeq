"""Restore exact replay dependencies from existing E1/E2 ZIPs; no execution/network."""
import argparse
from contextlib import ExitStack
import datetime as dt
import hashlib
import json
from pathlib import Path, PurePosixPath
import shutil
import stat
import time
import zipfile

STUDY = 'host_recurrence_replay_20260930_v1'
MANIFEST_PIN = '41de7ba7f4bd3efc11c622eb9438944d47ed4b9479ff1715aad71a1f113a2457'
RESULT_PIN = '3b0cbc94166d593d38297dce05ad46e741e998080ca6e4cf3973cfa7f392942d'
ARCHIVES = {
    'e1': ('QEq_FSAI_REUSE_E1_COMPLETE_20260929.zip', 1197918951,
           '5cf6cc3fb236c37a8279e00b4f3c213c8934bdb5ea033406e7b2e77a3420d943',
           '6e01ece356bc929e31d7875dfc5ef73174184537a8ca181fbfd7f7ef3c560777'),
    'e2': ('QEq_FSAI_CHO_E2_COMPLETE_20260929.zip', 26318728,
           'c96cca9e59328be051206d9e0a20afff605f94368e3f04db2f9aea7bba5d04d2',
           'ee86a1bfc0c1a058f61967cfb7a64cbd714bb3c8a47813a74b636f2aed1c2437'),
}
SYNTHETIC = {
 'continuation_research_20260928/research_redteam_v1/fsai_fp32_v1/ops.py':
 'de620c87599285a46d5abd9bc0480df509560b97007903c9c441b2ff1cbda62b',
 'continuation_research_20260911/linear_q_v1/candidate/core.py':
 '0da944a435fd174bb8fd42b8e4ddb9c3b48a4a50e4ceb4c650e395a965d5220a',
 'continuation_research_20260911/linear_q_v1/candidate/kahan_model.py':
 '79948993a76e8e28dedec9abe7a91325c0e3e4fcdef8ef2f0b06527b70fa4958',
 'continuation_research_20260911/linear_q_v1/candidate/blocked_model.py':
 '6091dd01957e8028f98616209eccd5425e0e74ab059e96e1fcc3d23462599452',
}

def need(v, message):
    if not v:
        raise ValueError(message)

def digest(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()

def safe_name(name):
    p = PurePosixPath(name)
    need(isinstance(name, str) and name and '\\' not in name and ':' not in name
         and not p.is_absolute() and str(p) == name
         and all(x not in ('.', '..') and not x.endswith((' ', '.')) for x in p.parts),
         'unsafe relative path: ' + str(name))
    reserved = {'CON', 'PRN', 'AUX', 'NUL'} | {x+str(i) for x in ('COM', 'LPT') for i in range(1,10)}
    need(all(x.split('.')[0].upper() not in reserved for x in p.parts), 'reserved path')
    return p

def checked_file(root, name):
    safe_name(name)
    p = root / name
    for candidate in [p, *p.parents]:
        if candidate == root.parent:
            break
        need(not candidate.is_symlink() and not bool(getattr(candidate, 'is_junction', lambda:False)()),
             'symlink/junction input')
    need(p.is_file() and p.resolve().is_relative_to(root.resolve()), 'regular contained file')
    return p

def archive_index(z):
    members = z.infolist()
    need(len({i.filename for i in members}) == len(members), 'duplicate ZIP member')
    return {i.filename:i for i in members}

def restore_plan(plan, output, repo, archives, guard=lambda:None):
    """Fresh output only. Failed partial outputs remain for inspection, never resume."""
    need(not output.exists() and not output.is_symlink(), 'fresh output directory required')
    need(len({r['path'].casefold() for r in plan}) == len(plan), 'duplicate/case-colliding output')
    need(sum(r['bytes'] for r in plan) <= 2*1024**3, '2 GiB output cap')
    for row in plan:
        safe_name(row['path'])
        need(0 <= row['bytes'] <= 128*1024**2, 'member size cap')
        if row['kind'] == 'git':
            checked_file(repo, row['source'])
        else:
            z, index = archives[row['archive']]
            info = index[row['path']]
            need(not info.is_dir() and not stat.S_ISLNK(info.external_attr >> 16), 'regular ZIP file')
            need(info.file_size == row['bytes'], 'ZIP declared size')
    output.mkdir(parents=False, exist_ok=False)
    copied = {'git':0, 'e1':0, 'e2':0}
    for row in plan:
        guard()
        target = output / row['path']
        target.parent.mkdir(parents=True, exist_ok=True)
        with ExitStack() as stack:
            if row['kind'] == 'git':
                src = stack.enter_context(checked_file(repo, row['source']).open('rb'))
                copied['git'] += 1
            else:
                z, index = archives[row['archive']]
                src = stack.enter_context(z.open(index[row['path']]));copied[row['archive']] += 1
            dst = stack.enter_context(target.open('xb'))
            h = hashlib.sha256();count = 0
            while block := src.read(1024**2):
                guard();count += len(block)
                need(count <= row['bytes'], 'expanded member exceeds frozen size')
                h.update(block);dst.write(block)
        need(count == row['bytes'] and h.hexdigest() == row['sha256'], 'restored digest: '+row['path'])
        need(digest(target) == row['sha256'], 'readback digest: '+row['path'])
    return copied

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--repo', type=Path, required=True)
    ap.add_argument('--e1', type=Path, required=True)
    ap.add_argument('--e2', type=Path, required=True)
    ap.add_argument('--output', type=Path, required=True)
    a = ap.parse_args();start = time.monotonic()
    def guard():
        need(time.monotonic()-start < 150, '150s materialization cap; partial output retained')
    need(not a.output.exists(), 'fresh output only')
    repo = a.repo.resolve()
    manifest = checked_file(repo, 'workspace/'+STUDY+'/SHA256_MANIFEST.json')
    need(digest(manifest) == MANIFEST_PIN, 'frozen study manifest')
    result = checked_file(repo, 'workspace/'+STUDY+'/replay-v1/result.json')
    need(digest(result) == RESULT_PIN, 'frozen replay result')
    required = json.loads(result.read_bytes())['sources']
    need(len(required) == 1638, 'source census')
    for name, pin in SYNTHETIC.items():
        need(name not in required or required[name] == pin, 'source collision')
        required[name] = pin
    with ExitStack() as stack:
        archives = {};ledgers = {}
        for key, (_, size, pin, mpin) in ARCHIVES.items():
            guard();path = getattr(a,key)
            need(path.is_file() and not path.is_symlink() and path.stat().st_size == size and digest(path) == pin,
                 'complete frozen ZIP: '+key)
            z = stack.enter_context(zipfile.ZipFile(path));index = archive_index(z)
            raw = z.read(index['ARCHIVE_MANIFEST.json'])
            need(hashlib.sha256(raw).hexdigest() == mpin, 'archive manifest '+key)
            ledger = json.loads(raw)['files']
            need(len({r['path'] for r in ledger}) == len(ledger), 'archive ledger duplicate')
            ledgers[key] = {r['path']:r for r in ledger};archives[key] = (z,index)
        plan = []
        for name,pin in sorted(required.items()):
            safe_name(name);src = repo/'workspace'/name
            if src.is_file():
                checked_file(repo, 'workspace/'+name)
                need(digest(src) == pin, 'mismatched Git file; refuse silent fallback: '+name)
                row = dict(path=name, bytes=src.stat().st_size, sha256=pin, kind='git', source='workspace/'+name)
            else:
                matches = [k for k,l in ledgers.items() if name in l and l[name]['sha256'] == pin]
                need(matches, 'dependency absent from existing archives: '+name)
                key = matches[0];row = dict(ledgers[key][name], kind='archive', archive=key)
            plan.append(row)
        study_files = json.loads(manifest.read_bytes())['files']
        study_files['SHA256_MANIFEST.json'] = dict(bytes=manifest.stat().st_size, sha256=MANIFEST_PIN)
        need(len(study_files) == 38, 'complete frozen study')
        for name,pin in sorted(study_files.items()):
            srcname = 'workspace/'+STUDY+'/'+name;src = checked_file(repo,srcname)
            need(src.stat().st_size == pin['bytes'] and digest(src) == pin['sha256'], 'study file '+name)
            plan.append(dict(path=STUDY+'/'+name, **pin, kind='git', source=srcname))
        guard();need(shutil.disk_usage(a.output.parent).free > sum(r['bytes'] for r in plan)+128*1024**2,
                     'free space including 128 MiB reserve')
        copied = restore_plan(plan,a.output,repo,archives,guard)
    receipt = dict(status='PASS_RESTORED_FROZEN_REPLAY_DEPENDENCIES',utc=dt.datetime.now(dt.timezone.utc).isoformat(),
                   source_result_sha256=RESULT_PIN,study_manifest_sha256=MANIFEST_PIN,
                   dependency_files=len(required), study_files=38, total_files=len(plan),
                   total_bytes=sum(r['bytes'] for r in plan), sources=copied,
                   whole_archive_sha256_verified=True, every_output_readback_sha256_verified=True,
                   original_archives_changed=False, new_solver_runs=0, arithmetic_replay_rerun=False,
                   external_replication=False, wall_seconds=time.monotonic()-start)
    with (a.output/'MATERIALIZATION_RECEIPT.json').open('x',encoding='utf-8') as f:
        json.dump(receipt,f,indent=2,sort_keys=True)
    print(json.dumps(receipt,indent=2))

if __name__ == '__main__':
    main()
