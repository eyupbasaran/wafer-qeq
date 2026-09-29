"""Offline runtime-control/stream tests; never import SDK or contact VM."""
import ast
import contextlib
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock
import runtime_builder as b


def need(ok,label):
    if not ok:raise ValueError(label)


class RuntimeControlTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files=b.outputs('1'*64,'2'*64,'3'*64)

    def tail(self,path):
        scope={'Path':Path,'require':need}
        exec(b.STREAM_HELPER,scope)
        return scope['TraceMarkerTail'](path)

    def test_generated_python_compiles(self):
        for name,raw in self.files.items():compile(raw,name,'exec')

    def test_driver_schema_only(self):
        parent=(b.PARENT/'probe_driver.py').read_bytes()
        self.assertEqual(b.driver_source().replace(b.SCHEMA.encode(),b'qeq-checkpoint-restart-probe-source-v1'),parent)

    def test_closed_candidate_pin(self):
        raw=(b.BASE/'candidate-full-v1/manifest.json').read_bytes()
        self.assertEqual(b.ident(raw)['sha256'],b.CANDIDATE_SHA)
        meta=json.loads(raw)
        self.assertEqual(meta['schema'],b.SCHEMA)
        remote=self.files['remote_once.py'].decode()
        self.assertIn(b.CANDIDATE_SHA,remote)
        self.assertIn(b.ident(b.driver_source())['sha256'],remote)
        self.assertIn(b.ident(self.files['process_support.py'])['sha256'],remote)

    def test_caps_and_namespace(self):
        remote=self.files['remote_once.py'].decode();launch=self.files['launch_once.py'].decode()
        self.assertIn('runtime_seconds=3600,runner_seconds=3780,outer_seconds=3840',remote)
        self.assertIn('transport_seconds=4200',remote)
        self.assertIn('deadline_epoch=time.time()+4500',launch)
        self.assertIn('time.time()+3900<deadline_epoch',launch)
        self.assertIn("'child.wait(timeout=3840)'",launch)
        for raw in self.files.values():
            self.assertNotIn(b'qeq-checkpoint-probe-20260922-runtime-v1',raw)
            self.assertNotIn(b'qeq-checkpoint-trace-20260922-runtime-v1',raw)
        self.assertIn('/home/ubuntu/qeq-checkpoint-trace2-20260922-runtime-v1',remote)

    def test_one_session_no_retry_coreoff(self):
        remote=self.files['remote_once.py'].decode();support=self.files['process_support.py'].decode()
        self.assertEqual(remote.count("support.command('runtime'"),1)
        self.assertEqual(support.count('subprocess.Popen('),1)
        self.assertIn('resource.setrlimit(resource.RLIMIT_CORE, (0, 0))',remote)
        self.assertIn('d2h_calls=5',remote)
        self.assertIn('automatic_retry=False',remote)
        self.assertIn('hostlog_limit_bytes=8*1024*1024',remote)
        self.assertIn('known_terminated',support)

    def test_stream_newlines_only_and_no_duplicates(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'sim.log';path.write_bytes(b'@1 QTR R 1')
            tail=self.tail(path);out=io.StringIO()
            with contextlib.redirect_stdout(out):
                tail.drain();self.assertEqual(out.getvalue(),'')
                with path.open('ab') as f:f.write(b' 0\nordinary log\n@2 QTR R 2 100\n')
                tail.drain();tail.drain()
            self.assertEqual(out.getvalue(),'TRACE_MARKER @1 QTR R 1 0\nTRACE_MARKER @2 QTR R 2 100\n')
            self.assertEqual(tail.markers,2)

    def test_stream_chunk_bound_backfill(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'sim.log';data=b'@1 QTR R 1 0\n@2 QTR R 2 100\n';path.write_bytes(data)
            tail=self.tail(path);tail.MAX_READ=5;out=io.StringIO()
            with contextlib.redirect_stdout(out):
                for _ in range(20):tail.drain()
            self.assertEqual(tail.offset,len(data));self.assertEqual(tail.markers,2)
            self.assertEqual(out.getvalue().count('TRACE_MARKER'),2)

    def test_stream_truncation_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'sim.log';path.write_bytes(b'ordinary line\n')
            tail=self.tail(path);tail.drain();path.write_bytes(b'x')
            with self.assertRaisesRegex(ValueError,'append-only'):tail.drain()

    def test_stream_identity_change_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'sim.log';path.write_bytes(b'x\n');tail=self.tail(path);tail.drain()
            tail.identity=(-1,-1)
            with self.assertRaisesRegex(ValueError,'identity'):tail.drain()

    def test_stream_line_and_log_limits(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'sim.log';path.write_bytes(b'x'*2049)
            with self.assertRaisesRegex(ValueError,'partial'):self.tail(path).drain()
            path.write_bytes(b'x'*(1024*1024+1))
            with self.assertRaisesRegex(ValueError,'Bounded append-only'):self.tail(path).drain()

    def test_stream_marker_limit(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'sim.log';path.write_bytes(b'@1 QTR R 1 0\n'*401)
            tail=self.tail(path)
            with contextlib.redirect_stdout(io.StringIO()):
                with self.assertRaisesRegex(ValueError,'marker count'):tail.drain()
            self.assertEqual(tail.markers,400)

    def test_support_final_drain_is_bounded(self):
        support=self.files['process_support.py'].decode()
        self.assertIn('for _ in range(16):',support)
        self.assertIn('record[\'trace_marker_stream\'] = marker_tail.summary()',support)
        self.assertIn("'hostlog_limit_exceeded'",support)

    def test_failed_runtime_still_acknowledged_and_parsed(self):
        path=b.BASE/'runtime_pipeline.py'
        spec=importlib.util.spec_from_file_location('trace_pipeline_offline_test',path)
        mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);(root/'runtime-v1').mkdir()
            (root/'runtime-v1/result.json').write_text(json.dumps(dict(status='PASS_COMPLETE_RETRIEVAL',
                receipt_sha256='a'*64,operation=dict(status='FAIL_RUNTIME_COMMAND',timeout=True))))
            launcher=mock.Mock();launcher.prior.return_value=None;launcher.launch.return_value=0
            ack=mock.Mock();ack.acknowledge.return_value=0
            evidence=dict(status='PASS_LOG_EVIDENCE_ONLY',classification='PARTIAL_PROGRESS_OBSERVED',marker_count=3)
            with mock.patch.object(mod,'CONTROL',root),mock.patch.object(mod,'module',side_effect=[launcher,ack]),\
                 mock.patch.object(mod,'stage',side_effect=lambda name,fn:fn()),\
                 mock.patch.object(mod,'parse_retained',return_value=evidence) as parsed,\
                 contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(mod.main(),0)
            parsed.assert_called_once();ack.acknowledge.assert_called_once_with('a'*64)
            saved=json.loads((root/'pipeline-result.json').read_text())
            self.assertEqual(saved['operation']['status'],'FAIL_RUNTIME_COMMAND')
            self.assertFalse(saved['numerical_correctness_proven']);self.assertFalse(saved['deadlock_proven'])

    def test_incomplete_retrieval_does_not_ack_or_parse(self):
        spec=importlib.util.spec_from_file_location('trace_pipeline_incomplete_test',b.BASE/'runtime_pipeline.py')
        mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);(root/'runtime-v1').mkdir()
            (root/'runtime-v1/result.json').write_text(json.dumps(dict(status='FAIL_TRANSPORT')))
            launcher=mock.Mock();launcher.prior.return_value=None;launcher.launch.return_value=2
            with mock.patch.object(mod,'CONTROL',root),mock.patch.object(mod,'module',return_value=launcher) as modules,\
                 mock.patch.object(mod,'stage',side_effect=lambda name,fn:fn()),\
                 mock.patch.object(mod,'parse_retained') as parsed,contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(mod.main(),2)
            self.assertEqual(modules.call_count,1);parsed.assert_not_called()


if __name__=='__main__':unittest.main(verbosity=2)
