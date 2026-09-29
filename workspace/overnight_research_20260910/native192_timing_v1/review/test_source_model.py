"""Local source/ABI and abstract epoch-contract tests; no compiler or SDK."""
import hashlib
import re
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
OLD = ROOT.parent / "sdk_principal192_rowscratch_v1" / "source"
SRC = ROOT / "source"
PREFIX = Path("benchmarks/spmv-hypersparse/src")
AR = ROOT.parent / "scalar_custom_timing_v2/device/third_party/cerebras_allreduce"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


class EpochModel:
    """A deliberately small contract model, not an execution model of CSL."""
    def __init__(self):
        self.last = 0
        self.count = 0
        self.errors = 0

    def call(self, epoch, mode, *, uniform=True, callback_count=1):
        events = ["precheck", "ready_gather", "t0", "release", "prepare"]
        bad = not uniform or epoch != self.last+1 or not 0 < epoch <= 65535 or mode not in (0,1)
        if bad:
            self.errors = min(65535, self.errors+1)
        starts = callbacks = 0
        if not bad and mode == 1:
            starts = 1
            events += ["native_init", "native_body"]
            if callback_count != 1:
                self.errors = min(65535, self.errors+1)
                return {"complete": False, "events": events, "errors": self.errors}
            callbacks = 1
            events.append("native_callback")
        events += ["done_gather", "t1", "ack", "host_unblock"]
        self.last = epoch
        self.count = min(65535, self.count+1)
        return {"complete": True, "events": events, "body_status": [1,starts,callbacks,mode],
                "epoch": epoch, "completed_epochs": self.count, "errors": self.errors}


class SourceTests(unittest.TestCase):
    def test_qualified_numerical_module_is_byte_identical(self):
        relative = PREFIX / "hypersparse_spmv/pe.csl"
        self.assertEqual((SRC/relative).read_bytes(), (OLD/relative).read_bytes())
        self.assertEqual(sha(SRC/relative), "c9cef25b25d00da9a74dc1a095ae46d77167fa362779276185fabf34ab0057f3")

    def test_full_original_source_closure_and_only_two_changes(self):
        original = {p.relative_to(OLD).as_posix(): p for p in OLD.rglob("*") if p.is_file()}
        self.assertEqual(len(original), 11)
        changed = [name for name,p in original.items() if p.read_bytes() != (SRC/name).read_bytes()]
        self.assertEqual(sorted(changed), sorted([(PREFIX/"kernel.csl").as_posix(), (PREFIX/"layout.csl").as_posix()]))
        actual = {p.relative_to(SRC).as_posix() for p in SRC.rglob("*") if p.is_file()}
        added = {(PREFIX/"third_party/cerebras_allreduce"/name).as_posix() for name in ("pe.csl","layout.csl")}
        self.assertEqual(actual, set(original) | added)

    def test_common_wrapper_copy_is_exact_qualified_revision(self):
        expected = {"pe.csl": "46594ffe75f5768b4cfb262e540d0a5c169afc5c0e809fa95366992f12ce7c35",
                    "layout.csl": "c8cfc8e1ac6dbdffd35fb59d8b615f007ba7988a8e8958bb9dbe44957a0af6d3"}
        for name,digest in expected.items():
            target = SRC/PREFIX/"third_party/cerebras_allreduce"/name
            self.assertEqual(target.read_bytes(), (AR/name).read_bytes())
            self.assertEqual(sha(target), digest)

    def test_enclosing_kernel_outside_wrapper_reverses_to_original(self):
        original = (OLD/PREFIX/"kernel.csl").read_text()
        current = (SRC/PREFIX/"kernel.csl").read_text()
        current = re.sub(r"\n// TIMING-WRAPPER-BEGIN\n.*?// TIMING-WRAPPER-END\n", "\n", current, flags=re.S)
        current = current.replace("\n// TIMING-WRAPPER: native-layout principal192 resident timing, not redistribution.\nparam reduceParams;\nparam px: u16;\nparam py: u16;\n", "")
        current = current.replace(".f_callback = native_complete,", ".f_callback = sys_mod.unblock_cmd_stream,")
        # All nonblank lines outside the added block are exactly preserved.
        self.assertEqual([x for x in current.splitlines() if x.strip()],
                         [x for x in original.splitlines() if x.strip()])

    def test_new_abi_all_exports_and_array_lengths(self):
        source = (SRC/PREFIX/"kernel.csl").read_text()
        layout = (SRC/PREFIX/"layout.csl").read_text()
        specs = {"run_config":(2,"u32"), "wrapper_status":(12,"u32"),
                 "time_words":(6,"u32"), "cumulative_errors":(1,"u32"),
                 "precheck_result":(3,"f32"), "ready_result":(3,"f32"),
                 "done_result":(3,"f32"), "body_status":(4,"u32")}
        for name,(extent,kind) in specs.items():
            self.assertIn(f"var {name} = @zeros([{extent}]{kind});", source)
            self.assertIn(f'@export_symbol({name}_ptr, "{name}");', source)
            self.assertIn(f'@export_name("{name}", [*]{kind}, true);', layout)
        self.assertIn('@export_symbol(start);',source)
        self.assertIn('@export_name("start", fn()void);',layout)

    def test_disjoint_fixed_resources(self):
        source = (SRC/PREFIX/"kernel.csl").read_text()
        layout = (SRC/PREFIX/"layout.csl").read_text()
        part = layout[layout.index('const reduce ='):layout.index('layout {')]
        self.assertEqual([int(x) for x in re.findall(r"@get_local_task_id\((\d+)\)",part)], [8,9,22,23])
        self.assertIn('@get_color(7)',part)
        native_tasks=set(range(10,21))|{24,25,26}
        service_tasks={21,27,28,29,30}
        self.assertFalse({8,9,22,23} & (native_tasks | service_tasks))
        self.assertIn('.input_queues = [1]u16{3}, .output_queues = [1]u16{6}',source)
        self.assertNotIn('"<message_passing>"',source)
        self.assertNotIn('wrapper_phase = INIT',source)

    def test_root_only_hooks_and_single_active_numerical_callsite(self):
        source = (SRC/PREFIX/"kernel.csl").read_text()
        block=source.split('// TIMING-WRAPPER-BEGIN')[1].split('// TIMING-WRAPPER-END')[0]
        self.assertEqual(block.count('spmv_mod.spmv(&x_tx_buf, &y_local_buf);'),1)
        self.assertEqual(block.count('sys_mod.unblock_cmd_stream();'),1)
        self.assertEqual(block.count('timestamp.get_timestamp(&t0);'),1)
        self.assertEqual(block.count('timestamp.get_timestamp(&t1);'),1)
        self.assertIn('if (!IS_ROOT or !active)',block)
        self.assertIn('if (!active or wrapper_phase != BODY or body_status[1] != 1 or body_status[2] != 0)',block)
        self.assertIn('active = false;\n        sys_mod.unblock_cmd_stream();\n        return;',block)
        self.assertNotRegex(block,r'\bnot\s+[A-Za-z_]')

    def test_new_array_memory_floor_160_bytes(self):
        text=(SRC/PREFIX/"kernel.csl").read_text().split('// TIMING-WRAPPER-BEGIN')[1].split('// TIMING-WRAPPER-END')[0]
        arrays=re.findall(r'var (\w+) = @zeros\(\[(\d+)\](u16|u32|f32)\);',text)
        self.assertEqual(sum(int(n)*(2 if kind=='u16' else 4) for _,n,kind in arrays),160)


class ContractModelTests(unittest.TestCase):
    def test_exact_six_call_sequence(self):
        model=EpochModel()
        for epoch,mode in enumerate([0,1,1,1,1,0],1):
            out=model.call(epoch,mode)
            self.assertTrue(out['complete'])
            self.assertEqual(out['body_status'],[1,mode,mode,mode])
            self.assertEqual(out['errors'],0)
            self.assertEqual(out['completed_epochs'],epoch)

    def test_errors_bypass_numerical_body_and_are_sticky(self):
        model=EpochModel()
        result=model.call(1,1,uniform=False)
        self.assertNotIn('native_body',result['events'])
        self.assertGreater(result['errors'],0)
        self.assertGreater(model.call(2,0)['errors'],0)

    def test_ghost_or_missing_callback_cannot_complete_valid_epoch(self):
        for count in (0,2):
            result=EpochModel().call(1,1,callback_count=count)
            self.assertFalse(result['complete'])
            self.assertNotIn('host_unblock',result['events'])

    def test_causal_endpoints_enclose_work_and_gather(self):
        result=EpochModel().call(1,1)
        order=result['events']
        for left,right in [('ready_gather','t0'),('t0','release'),('release','native_init'),
                           ('native_body','native_callback'),('native_callback','done_gather'),
                           ('done_gather','t1'),('t1','ack'),('ack','host_unblock')]:
            self.assertLess(order.index(left),order.index(right))

    def test_ownership_transpose_and_exact_f32_collective_integer_range(self):
        moved=0
        for y in range(8):
            for x in range(8):
                r=x+8*y; target=8*(r%8)+r//8
                self.assertEqual(target,y+8*x)
                if r!=target:moved+=3
        self.assertEqual(moved,168)
        self.assertLess(64*65535,2**24)


if __name__ == '__main__':
    unittest.main()
