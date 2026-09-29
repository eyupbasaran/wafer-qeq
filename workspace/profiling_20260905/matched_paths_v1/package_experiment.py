"""Create a fresh package containing the qualified image, frozen inputs and new driver."""
import hashlib
import json
from pathlib import Path
import shutil
import sys
import tarfile

HERE=Path(__file__).resolve().parent
PARENT=HERE.parent/'zero_fill_v1'
sys.path.insert(0,str(HERE))
from run_campaign import tree_sha
from build_driver import derive


def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    oldroot=PARENT/'package-v1'
    old=json.loads((oldroot/'package_manifest.json').read_text())
    assert sha(oldroot/'package_manifest.json')=='60e46123e5763670f0340f0fedc6a4b5284c3292198407eb326b0395d449e4a3'
    for entry in old['files']:
        p=oldroot/entry['path']
        assert p.stat().st_size==entry['bytes'] and sha(p)==entry['sha256']
    evidence=PARENT/'evidence-complete-v1'
    analysis=json.loads((PARENT/'analysis-v1/analysis.json').read_text())
    assert analysis['status']=='validated' and analysis['all_six_scientific_arrays_bitwise_equal']
    assert analysis['scientific_gates_rerun_locally_for_all_six']
    assert analysis['measurements']['allbuffers']['repeat_cycles']==[781717,781717]
    builds=json.loads((evidence/'experiment_builds.json').read_text())
    reconciliation=json.loads((PARENT/'reconciliation-v1/materialization_reconciliation.json').read_text())
    arm=reconciliation['arms']['allbuffers']
    build=evidence/'builds/allbuffers'
    assert tree_sha(build)==arm['postload_tree_sha256']=='ce5d89b374892576240c690090bd5a2746e2c3ec8751f689e4216ad66f5b94fe'
    assert builds['arms']['allbuffers']['compiled_tree_sha256']==arm['preload_tree_sha256']
    generated=HERE/'generated-v1'
    driver_bytes,driver_diff,driver_ledger=derive((oldroot/'run_profile.py').read_bytes())
    assert (generated/'run_matched_paths.py').read_bytes()==driver_bytes
    assert (generated/'driver.diff').read_bytes()==driver_diff
    assert json.loads((generated/'driver_operations.json').read_text())==driver_ledger
    root=HERE/'package-v1';root.mkdir(exist_ok=False)
    for entry in old['files']:
        dest=root/entry['path'];dest.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(oldroot/entry['path'],dest)
    shutil.copytree(build,root/'build')
    shutil.copytree(generated,root/'driver_changes')
    shutil.copyfile(generated/'run_matched_paths.py',root/'run_matched_paths.py')
    shutil.copyfile(HERE/'run_campaign.py',root/'run_campaign.py')
    provenance=root/'provenance';provenance.mkdir()
    parents={'parent_package_manifest.json':oldroot/'package_manifest.json',
        'parent_analysis.json':PARENT/'analysis-v1/analysis.json',
        'parent_experiment_builds.json':evidence/'experiment_builds.json',
        'materialization_reconciliation.json':PARENT/'reconciliation-v1/materialization_reconciliation.json'}
    for name,source in parents.items():shutil.copyfile(source,provenance/name)
    metadata={'schema':'qeq-matched-path-package-v1','endpoint':'ubuntu@13.62.104.221',
        'purpose':'Same-image optimized control/exact comparison; no compilation or physical hardware.',
        'sdk_image_sha256':old['sdk_image_sha256'],
        'capture_order':['0-control','1-exact','2-exact','3-control'],
        'experimental_source':old['experimental_arms']['allbuffers'],
        'driver_derivation':'driver_changes/driver_operations.json',
        'compiled_build':{'path':'build','compiled_tree_sha256':arm['postload_tree_sha256'],
            'preload_tree_sha256':arm['preload_tree_sha256'],
            'parameters':builds['arms']['allbuffers']['parameters'],'runtime_generated_files':arm['added_files']},
        'source_parent':{'package_manifest_sha256':sha(parents['parent_package_manifest.json']),
            'analysis_sha256':sha(parents['parent_analysis.json']),
            'experiment_builds_sha256':sha(parents['parent_experiment_builds.json']),
            'materialization_reconciliation_sha256':sha(parents['materialization_reconciliation.json'])},
        'files':[{'path':p.relative_to(root).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)}
            for p in sorted(root.rglob('*')) if p.is_file()]}
    with (root/'package_manifest.json').open('x') as f:json.dump(metadata,f,indent=2,sort_keys=True)
    archive=HERE/'package-v1.tar.gz'
    with archive.open('xb') as f:
        with tarfile.open(fileobj=f,mode='w:gz') as tar:
            for p in sorted(root.rglob('*')):
                if p.is_file():tar.add(p,arcname=p.relative_to(root).as_posix(),recursive=False)
    print(json.dumps({'archive':str(archive),'bytes':archive.stat().st_size,'sha256':sha(archive),
        'package_manifest_sha256':sha(root/'package_manifest.json'),'files':len(metadata['files'])}))


if __name__=='__main__':main()
