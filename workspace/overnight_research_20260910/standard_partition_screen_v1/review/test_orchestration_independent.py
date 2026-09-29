"""Mocked own-process/resource/custody tests; no SSH, partition or SDK calls."""
import ast
import hashlib
import importlib.util
import io
import itertools
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("partition_remote_review", ROOT/"remote_runner.py")
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)


class Process:
    pid = 700
    def __init__(self, initial=None):
        self.rc = initial
        self.wait_calls = []
    def poll(self):
        return self.rc
    def wait(self, timeout=None):
        self.wait_calls.append(timeout)
        if self.rc is None:
            self.rc = 0
        return self.rc


class CommandTests(unittest.TestCase):
    def run_command(self, proc=None, rss=None, output_size=0, clock=None):
        proc = proc or Process()
        created = []
        records = []
        killed = []
        remaining = {"pids": [proc.pid]}
        def measure(pgid):
            self.assertEqual(pgid, proc.pid)
            if isinstance(rss, BaseException):
                raise rss
            if callable(rss):
                return rss(remaining)
            return (rss or 0, remaining["pids"] if proc.poll() is None else [])
        def killpg(pgid, signal):
            self.assertEqual(pgid, proc.pid)
            killed.append((pgid, signal))
            remaining["pids"] = []
            if proc.rc is None:
                proc.rc = -int(signal)
        def popen(*args, **kwargs):
            created.append((args, kwargs))
            return proc
        with tempfile.TemporaryDirectory(dir=ROOT/"review") as directory:
            root = Path(directory); (root/"logs").mkdir()
            with patch.object(runner, "ROOT", root), patch.object(runner, "DEADLINE", 10**12), \
                 patch.object(runner.subprocess, "Popen", side_effect=popen), \
                 patch.object(runner, "group_rss", side_effect=measure), \
                 patch.object(runner, "output_bytes", return_value=output_size), \
                 patch.object(runner.os, "killpg", side_effect=killpg, create=True), \
                 patch.object(runner.signal, "SIGKILL", 9, create=True), \
                 patch.object(runner, "write", side_effect=lambda name, result: records.append((name, dict(result)))):
                if clock is None:
                    result = runner.command("case", ["fixed-helper", "fixed-case"], 120)
                else:
                    with patch.object(runner.time, "monotonic", side_effect=clock):
                        result = runner.command("case", ["fixed-helper", "fixed-case"], 120)
        return result, created, killed, records

    def test_normal_no_retry(self):
        result, created, killed, records = self.run_command()
        self.assertEqual(result["status"], "PASS_PROCESS")
        self.assertEqual(len(created), 1)
        self.assertTrue(created[0][1]["start_new_session"])
        self.assertEqual(len(records), 1)
        self.assertFalse(killed)

    def test_memory_limit_kills_owned_group(self):
        result, created, killed, records = self.run_command(rss=runner.CAP+1)
        self.assertTrue(result["memory_limit"])
        self.assertNotEqual(result["status"], "PASS_PROCESS")
        self.assertTrue(killed)
        self.assertEqual(len(created), 1)

    def test_output_limit_kills_owned_group(self):
        result, _, killed, _ = self.run_command(output_size=runner.CAP+1)
        self.assertTrue(result["output_limit"])
        self.assertTrue(killed)

    def test_monitor_error_after_leader_exit_still_terminates_group(self):
        result, _, killed, _ = self.run_command(proc=Process(initial=0), rss=RuntimeError("census failure"))
        self.assertIsNotNone(result["monitor_error"])
        self.assertTrue(killed, "A failed monitor must not trust leader exit to imply group exit")
        self.assertNotEqual(result["status"], "PASS_PROCESS")

    def test_leader_exit_with_descendant_cannot_pass(self):
        result, _, killed, _ = self.run_command(rss=lambda state: (4096, state["pids"]))
        self.assertTrue(killed, "A live owned group after leader completion needs cleanup")
        self.assertNotEqual(result["status"], "PASS_PROCESS")

    def test_deadline_starts_nothing(self):
        records = []
        with patch.object(runner, "DEADLINE", 1), patch.object(runner.subprocess, "Popen") as popen, \
             patch.object(runner, "write", side_effect=lambda name, result: records.append((name, result))):
            result = runner.command("late", ["must-not-run"], 120)
        self.assertEqual(result["status"], "NOT_STARTED_DEADLINE")
        popen.assert_not_called()
        self.assertEqual(len(records), 1)

    def test_timeout_is_failure_and_kills_owned_group(self):
        ticks = iter(itertools.chain([0, 121], itertools.count(122)))
        result, _, killed, _ = self.run_command(clock=lambda: next(ticks))
        self.assertTrue(result["timeout"])
        self.assertTrue(killed)
        self.assertNotEqual(result["status"], "PASS_PROCESS")

    def test_term_ignored_escalates_to_kill(self):
        proc = Process(); killed = []
        def kill(pgid, sig):
            killed.append(int(sig))
            if sig == 9:
                proc.rc = -9
        clock = itertools.count(0, 11)
        with patch.object(runner.signal, "SIGKILL", 9, create=True), \
             patch.object(runner.os, "killpg", side_effect=kill, create=True), \
             patch.object(runner, "group_rss", side_effect=lambda pgid: (0, [] if proc.rc is not None else [proc.pid])), \
             patch.object(runner.time, "monotonic", side_effect=lambda: next(clock)), \
             patch.object(runner.time, "sleep"):
            runner.terminate_owned_group(proc)
        self.assertEqual(killed, [15, 9])

    def test_persistent_census_error_cannot_skip_sigkill(self):
        proc = Process(initial=0); killed = []
        clock = itertools.count(0, 11)
        with patch.object(runner.signal, "SIGKILL", 9, create=True), \
             patch.object(runner.os, "killpg", side_effect=lambda pgid, sig: killed.append(int(sig)), create=True), \
             patch.object(runner, "group_rss", side_effect=RuntimeError("persistent census failure")), \
             patch.object(runner.time, "monotonic", side_effect=lambda: next(clock)), \
             patch.object(runner.time, "sleep"):
            with self.assertRaises(RuntimeError):
                runner.terminate_owned_group(proc)
        self.assertEqual(killed, [15, 9])

    def test_outer_term_unwinds_active_command_cleanup(self):
        class Interrupted(Process):
            def wait(self, timeout=None):
                runner.request_termination(15, None)
        result, created, killed, _ = self.run_command(proc=Interrupted())
        self.assertEqual(len(created), 1)
        self.assertTrue(killed)
        self.assertIn("Outer watchdog", result["monitor_error"])
        self.assertNotEqual(result["status"], "PASS_PROCESS")


class RssTests(unittest.TestCase):
    def test_linux_stat_field_mapping_with_spaces_and_parentheses(self):
        class Entry:
            def __init__(self, pid, pgid, pages):
                self.name = str(pid); self.pgid = pgid; self.pages = pages
            def __truediv__(self, name):
                self_name = self.name; pgid = self.pgid; pages = self.pages
                class Stat:
                    def read_text(self):
                        tail = ["0"]*22; tail[0] = "S"; tail[1] = "42"; tail[2] = str(pgid); tail[21] = str(pages)
                        return self_name+" (cmd name (nested)) "+" ".join(tail)
                return Stat()
        class Proc:
            def iterdir(self):
                return [Entry(700,700,3),Entry(701,700,4),Entry(900,999,50)]
        with patch.object(runner, "Path", return_value=Proc()), patch.object(runner.os, "sysconf", return_value=4096, create=True):
            rss, pids = runner.group_rss(700)
        self.assertEqual(rss, 7*4096)
        self.assertEqual(pids, [700,701])


class StaticAndWheelTests(unittest.TestCase):
    def test_exact_dependency_archive_without_import(self):
        manifest = json.loads((ROOT/"dependencies-v1/software-manifest.json").read_text())
        self.assertEqual(len(manifest["files"]), 8)
        self.assertEqual(hashlib.sha256((ROOT/"dependencies-v1/software-manifest.json").read_bytes()).hexdigest(),
                         "38afeaed41a7885a78075773c289543fc7c39b5348290afab0f16464cbbba983")
        with tempfile.TemporaryDirectory(dir=ROOT/"review") as directory:
            root = Path(directory)
            (root/"software-manifest.json").write_text(json.dumps(manifest))
            raw = (ROOT/"dependencies-v1"/manifest["wheel"]["filename"]).read_bytes()
            (root/manifest["wheel"]["filename"]).write_bytes(raw)
            with patch.object(runner, "ROOT", root):
                runner.extract_dependency()
            actual = {p.relative_to(root/"deps").as_posix() for p in (root/"deps").rglob("*") if p.is_file()}
            self.assertEqual(actual, set(manifest["files"]))
            self.assertTrue((root/"dependency-inventory.json").is_file())

    def test_source_scope_and_declared_call_ledger(self):
        source = (ROOT/"remote_runner.py").read_text()
        self.assertIn("base+['--tiny-qualification'", source)
        self.assertIn("'tiny-output'],30)", source)
        self.assertIn("assert len(cases)==6", source)
        self.assertIn("'case-output'/name],120)", source)
        self.assertIn("source_case_wall_seconds']+120>900", source)
        case = (ROOT/"partition_case.py").read_text()
        self.assertEqual(case.count("pm.part_graph("), 1)
        self.assertIn("(CASES[0],CASES[2],CASES[4])", case)
        self.assertNotIn("SdkRuntime", case)
        self.assertNotIn("cslc", case)
        self.assertNotIn("subprocess", case)

    def test_launcher_single_transport_and_safe_return_inventory(self):
        source = (ROOT/"launch_partition.py").read_text()
        tree = ast.parse(source)
        calls = [node for node in ast.walk(tree) if isinstance(node, ast.Call)]
        popen = [node for node in calls if isinstance(node.func, ast.Attribute) and node.func.attr == "Popen"]
        self.assertEqual(len(popen), 1)
        self.assertIn("ConnectionAttempts=1", source)
        self.assertIn("p.kill();p.wait();status['timeout']=True", source)
        self.assertIn("m.isfile() and not p.is_absolute() and '..' not in p.parts", source)
        self.assertIn("assert seen==set(manifest)|{'retrieval_manifest.json'}", source)
        self.assertIn("assert manifest[m.name]==dict(bytes=len(data),sha256=digest(data))", source)
        self.assertNotIn("shell=True", source)

    def test_constructed_bootstrap_and_failed_transport_no_retry(self):
        spec = importlib.util.spec_from_file_location("partition_launcher_review", ROOT/"launch_partition.py")
        launcher = importlib.util.module_from_spec(spec); spec.loader.exec_module(launcher)
        calls = []
        class Failed:
            returncode = 255
            def wait(self, timeout=None):
                return self.returncode
        with tempfile.TemporaryDirectory(dir=ROOT/"review") as directory:
            here = Path(directory); (here/"package-v1").mkdir()
            raw = b"offline mocked package: no execution"
            (here/"package-v1/package.tar.gz").write_bytes(raw)
            (here/"package-v1/identity.json").write_text(json.dumps({"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}))
            with patch.object(launcher, "HERE", here), patch.object(launcher, "DEADLINE", 10**12), \
                 patch.object(launcher.subprocess, "Popen", side_effect=lambda *a, **k: (calls.append((a,k)), Failed())[1]):
                with self.assertRaisesRegex(AssertionError, "SSH/bootstrap failed"):
                    launcher.launch()
                with self.assertRaises(FileExistsError):
                    launcher.launch()
            self.assertEqual(len(calls), 1)
            intent = json.loads((here/"launch-v1/intent.json").read_text())
            status = json.loads((here/"launch-v1/status.json").read_text())
            self.assertEqual(status["returncode"], 255)
            self.assertFalse(intent["retry"])
            import shlex
            command = shlex.split(intent["command"][-1])
            self.assertEqual(command[:4], ["python3", "-B", "-u", "-c"])
            bootstrap = command[4]
            ast.parse(bootstrap)
            self.assertIn("timeout=960", bootstrap)
            self.assertIn("signal.alarm(90)", bootstrap)
            self.assertIn("root.exists()", bootstrap)
            self.assertIn("with p.open('xb')", bootstrap)


class MainLedgerTests(unittest.TestCase):
    def simulate(self, fail_case=None, wall_seconds=10):
        commands = []
        with tempfile.TemporaryDirectory(dir=ROOT/"review") as directory:
            root = Path(directory)/"qeq-standard-partition-screen-20260910-v1";root.mkdir()
            (root/"package_manifest.json").write_text(json.dumps({"files": {}}))
            cases = [{"case_id": f"case_{i}"} for i in range(6)]
            (root/"graph-manifest.json").write_text(json.dumps({"cases": cases}))
            def fixed_command(label, args, limit):
                commands.append((label, list(args), limit))
                destination = Path(args[-1]); destination.mkdir(parents=True)
                if label == "tiny-qualification":
                    answer = {"status": "PASS_TINY_QUALIFICATION"}
                    seconds = 1
                else:
                    answer = {"status": "CARDINALITY_INELIGIBLE" if label == "case_1" else "PASS_PARTITION_CASE",
                              "objective_match": True}
                    seconds = wall_seconds
                (destination/"result.json").write_text(json.dumps(answer))
                return {"status": "FAIL_PROCESS" if label == fail_case else "PASS_PROCESS", "wall_seconds": seconds}
            def digest(path):
                if path == runner.IMAGE:
                    return "4700f1f4544e0e30b7751840394c517b18ceaf6f35847790ac0bf46f0bfa6b6a"
                if path == runner.SDK/"cs_python":
                    return "62ae6c68371b453c45b0913bb68c820f8dd4662255c12d15d6d82237da5551c6"
                raise AssertionError("Unexpected hash input")
            def path(value):
                if value == "/proc/meminfo":
                    return SimpleNamespace(read_text=lambda: "MemTotal: 16777216 kB\nMemAvailable: 8388608 kB\n")
                return Path(value)
            with patch.object(runner, "ROOT", root), patch.object(runner, "DEADLINE", 10**12), \
                 patch.object(runner, "sha", side_effect=digest), patch.object(runner, "Path", side_effect=path), \
                 patch.object(runner.shutil, "disk_usage", return_value=SimpleNamespace(free=8*1024**3)), \
                 patch.object(runner, "extract_dependency"), patch.object(runner, "command", side_effect=fixed_command), \
                 patch.dict(runner.os.environ):
                runner.main()
            result = json.loads((root/"operation.json").read_text())
        return commands, result

    def test_exact_six_case_calls_and_limits(self):
        commands, result = self.simulate()
        self.assertEqual(result["status"], "PASS_FIXED_PARTITION_SCREEN")
        self.assertEqual(len(commands), 7)
        self.assertEqual([call[2] for call in commands], [30]+[120]*6)
        self.assertEqual(result["source_cases_started"], 6)
        self.assertEqual(result["source_case_wall_seconds"], 60)
        self.assertEqual(result["local_solver_budget_remaining_seconds"], 840)

    def test_failure_stops_further_cases_and_charges_elapsed(self):
        commands, result = self.simulate(fail_case="case_2", wall_seconds=20)
        self.assertEqual(result["status"], "FAIL_SOURCE_CASE")
        self.assertEqual(len(commands), 4)
        self.assertEqual(result["source_cases_started"], 3)
        self.assertEqual(result["source_case_wall_seconds"], 60)

    def test_shared_ledger_guard(self):
        # Deliberately exaggerated mocked elapsed values test only the ledger.
        commands, result = self.simulate(wall_seconds=300)
        self.assertEqual(result["status"], "STOPPED_SHARED_SOURCE_CASE_BUDGET")
        self.assertEqual(len(commands), 4)
        self.assertEqual(result["source_case_wall_seconds"], 900)
        self.assertEqual(result["local_solver_budget_remaining_seconds"], 0)


class OuterBootstrapTests(unittest.TestCase):
    def run_guard(self, waits):
        import subprocess
        source = (ROOT/"launch_partition.py").read_text()
        tree = ast.parse(source)
        joined = next(node.value for node in ast.walk(tree)
                      if isinstance(node, ast.Assign)
                      and any(isinstance(t, ast.Name) and t.id == "code" for t in node.targets))
        # Evaluate the actual launcher f-string with inert values; no launch call.
        expr = ast.Expression(joined)
        code = eval(compile(expr, "<actual-bootstrap-template>", "eval"),
                    {"raw": b"test", "digest": lambda b: "0"*64,
                     "REMOTE": "/not-used", "DEADLINE": 10**12})
        parsed = ast.parse(code)
        begin = next(i for i,n in enumerate(parsed.body)
                     if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=="runner_status" for t in n.targets))
        end = next(i for i,n in enumerate(parsed.body[begin:],begin)
                   if isinstance(n,ast.Expr) and isinstance(n.value,ast.Call)
                   and isinstance(n.value.func,ast.Name) and n.value.func.id=="print")
        segment = ast.Module(body=parsed.body[begin:end], type_ignores=[])
        events=[]; outcomes=iter(waits)
        class Child:
            pid=711; returncode=None
            def wait(self, timeout=None):
                events.append(("wait",timeout))
                outcome=next(outcomes)
                if outcome=="timeout":raise subprocess.TimeoutExpired("mock-runner",timeout)
                self.returncode=outcome
                return outcome
        child=Child()
        def popen(*args,**kwargs):
            events.append(("popen",args,kwargs));return child
        with tempfile.TemporaryDirectory(dir=ROOT/"review") as directory:
            root=Path(directory)
            namespace={"root":root,"json":json,
                       "subprocess":SimpleNamespace(Popen=popen,TimeoutExpired=subprocess.TimeoutExpired),
                       "os":SimpleNamespace(killpg=lambda pid,sig:events.append(("signal",pid,sig))),
                       "signal":SimpleNamespace(SIGTERM=15,SIGKILL=9)}
            exec(compile(segment,"<actual-bootstrap-runner-guard>","exec"),namespace)
            record=json.loads((root/"bootstrap-runner-status.json").read_text())
        return events,record

    def test_normal_nonzero_runner_still_has_receipt(self):
        events,record=self.run_guard([2])
        self.assertEqual(record,{"outer_timeout":False,"forced_kill":False,"returncode":2})
        self.assertEqual(sum(e[0]=="popen" for e in events),1)
        self.assertTrue(events[0][2]["start_new_session"])

    def test_timeout_term_allows_cleanup_grace_and_receipt(self):
        events,record=self.run_guard(["timeout",2])
        self.assertEqual([e for e in events if e[0]=="wait"],[("wait",960),("wait",30)])
        self.assertEqual([e for e in events if e[0]=="signal"],[("signal",711,15)])
        self.assertTrue(record["outer_timeout"])
        self.assertFalse(record["forced_kill"])

    def test_term_unresponsive_forced_kill_is_explicit(self):
        events,record=self.run_guard(["timeout","timeout",-9])
        self.assertEqual([e for e in events if e[0]=="wait"],[("wait",960),("wait",30),("wait",10)])
        self.assertEqual([e for e in events if e[0]=="signal"],[("signal",711,15),("signal",711,9)])
        self.assertTrue(record["forced_kill"])
        self.assertEqual(record["returncode"],-9)


if __name__ == "__main__":
    unittest.main()
