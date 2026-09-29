"""Synthetic qualification tests; never inspect a new compiled candidate."""
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import types
import unittest
from unittest import mock

spec = importlib.util.spec_from_file_location('capacity_linked_tested', Path(__file__).with_name('linked_audit.py'))
M = importlib.util.module_from_spec(spec); spec.loader.exec_module(M)


def symbol(name, address, size, typ=8):
    return dict(name=name, type=1, address=address, bytes=size, section_index=1,
                section='.bss' if typ == 8 else '.data', section_flags=3, section_type=typ)


def state_fixture(progbits=False):
    rows = []; address = 128
    for name, size in M.HQ_BACKINGS.items():
        rows.append(symbol(name, address, size, 1 if progbits else 8)); address += size
    legacy = types.SimpleNamespace(canonical=lambda n: n.split('$$')[-1],
                                  loads=lambda data: [(1,6,0,0,0,4096,4096,16)])
    return bytes(4096), [{}, dict(offset=0,address=0)], rows, legacy


def pilot_symbols(clock=True):
    h = M.grid_helper(); rows = []; address = 2000
    for name, size in dict(h.BACKINGS,pilot_phase=2,pilot_armed=2,pilot_divs=2,pilot_roots=2).items():
        if name == 'pilot_clock' and not clock: continue
        rows.append(symbol(name,address,size)); address += size
    return rows


def summary_rows(endpoint=48128):
    return [dict(owner=o, static_end=endpoint, static_headroom=49152-endpoint,
                 reserve_pass=endpoint<=48128,
                 hq_state=dict(source_derived_sizes=True, private_backing_review_required=False,
                               backings={n:dict(bytes=size) for n,size in M.HQ_BACKINGS.items()}))
            for o in M.SELECTED]


def receipt_fixture(**overrides):
    h = M.grid_helper(); root = Path('synthetic-return')
    candidate = (M.HERE/'candidate-selected-v1/manifest.json').read_bytes()
    lineage = (M.HERE/'lineage-v1/result.json').read_bytes()
    kernel = b'synthetic source'; kernel_pin = M.ident(kernel)
    manifest = dict(selected_owners=M.SELECTED, sources={'kernel.csl':kernel_pin})
    package = dict(schema=M.PACKAGE_SCHEMA,params=h.PARAMS,candidate_manifest_sha256=M.CANDIDATE_SHA,
                   selected_owners=M.SELECTED, files={'source/kernel.csl':kernel_pin,
                   'provenance/source-lineage.json':M.ident(lineage)},
                   remote_namespace=M.NAMESPACE,bounds=M.BOUNDS,compile_invocations_max=1,
                   runtime_sessions=0,scientific_entrypoints=0,capacity_only=True,
                   stub_grid_must_never_run=True,static_limit_bytes=48128,source_lineage_sha256=M.LINEAGE_SHA)
    status = dict(known_terminated=True,returncode=0,timeout=False,descendants_after_leader_exit=[])
    operation = dict(status='PASS_COMPILER_EXIT_ONLY_UNQUALIFIED',compile_invocations=1,
                     compile_labels=['compile'],compile_passed=True,runtime_sessions_requested=0,scientific_entrypoints=0,
                     capacity_only=True,static_limit_bytes=48128,selected_stub_grid_never_run=True,runtime_binding_proven=False)
    status.update(overrides.get('status',{})); operation.update(overrides.get('operation',{})); package.update(overrides.get('package',{}))
    raw = {'candidate-manifest.json':candidate,'source/kernel.csl':kernel,
           'provenance/source-lineage.json':lineage,
           'package-manifest.json':json.dumps(package).encode(),
           'logs/compile.status.json':json.dumps(status).encode(),
           'operation.json':json.dumps(operation).encode(),'build/bin/synthetic.elf':b'not an ELF, never parsed'}
    inventory = {n:M.ident(v) for n,v in raw.items()}
    receipt = dict(files=inventory,guard_phase='awaiting_results',shutdown_armed=False,job=M.JOB,returncode=0)
    receipt.update(overrides.get('receipt',{}))
    raw['retrieval-manifest.json'] = json.dumps(receipt).encode()
    files = {n:M.ident(v) for n,v in raw.items()}
    helper = types.SimpleNamespace(PARAMS=h.PARAMS, relative=h.relative,
        read=lambda p:raw[Path(p).relative_to(root).as_posix()], tree=lambda _:files)
    return root, M.ident(raw['retrieval-manifest.json'])['sha256'], manifest, M.ident(candidate), helper


class CapacityLinkedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.h = M.grid_helper()
        cls.legacy, *_ = cls.h.helpers(cls.h.matrix_spec(cls.h.PARAMS))

    def test_exact_helper_unchanged(self):
        self.assertEqual(hashlib.sha256(M.GRID_PATH.read_bytes()).hexdigest(), M.GRID_SHA)
        self.assertEqual(len(self.h.BACKINGS),17)
        self.assertEqual(sum(self.h.BACKINGS.values()),1656)

    def test_actual_reviewed_source_declarations_only(self):
        base = M.HERE/'candidate-selected-v1/source'
        requirements = M.source_state_contract((base/'kernel.csl').read_bytes(),(base/'hypersparse_spmv/pe.csl').read_bytes())
        self.assertEqual(requirements,M.HQ_BACKINGS)
        self.assertEqual(requirements['spmv_mod.hq_packet'],804)
        self.assertEqual(requirements['hq_probe_active'],2)

    def test_source_mode_or_packet_tamper_rejected(self):
        base = M.HERE/'candidate-selected-v1/source'
        kernel=(base/'kernel.csl').read_bytes();native=(base/'hypersparse_spmv/pe.csl').read_bytes()
        for changed in (native.replace(b'var h_mode:',b'const h_mode:'),
                        native.replace(b'@zeros([201]u32)',b'@zeros([241]u32)'),
                        native.replace(b'(native_status.*)[1] != 1 or',b'(native_status.*)[1] != mode + 1 or')):
            with self.assertRaises(ValueError):M.source_state_contract(kernel,changed)

    def test_all_hq_backings_bss_pass_without_any_function_symbols(self):
        data,sections,rows,legacy=state_fixture()
        result=M.hq_objects(data,sections,rows,legacy)
        self.assertEqual(set(result['backings']),set(M.HQ_BACKINGS))
        self.assertFalse(result['named_function_symbol_required'])
        self.assertFalse(result['compiled_reachability_proven'])
        self.assertFalse(result['mathematical_correctness_proven'])

    def test_progbits_zero_and_file_coverage_pass(self):
        data,sections,rows,legacy=state_fixture(True)
        self.assertEqual(len(M.hq_objects(data,sections,rows,legacy)['backings']),17)

    def test_nonzero_initializer_rejected(self):
        data,sections,rows,legacy=state_fixture(True)
        changed=bytearray(data);changed[rows[0]['address']]=1
        with self.assertRaisesRegex(ValueError,'zero initializer'):M.hq_objects(bytes(changed),sections,rows,legacy)

    def test_missing_private_is_review_not_mathematical_failure(self):
        data,sections,rows,legacy=state_fixture()
        with self.assertRaises(M.PrivateStateReview) as caught:M.hq_objects(data,sections,rows[1:],legacy)
        result=M.failure_result(caught.exception)
        self.assertTrue(result['private_backing_review_required'])
        self.assertFalse(result['mathematical_failure_demonstrated'])
        self.assertFalse(result['numerical_correctness_proven'])

    def test_wrong_extent_and_distinct_duplicate_require_review(self):
        data,sections,rows,legacy=state_fixture()
        wrong=copy.deepcopy(rows);wrong[0]['bytes']=2
        duplicate=copy.deepcopy(rows);duplicate.append(dict(rows[0],address=3000))
        for changed in (wrong,duplicate):
            with self.assertRaises(M.PrivateStateReview):M.hq_objects(data,sections,changed,legacy)

    def test_same_backing_alias_allowed(self):
        data,sections,rows,legacy=state_fixture()
        rows.append(dict(rows[0],name='$$csl_base_address$$9$$'+rows[0]['name']))
        self.assertEqual(len(M.hq_objects(data,sections,rows,legacy)['backings'][rows[0]['name']]['symbol_aliases']),2)

    def test_overlap_with_pilot_or_unknown_object_rejected(self):
        data,sections,rows,legacy=state_fixture()
        rows.append(symbol('pilot_hidden',rows[0]['address'],2))
        with self.assertRaisesRegex(ValueError,'overlaps'):M.hq_objects(data,sections,rows,legacy)

    def test_nonwritable_or_high_address_rejected(self):
        for change in (dict(section_flags=2),dict(address=49152)):
            data,sections,rows,legacy=state_fixture();rows[0].update(change)
            with self.assertRaises(ValueError):M.hq_objects(data,sections,rows,legacy)

    def test_missing_load_and_truncated_progbits_coverage_rejected(self):
        for filesz,memsz in ((0,0),(64,4096)):
            data,sections,rows,legacy=state_fixture(True)
            legacy.loads=lambda d:[(1,6,0,0,0,filesz,memsz,16)]
            with self.assertRaises(ValueError):M.hq_objects(data,sections,rows,legacy)

    def test_nobits_nonzero_file_overlap_rejected(self):
        data,sections,rows,legacy=state_fixture()
        changed=bytearray(data);changed[rows[0]['address']]=7
        with self.assertRaisesRegex(ValueError,'NOBITS.*nonzero'):
            M.hq_objects(bytes(changed),sections,rows,legacy)

    def test_nobits_zero_file_prefix_and_zero_fill_tail(self):
        data,sections,rows,legacy=state_fixture()
        legacy.loads=lambda d:[(1,6,0,0,0,130,4096,16)]
        result=M.hq_objects(data,sections,rows,legacy)
        self.assertTrue(result['nobits_load_file_intersections_zero_checked'])

    def test_nobits_partial_second_load_nonzero_rejected(self):
        data,sections,rows,legacy=state_fixture()
        changed=bytearray(data);changed[3000]=9
        legacy.loads=lambda d:[(1,6,0,0,0,0,4096,16),(1,6,3000,129,0,1,1,1)]
        with self.assertRaisesRegex(ValueError,'NOBITS.*nonzero'):
            M.hq_objects(bytes(changed),sections,rows,legacy)

    def test_invalid_load_file_memory_extents_rejected(self):
        data,sections,rows,legacy=state_fixture()
        for load in ((1,6,0,0,0,5000,4096,16),(1,6,4096,0,0,1,4096,16)):
            legacy.loads=lambda d:[load]
            with self.assertRaisesRegex(ValueError,'Valid PT_LOAD'):
                M.hq_objects(data,sections,rows,legacy)

    def test_existing_root_clock_rule_preserved(self):
        with self.assertRaisesRegex(ValueError,'missing pilot_clock'):
            self.h.named_for_owner(self.legacy,[],pilot_symbols(False),1499,M.SELECTED)
        self.assertFalse(self.h.named_for_owner(self.legacy,[],pilot_symbols(False),1249,M.SELECTED)['emitted_clock'])

    def test_existing_private_pilot_v_rule_preserved(self):
        rows=[r for r in pilot_symbols() if r['name']!='pilot_v']
        with self.assertRaisesRegex(ValueError,'missing pilot_v'):
            self.h.named_for_owner(self.legacy,[],rows,1249,M.SELECTED)

    def test_exact_selection_and_static_reserve(self):
        result=M.summarize(summary_rows(),M.SELECTED,1500,1492,self.h)
        self.assertEqual(result['status'],'PASS_SELECTED_HQ_CAPACITY_STATIC_ONLY')
        self.assertFalse(result['runtime_fit_proven']);self.assertFalse(result['full_grid_fit_proven'])
        result=M.summarize(summary_rows(48129),M.SELECTED,1500,1492,self.h)
        self.assertEqual(result['status'],'FAIL_SELECTED_HQ_CAPACITY_STATIC_RESERVE')

    def test_missing_duplicate_or_omitted_worst_owner_rejected(self):
        rows=summary_rows()
        for changed in (rows[:-1],rows[:-1]+[rows[0]]):
            with self.assertRaises(ValueError):M.summarize(changed,M.SELECTED,1500,1492,self.h)
        with self.assertRaises(ValueError):M.summarize(rows,[o for o in M.SELECTED if o!=1249],1500,1493,self.h)

    def test_missing_hq_qualification_cannot_pass_summary(self):
        rows=summary_rows();rows[0]['hq_state']['backings'].pop('spmv_mod.h_mode')
        with self.assertRaises(ValueError):M.summarize(rows,M.SELECTED,1500,1492,self.h)

    def test_payload_binding_remains_exact(self):
        tile=dict(owner=1249,arrays={'a':dict(bytes=4,sha256='exact')})
        init=dict(payload_sha256='payload',objects={'a':dict(bytes=4,sha256='exact')})
        self.assertEqual(self.h.bind_owner(init,{'payload':tile},M.SELECTED)['owner'],1249)
        init['objects']['a']['sha256']='wrong'
        with self.assertRaises(ValueError):self.h.bind_owner(init,{'payload':tile},M.SELECTED)

    def test_matching_clean_transport_contract(self):
        build,files,custody=M.authenticate(*receipt_fixture())
        self.assertTrue(custody['compiler_exit_success'])
        self.assertIn('bin/synthetic.elf',files)

    def test_old_schema_failed_compile_or_runtime_cannot_qualify(self):
        cases=[dict(package={'schema':'resident-grid50x30-compile-v1'}),
               dict(package={'selected_owners':[0,1499]}),
               dict(status={'returncode':1}),dict(status={'returncode':True}),
               dict(status={'timeout':True}),dict(status={'known_terminated':False}),
               dict(status={'descendants_after_leader_exit':[123]}),
               dict(operation={'runtime_sessions_requested':1}),
               dict(operation={'compile_invocations':0}),dict(operation={'scientific_entrypoints':1})]
        for kwargs in cases:
            with self.subTest(kwargs=kwargs),self.assertRaises(ValueError):M.authenticate(*receipt_fixture(**kwargs))

    def test_wrong_job_noninteger_or_nonzero_receipt_rejected(self):
        for changed in ({'job':'resident-grid50x30-runtime-v2-20260916'},
                        {'returncode':2},{'returncode':False},{'returncode':'0'}):
            with self.subTest(changed=changed),self.assertRaisesRegex(ValueError,'successful capacity job'):
                M.authenticate(*receipt_fixture(receipt=changed))

    def test_wrong_namespace_bounds_or_scope_rejected(self):
        cases=[{'remote_namespace':M.NAMESPACE+'-other'},
               {'bounds':dict(M.BOUNDS,compile_seconds=241)},
               {'capacity_only':False},{'stub_grid_must_never_run':False},
               {'static_limit_bytes':49152},{'source_lineage_sha256':'0'*64},
               {'compile_invocations_max':2},{'runtime_sessions':1},{'scientific_entrypoints':1}]
        for changed in cases:
            with self.subTest(changed=changed),self.assertRaisesRegex(ValueError,'reviewed namespace'):
                M.authenticate(*receipt_fixture(package=changed))

    def test_operation_cannot_drop_capacity_classification(self):
        for changed in ({'capacity_only':False},{'static_limit_bytes':49152},
                        {'selected_stub_grid_never_run':False},{'runtime_binding_proven':True}):
            with self.subTest(changed=changed),self.assertRaisesRegex(ValueError,'capacity-only classification'):
                M.authenticate(*receipt_fixture(operation=changed))

    def test_wrong_candidate_rejected_before_any_tree_or_matrix_read(self):
        with mock.patch.object(M,'grid_helper',return_value=object()):
            with self.assertRaisesRegex(ValueError,'Exact reviewed capacity'):
                M.source_contract(Path('unused'),'0'*64)


if __name__=='__main__':unittest.main(verbosity=2)
