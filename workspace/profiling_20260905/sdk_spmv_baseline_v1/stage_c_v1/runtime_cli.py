"""One simulator session, eight native scalar SpMVs, no performance collection."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
from common import (CaptureStore, PARAMS, RUNTIME_ADDITIONS, RecordingBackend, inventory,
                    load_numerical_inputs, require, sha, verify_package, write_json)
from sdk_adapter import simulator_session


def main(root, manifest_sha):
    root = Path(root).resolve(strict=True)
    manifest = verify_package(root, manifest_sha)
    build = root/'build'
    qualification = json.loads((root/'build-qualification.json').read_text())
    require(qualification['package_manifest_sha256'] == manifest_sha, 'Build/package mismatch')
    require(qualification['status'] == 'compiled-allocated-sections-qualified', 'Build not qualified')
    require(qualification['params'] == PARAMS, 'Wrong build parameters')
    require(inventory(build) == qualification['preload_inventory'], 'Build inventory changed before runtime')
    require(manifest['scope']['candidate_is_unmodified_sdk'] is False, 'Candidate mislabelled')
    bundle, oracles = load_numerical_inputs(root)
    from native_harness import run_protocol
    capture = root/'capture'
    capture.mkdir(exist_ok=False)
    store = CaptureStore(capture/'raw')
    wrapper, report, failure = None, None, None
    write_json(capture/'intent.json', {'scope':'One simulator session, eight scalar SpMV calls, no timing retrieval',
        'package_manifest_sha256':manifest_sha,'physical_endpoint':None,'automatic_retry':False})
    def preflight():
        verify_package(root, manifest_sha)
        require(inventory(build) == qualification['preload_inventory'], 'Image changed before SDK import')
        return True
    numerical_records = []
    def numerical(label, y):
        result = oracles[label].validate_output(y)
        name = f'validation-pair-{len(numerical_records):02d}.json'
        write_json(capture/name, {'event':label,'validation':result})
        numerical_records.append(name)
        return dict(result, accepted=result['passed'])
    try:
        with simulator_session(build, preflight=preflight) as backend:
            wrapper = RecordingBackend(backend, store)
            report = run_protocol(wrapper, bundle, numerical, store.save)
    except BaseException as error:
        failure = repr(error)
    finally:
        write_json(capture/'operations.json', {'operations':wrapper.operations if wrapper else [],
                   'completed_raw_records':store.records,'failure':failure,
                   'incomplete_transfer_caveat':'Failed downloads may contain unavailable partial words; every returned completed download is preserved.'})
    try:
        post = inventory(build)
        write_json(capture/'postload.json', {'postload_inventory':post,'preload_inventory':qualification['preload_inventory']})
        require(all(post.get(n) == v for n,v in qualification['preload_inventory'].items()), 'Preloaded image changed')
        require(set(post)-set(qualification['preload_inventory']) <= RUNTIME_ADDITIONS, 'Unrecognized runtime-added file')
    except BaseException as error:
        failure = (failure + '; ' if failure else '') + repr(error)
    if failure:
        write_json(capture/'failure.json', {'status':'stopped','error':failure,'automatic_retry':False,
                   'completed_raw_records':len(store.records),'physical_endpoint':None})
        raise RuntimeError(failure)
    write_json(capture/'result.json', {'schema':'qeq-sdk-native-stage-c-result-v1',
        'status':'eight-native-spmv-calls-numerically-validated','protocol':report,
        'package_manifest_sha256':manifest_sha,'raw_records':store.records,'numerical_records':numerical_records,
        'source_variant':manifest['source_variant'],'candidate_is_unmodified_sdk':False,
        'physical_endpoint':None,'performance_result':None,
        'scope':'Empirical native correctness for the eight fixed calls only. Not formal FP32 rounding-mode proof, PCG integration, timing or general chemistry validation.'})


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,required=True)
    parser.add_argument('--manifest-sha256',required=True)
    args = parser.parse_args()
    main(args.root,args.manifest_sha256)
