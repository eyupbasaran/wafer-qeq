"""Same-author source/control-continuation tests, NOT native execution tests."""
import importlib.util, json, re, unittest
from pathlib import Path
from derive import H, R, P, C, ident, functions, transform

OLD = (P/'source/kernel.csl').read_text()
NEW = (C/'source/kernel.csl').read_text()

def body(s,name):
    a,b = functions(s)[name]
    return s[a:b]

def inverse(s):
    """Read the published change certificate, not a second call to the builder."""
    cert=json.loads((H/'TRANSFORMATION.json').read_text())
    assert s.count(cert['insert'])==1
    s=s.replace(cert['insert'],'')
    for edit in reversed(cert['edits']):
        assert s.count(edit['after'])==1
        s=s.replace(edit['after'],edit['before'])
    return s

def normalize_continuations(s):
    """Independent allowlist of allowed statement changes in the four handlers."""
    restored={}
    for name in ('fsai_enter','fsai_external_completion','fsai_barrier_done','fsai_begin_phase'):
        b=body(s,name)
        if name=='fsai_enter':
            b=b.replace(') u16 {',') void {',1).replace('return FSAI_DONE;','return;')
            b=b.replace('return FSAI_BEGIN_PRODUCT;',
                'fsai_begin_product(if (kind == 5) @as(u32,5) else @as(u32,4));')
        elif name=='fsai_begin_phase':
            b=b.replace(') u16 {',') void {',1)
            b=b.replace('return FSAI_JOIN_PHASE;','fsai_phase_join(); return;')
            assert b.endswith('    return FSAI_DONE;\n}')
            b=b[:-len('    return FSAI_DONE;\n}')]+ '}'
        else:
            b=b.replace(') u16 {',') bool {',1)
            b=b.replace('return FSAI_UNHANDLED;','return false;')
            b=b.replace('return FSAI_DONE;','return true;')
            if name=='fsai_external_completion':
                b=b.replace('return FSAI_JOIN_PHASE;','fsai_phase_join();\n    return true;')
            else:
                for token,call in [('FSAI_FINISH','fsai_finish()'),
                    ('FSAI_BEGIN_PHASE','fsai_begin_phase()'),('FSAI_EVALUATE','fsai_evaluate()'),
                    ('FSAI_BEGIN_GT','fsai_begin_product(5)')]:
                    b=b.replace('return '+token+';',call+'; return true;')
        restored[name]=b
    return restored

def dispatcher_edges():
    """The exact dispatcher body is frozen by the tests; these are its transitions."""
    return {
        'ENTER':{'DONE','BEGIN_PRODUCT'}, 'MP_DONE':{'UNHANDLED','DONE','JOIN_PHASE'},
        'AR_DONE':{'UNHANDLED','DONE','FINISH','BEGIN_PHASE','EVALUATE','BEGIN_GT'},
        'BEGIN_PHASE':{'JOIN_PHASE','DONE'}, 'JOIN_PHASE':{'DONE'},
        'EVALUATE':{'DONE'}, 'FINISH':{'DONE'}, 'BEGIN_GT':{'BEGIN_PRODUCT'},
        'BEGIN_PRODUCT':{'DONE'}}

class DesignTests(unittest.TestCase):
    def test_closed_source_inventory(self):
        m=json.loads((C/'manifest.json').read_text())
        actual={p.relative_to(C/'source').as_posix():ident(p.read_bytes())
            for p in (C/'source').rglob('*') if p.is_file()}
        self.assertEqual(actual,m['sources']);self.assertEqual(len(actual),80)

    def test_exactly_one_source_changed(self):
        a=json.loads((P/'manifest.json').read_text())['sources']
        b=json.loads((C/'manifest.json').read_text())['sources']
        self.assertEqual(set(a),set(b))
        self.assertEqual([n for n in a if a[n]!=b[n]],['kernel.csl'])
        for n in ('ABI.json','FACTOR_PAYLOAD.json'):
            self.assertEqual((P/n).read_bytes(),(C/n).read_bytes())

    def test_entire_parent_recovered(self):
        self.assertEqual(inverse(NEW),OLD)

    def test_handler_body_allowlist(self):
        for name,b in normalize_continuations(NEW).items(): self.assertEqual(b,body(OLD,name),name)

    def test_original_numerics_and_checks_exact(self):
        names=('fsai_error','fsai_regular','fsai_multiply','fsai_add','fsai_mark',
               'fsai_check_coverage','fsai_finish','fsai_phase_join','fsai_begin_product','fsai_evaluate')
        for name in names: self.assertEqual(body(NEW,name),body(OLD,name),name)

    def test_no_global_buffer_or_alias_change(self):
        # Includes original H/controller globals, pointers, DSDs and factor arrays.
        def outside_functions(s):
            for a,b in sorted(functions(s).values(),reverse=True): s=s[:a]+s[b:]
            return re.findall(r'(?m)^var [\s\S]*?;',s)
        self.assertEqual(outside_functions(OLD),outside_functions(NEW))

    def test_only_one_new_noinline_boundary(self):
        a=set(re.findall(r'noinline fn (\w+)',OLD)); b=set(re.findall(r'noinline fn (\w+)',NEW))
        self.assertEqual(b-a,{'fsai_dispatch'});self.assertTrue(a<=b)

    def test_no_new_task_color_queue_binding(self):
        for pattern in (r'@bind\w*\([^;]+;',r'@get_(?:local_task_id|color|input_queue|output_queue)\([^;]+;',r'@activate\([^;]+;'):
            self.assertEqual(re.findall(pattern,OLD),re.findall(pattern,NEW))

    def test_single_dispatch_callsite_per_transition_handler(self):
        d=body(NEW,'fsai_dispatch')
        for name in ('fsai_enter','fsai_external_completion','fsai_barrier_done','fsai_begin_phase',
                     'fsai_phase_join','fsai_evaluate','fsai_finish','fsai_begin_product'):
            calls=[]
            for caller,(a,b) in functions(NEW).items():
                # skip signature; no recursion
                for _ in re.finditer(r'\b'+name+r'\(',NEW[a:b].split('{',1)[1]): calls.append(caller)
            self.assertEqual(calls,['fsai_dispatch'],name)
        self.assertEqual(d.count('fsai_begin_product('),1)

    def test_old_solver_fast_paths_do_not_call_dispatch(self):
        self.assertIn('if (fsai_status[0] == 2) {\n        if (fsai_dispatch(FSAI_MP_DONE,0,0,4))',body(NEW,'external_completion'))
        self.assertIn('if (fsai_status[0] != 0) {\n        if (fsai_dispatch(FSAI_AR_DONE,0,0,4))',body(NEW,'barrier_done'))
        self.assertIn('if (fsai_status[0] != 2) { return FSAI_UNHANDLED; }',body(NEW,'fsai_external_completion'))
        self.assertIn('if (state == 0) { return FSAI_UNHANDLED; }',body(NEW,'fsai_barrier_done'))

    def test_dispatcher_matches_frozen_template(self):
        self.assertIn((H/'dispatch.inc.csl').read_text(),NEW)
        # Closed set of constant values, no collision or out-of-range action.
        pairs=re.findall(r'const FSAI_(\w+): u16 = (\d+);',(H/'dispatch.inc.csl').read_text())
        self.assertEqual(dict(pairs),dict(zip(['UNHANDLED','DONE','ENTER','MP_DONE','AR_DONE',
            'BEGIN_PHASE','JOIN_PHASE','EVALUATE','FINISH','BEGIN_PRODUCT','BEGIN_GT'],map(str,range(11)))))

    def test_closed_action_graph_terminates_in_three_steps(self):
        edges=dispatcher_edges()
        def paths(n,seen=()):
            self.assertNotIn(n,seen)
            if n in ('DONE','UNHANDLED'): return [seen+(n,)]
            return [p for child in edges[n] for p in paths(child,seen+(n,))]
        traces=[p for root in ('ENTER','MP_DONE','AR_DONE') for p in paths(root)]
        self.assertEqual(max(len(p)-1 for p in traces),3)
        for p in traces:
            self.assertLessEqual(sum(x in ('JOIN_PHASE','EVALUATE','BEGIN_PRODUCT') for x in p),1)

    def test_gt_and_clamped_entry_kind(self):
        d=body(NEW,'fsai_dispatch')
        self.assertIn('var product_kind: u32 = kind;',d)
        self.assertIn('product_kind = 5; action = FSAI_BEGIN_PRODUCT;',d)
        self.assertIn('fsai_begin_product(if (product_kind == 5) @as(u32,5) else @as(u32,4));',d)
        self.assertEqual(body(NEW,'fsai_barrier_done').count('return FSAI_BEGIN_GT;'),1)

    def test_action_graph_matches_actual_handler_returns(self):
        edge=dispatcher_edges()
        for event,name in [('ENTER','fsai_enter'),('MP_DONE','fsai_external_completion'),
                           ('AR_DONE','fsai_barrier_done'),('BEGIN_PHASE','fsai_begin_phase')]:
            returns=set(re.findall(r'return FSAI_(\w+);',body(NEW,name)))
            self.assertEqual(returns,edge[event])
        d=body(NEW,'fsai_dispatch')
        for event,name in [('ENTER','fsai_enter(mode,purpose,kind)'),
                           ('MP_DONE','fsai_external_completion()'),('AR_DONE','fsai_barrier_done()'),
                           ('BEGIN_PHASE','fsai_begin_phase()')]:
            self.assertIn(f'action == FSAI_{event}) {{\n            action = {name};',d)
        for event,name in [('JOIN_PHASE','fsai_phase_join'),('EVALUATE','fsai_evaluate'),('FINISH','fsai_finish')]:
            self.assertIn(f'action == FSAI_{event}) {{\n            {name}(); action = FSAI_DONE;',d)

    def test_three_rpc_entries_keep_argument_values(self):
        for name,args in [('factor_packet','0,fsai_config[2],fsai_config[1]'),('factor_setup','1,0,4'),('factor_apply','1,1,4')]:
            self.assertEqual(body(NEW,name),f'fn {name}() void {{ if (fsai_dispatch(FSAI_ENTER,{args})) {{ return; }} }}')

    def test_regressions_rejected_by_source_certificate(self):
        for before,after in [('fsai_error(20);','fsai_error(21);'),
                             ('phase < 20','phase < 19'),('fsai_witness[offset+row]','fsai_witness[offset]')]:
            bad=NEW.replace(before,after,1)
            try: restored=inverse(bad)
            except AssertionError: continue
            self.assertNotEqual(restored,OLD)

    def test_deterministic_rebuild(self):
        rebuilt,_,_=transform(OLD);self.assertEqual(rebuilt,NEW)

    def test_original_six_source_contracts_through_inverse(self):
        # Reuse the same-author earlier six checks with candidate C, while undoing
        # ONLY E3d control edits for the old hook-shape check. Real factor/schedule
        # tests read the new candidate's actual serialized payloads.
        spec=importlib.util.spec_from_file_location('e3b_tests',R/'fsai_native_compile_20260929_v1/test_source.py')
        module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);module.C=C
        suite=unittest.defaultTestLoader.loadTestsFromTestCase(module.SourceTests)
        original=Path.read_text
        def patched(p,*a,**kw):
            text=original(p,*a,**kw)
            return inverse(text) if p.resolve()==(C/'source/kernel.csl').resolve() else text
        from unittest.mock import patch
        with patch.object(Path,'read_text',patched): result=unittest.TestResult();suite.run(result)
        self.assertEqual(result.testsRun,6);self.assertFalse(result.errors+result.failures,result.errors+result.failures)

if __name__=='__main__': unittest.main(verbosity=2)
