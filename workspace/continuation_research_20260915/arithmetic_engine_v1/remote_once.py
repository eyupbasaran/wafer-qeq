"""One selected compile of the exact synchronous trace-copy candidate."""
import hashlib,json,os,shutil,signal,time
from pathlib import Path
ROOT=Path(__file__).resolve().parent
BOUNDS=dict(compile_seconds=240,runner_seconds=420,outer_seconds=480,transport_seconds=660)
SOURCE_RECEIPT='994093e645a79982b3e07d2fb36e9e6e8ec95d6b99cfb5fe7e012cfd846b2dd6'
PRIOR_RECEIPT='7affd45303dfa4be61fcd0199401654120da916bacdbe31330f55c874aa9e895'
LIB_SHA='d9c1fc1f029a57c832d3ca422275c4c53bdad9fc37fe271bc2889f81a9a75484'
PARENT_INVENTORY='01b29b82ec73f4629d377271b1081a5e4d5d4595bab305593c27fa96052321cd'
PARENT_KERNEL='b048ee0a6b15eaf7e29b1f08919945f9de84ecf60618ea6cd2194ce7bdb7f1b7'
KERNEL='356ffb93502da8d81b0f75c79613d6686e4314b383a61a63e208184aed75a87e'
BEFORE=b'''fn pilot_add(a: f32, b: f32) f32 {
    pilot_aa[0] = a; pilot_ab[0] = b;
    @load_to_dsr(pilot_dst, pilot_cd);
    @load_to_dsr(pilot_src0, pilot_ad);
    @load_to_dsr(pilot_src1, pilot_bd);
    @fadds(pilot_dst, pilot_src0, pilot_src1);
    return pilot_inspect(pilot_ac[0]);
}
fn pilot_sub(a: f32, b: f32) f32 { return pilot_add(a, pilot_neg(b)); }
fn pilot_mul(a: f32, b: f32) f32 {
    var aa: f32 = a;
    pilot_ab[0] = b;
    @load_to_dsr(pilot_dst, pilot_cd);
    @load_to_dsr(pilot_src1, pilot_bd);
    @fmuls(pilot_dst, aa, pilot_src1);
    return pilot_inspect(pilot_ac[0]);
}
fn pilot_div(a: f32, b: f32) f32 {
    if (pilot_divs >= 19 or !pilot_regular(a) or !pilot_regular(b) or b == 0.0) {
        pilot_error(); return 0.0;
    }
    pilot_aa[0] = a; pilot_ab[0] = b;
    pilot_ac[0] = pilot_aa[0] / pilot_ab[0];
    const out: f32 = pilot_inspect(pilot_ac[0]);
    pilot_scalars[24 + pilot_divs] = @bitcast(u32, out);
    pilot_status[9] |= @as(u32, 1) << pilot_divs;
    pilot_divs += 1;
    return out;
}
'''
AFTER=b'''noinline fn pilot_binary(op: u16, a: f32, b: f32) f32 {
    if (op == 0) {
        pilot_aa[0] = a; pilot_ab[0] = b;
        @load_to_dsr(pilot_dst, pilot_cd);
        @load_to_dsr(pilot_src0, pilot_ad);
        @load_to_dsr(pilot_src1, pilot_bd);
        @fadds(pilot_dst, pilot_src0, pilot_src1);
    } else if (op == 1) {
        var aa: f32 = a;
        pilot_ab[0] = b;
        @load_to_dsr(pilot_dst, pilot_cd);
        @load_to_dsr(pilot_src1, pilot_bd);
        @fmuls(pilot_dst, aa, pilot_src1);
    } else if (op == 2) {
        if (pilot_divs >= 19 or !pilot_regular(a) or !pilot_regular(b) or b == 0.0) {
            pilot_error(); return 0.0;
        }
        pilot_aa[0] = a; pilot_ab[0] = b;
        pilot_ac[0] = pilot_aa[0] / pilot_ab[0];
    } else { pilot_error(); return 0.0; }
    const out: f32 = pilot_inspect(pilot_ac[0]);
    if (op == 2) {
        pilot_scalars[24 + pilot_divs] = @bitcast(u32, out);
        pilot_status[9] |= @as(u32, 1) << pilot_divs;
        pilot_divs += 1;
    }
    return out;
}
fn pilot_add(a: f32, b: f32) f32 { return pilot_binary(0, a, b); }
fn pilot_sub(a: f32, b: f32) f32 { return pilot_add(a, pilot_neg(b)); }
fn pilot_mul(a: f32, b: f32) f32 { return pilot_binary(1, a, b); }
fn pilot_div(a: f32, b: f32) f32 { return pilot_binary(2, a, b); }
'''

def need(ok,message):
    if not ok:raise ValueError(message)
def item(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def validate_source(m,root):
    parent=json.loads((root/'parent-source-inventory.json').read_text())
    g=json.loads((root/'generation-manifest.json').read_text())
    need(item(json.dumps(parent,sort_keys=True,separators=(',',':')).encode())['sha256']==PARENT_INVENTORY,'Pinned complete ordinary-source inventory')
    need(g['schema']=='resident-pcg-shared-arithmetic-source-v1' and g['status']=='PASS_SHARED_ARITHMETIC_SOURCE_ONLY_NOT_COMPILED','Trace source schema')
    source={n[len('pilot/source/'):]:pin for n,pin in m['files'].items() if n.startswith('pilot/source/')}
    need(len(source)==1010 and set(source)==set(parent) and source==g['source_files'] and parent==g['parent_source_files'],'Closed source inventories')
    need(g['lineage']['ordinary_compile_receipt']['sha256']==SOURCE_RECEIPT,'Measured ordinary parent')
    need(g['changed_files']==['kernel.csl'] and g['supported_modes']==[0] and g['mode1_supported'] is False,'Same ordinary capability; only kernel changes')
    need(g['selected_owners']==[0,41,519,999] and g['width']==40 and g['height']==25 and g['assignments']==1000 and g['stub_assignments']==996 and g['stub_grid_must_never_run'] is True,'Selected stub grid must never run')
    needed=('reverse_restores_parent','only_kernel_source_changed','all_matrix_and_native_sources_unchanged','all_diagnostics_and_arithmetic_preserved','no_async_arithmetic','actual_source_abi_unchanged')
    need(all(g['assertions'].get(n) is True for n in needed),'All source preservation assertions')
    changed=[]
    for name,pin in source.items():
        raw=(root/'pilot/source'/name).read_bytes();need(item(raw)==pin,'Actual source bytes '+name)
        if pin!=parent[name]:changed.append(name)
        if name=='kernel.csl':
            need(pin==g['output_kernel'] and pin['sha256']==KERNEL and raw.count(AFTER)==1,'Exact reviewed new kernel')
            restored=raw.replace(AFTER,BEFORE,1)
            need(item(restored)==parent[name] and item(restored)['sha256']==PARENT_KERNEL,'Exact shared-engine reversal')
        else:need(pin==parent[name],'Unchanged matrix/native/layout '+name)
    need(changed==['kernel.csl'],'Exactly one changed source file')
    need(g['compiler_invocations']==g['runtime_sessions']==g['network_connections']==0,'Local-only generation')
    return g

def interrupt(signum, frame):
    raise RuntimeError('Bounded ordinary outline diagnostic interrupted ' + str(signum))


def main():
    result = dict(status='FAIL_PREFLIGHT', compile_invocations=0, compile_labels=[],
                  runtime_sessions_requested=0, scientific_entrypoints=0, automatic_retry=False,
                  cleanup=False, stub_grid_never_run=True, full_grid_fit_proven=False,
                  numerical_correctness_proven=False)
    signal.signal(signal.SIGALRM, interrupt)
    signal.alarm(BOUNDS['runner_seconds'])
    try:
        need(os.getuid() == 1000, 'Ubuntu UID')
        need(Path('/sys/devices/virtual/dmi/id/board_asset_tag').read_text().strip() == 'i-05427334d0e0bf830',
             'Authorized VM')
        m = json.loads((ROOT / 'package-manifest.json').read_text())
        need(m['schema'] == 'resident-pcg-arithmetic-engine-compile-v1' and m['remote_namespace'] == str(ROOT)
             and str(ROOT) == '/home/ubuntu/qeq-resident-pcg-arithmetic-engine-20260915-compile-v1'
             and m['bounds'] == BOUNDS and m['compile_invocations_max'] == 1
             and m['runtime_sessions'] == m['scientific_entrypoints'] == 0
             and m['prior_receipt_sha256'] == PRIOR_RECEIPT
             and m['source_lineage_receipt_sha256'] == SOURCE_RECEIPT,
             'Fixed compile-only scope and separate lineage/custody')
        need(time.time() + BOUNDS['runner_seconds'] < m['deadline_epoch'], 'Runner deadline margin')
        actual = set()
        for p in ROOT.rglob('*'):
            need(not p.is_symlink(), 'No package links')
            if p.is_file():
                actual.add(p.relative_to(ROOT).as_posix())
        need(actual == set(m['files']) | {'package-manifest.json'}, 'Closed package inventory')
        for name, pin in m['files'].items():
            path = ROOT / name
            need(item(path.read_bytes()) == pin and not path.stat().st_mode & 0o222,
                 'Exact read-only packaged file ' + name)
        need(item((ROOT / 'paired_probe.py').read_bytes())['sha256'] == LIB_SHA, 'Unchanged qualified capture library')
        import paired_probe as lib
        for name, sha in lib.HELPER_PINS.items():
            need(item((ROOT / name).read_bytes())['sha256'] == sha, 'Pinned helper ' + name)
        import process_support as support
        import elf_initializers as initial
        import elf_gate as gate
        need(m['params'] == lib.PARAMS and m['selected_owners'] == lib.SELECTED
             and m['collector'] == lib.COLLECTOR, 'Unchanged grid/capacities/capture bounds')
        need(item((ROOT / 'initializer-manifest.json').read_bytes())['sha256'] == lib.INITIALIZER_SHA,
             'Frozen matrix manifest')
        validate_source(m, ROOT)
        initializer = json.loads((ROOT / 'initializer-manifest.json').read_text())
        by_payload = initial.verify_manifest(initializer)
        need(support.sha(lib.IMAGE) == '4700f1f4544e0e30b7751840394c517b18ceaf6f35847790ac0bf46f0bfa6b6a', 'SDK image')
        need(support.sha(lib.SDK / 'cs_python') == '62ae6c68371b453c45b0913bb68c820f8dd4662255c12d15d6d82237da5551c6',
             'SDK helper')
        available = next(int(x.split()[1]) * 1024 for x in Path('/proc/meminfo').read_text().splitlines()
                         if x.startswith('MemAvailable:'))
        resources = dict(available_memory_bytes=available, disk_free_bytes=shutil.disk_usage(ROOT).free)
        support.write('resources.json', resources)
        need(available >= 4 * 1024**3 and resources['disk_free_bytes'] >= 3 * 1024**3, 'Resource headroom')
        for name in ('logs', 'tmp', 'objects'):
            (ROOT / name).mkdir(exist_ok=False)
        os.environ.update(APPTAINER_BINDPATH=f'{ROOT}:{ROOT}', SINGULARITY_BINDPATH=f'{ROOT}:{ROOT}',
                          TMPDIR=str(ROOT / 'tmp'), PYTHONDONTWRITEBYTECODE='1', OPENBLAS_NUM_THREADS='1',
                          OMP_NUM_THREADS='1', PATH=str(lib.SDK) + os.pathsep + os.environ['PATH'])
        collector = lib.ObjectCollector(ROOT / 'tmp', ROOT / 'objects/pilot',
                                       selector=lambda raw, parsed: lib.classify_object(raw, parsed, by_payload, initial))
        args = [lib.SDK / 'cs_python', '-B', lib.FRONTEND, '--arch=wse3', './layout.csl',
                '--params=' + ','.join(f'{k}:{v}' for k, v in lib.PARAMS.items()),
                '--fabric-dims=47,27', '--fabric-offsets=4,1', '-o', ROOT / 'pilot/build',
                '--memcpy', '--channels', '1', '--width-west-buf=0', '--width-east-buf=0',
                '--verbose', '--max-parallelism=2']
        result.update(status='FAIL_COMPILE_DIAGNOSTIC', compile_invocations=1, compile_labels=['pilot'])
        collector.start()
        try:
            result['compile_passed'] = support.command('pilot', args, 240, ROOT / 'pilot/source',
                                                       dict(deadline_epoch=m['deadline_epoch']))
        finally:
            result['collector'] = collector.stop()
        status = json.loads((ROOT / 'logs/pilot.status.json').read_text())
        result.update(compile_returncode=status['returncode'], known_terminated=status['known_terminated'])
        need(result['known_terminated'] and result['collector']['thread_joined'], 'Known compiler/collector termination')
        result['object_coverage'] = lib.object_coverage(ROOT / 'objects/pilot', result['collector'], initializer, initial)
        support.write('pilot/object-coverage.json', result['object_coverage'])
        if result['compile_passed']:
            gate.check_params(json.loads((ROOT / 'pilot/build/out.json').read_text())['params'], lib.PARAMS)
            selected = lib.selected_elf_gate(ROOT / 'pilot/build', initializer, initial)
            support.write('pilot/selected-matrix.json', selected)
            result['selected_matrix_gate'] = selected
        for name, pin in m['files'].items():
            need(item((ROOT / name).read_bytes()) == pin, 'All package bytes preserved ' + name)
        complete = (result['object_coverage']['complete_selected_payload_coverage']
                    and not result['collector']['errors'] and not result['collector']['capacity_exhausted']
                    and not result['collector']['scan_limit_hit'])
        result['status'] = 'PASS_OUTLINE_OBJECT_CAPTURE_ONLY' if complete else 'PARTIAL_OUTLINE_DIAGNOSTIC_CAPTURE'
        result['compiler_object_finality_proven'] = False
        return 0
    except BaseException as exc:
        result['error'] = repr(exc)
        return 2
    finally:
        signal.alarm(0)
        with (ROOT / 'operation.json').open('x') as f:
            json.dump(result, f, indent=2, allow_nan=False)


if __name__ == '__main__':
    signal.signal(signal.SIGTERM, interrupt)
    raise SystemExit(main())
