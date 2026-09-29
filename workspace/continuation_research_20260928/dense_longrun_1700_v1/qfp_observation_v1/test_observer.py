"""Synthetic local snapshots/parser tests; never execute remote main or transport."""
import ast
import hashlib
import importlib.util
import os
from pathlib import Path
import re
import socket
import stat
import subprocess
import tempfile
import types
import unittest
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('qfp_observer_test',HERE/'observer.py')
o=importlib.util.module_from_spec(spec);spec.loader.exec_module(o)


class Observer(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(prefix='qfp-synthetic-');self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        proxy=types.SimpleNamespace(O_RDONLY=os.O_RDONLY,O_NOFOLLOW=getattr(os,'O_NOFOLLOW',0),
            open=os.open,fdopen=os.fdopen,fstat=os.fstat)
        self.space=dict(root=self.root,Path=Path,hashlib=hashlib,re=re,stat=stat,os=proxy,PREFIX=262144,TAIL=65536)
        selected=[n for n in ast.parse(o.REMOTE).body if isinstance(n,ast.FunctionDef)]
        exec(compile(ast.Module(body=selected,type_ignores=[]),'qfp-synthetic-selected-functions','exec'),self.space)
        # Windows temp files have a different owner. Only this test double drops
        # the Linux uid check; remote source always requires uid1000.
        self.space['regular']=lambda s:stat.S_ISREG(s.st_mode) and s.st_nlink==1

    def params(self):
        owners={name:dict(pid=100+i,pgid=100+i,start_ticks=200+i,
            role=('detached-bootstrap','runtime-supervisor','runtime')[i]) for i,name in enumerate(o.OWNER_PATHS)}
        for name in o.OWNER_PATHS[:2]:owners[name]['sid']=owners[name]['pid']
        return dict(job='qeq-denseabi27-synthetic',namespace='/home/ubuntu/qeq-denseabi27-synthetic',
            boot_id='00000000-0000-0000-0000-000000000000',manifest_sha256='a'*64,owners=owners)

    def put(self,name,raw):
        path=self.root/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(raw);return path

    def test_renderer_only_and_exact_identity_parameters(self):
        code=o.render(**self.params());ast.parse(code)
        for token in ('subprocess','killpg','kill(','exec(','importlib','open(\'x\'','open(\'w\''):
            self.assertNotIn(token,code)
        self.assertIn("'per_H_wall_timestamps_proven'",repr({'per_H_wall_timestamps_proven':False}))
        for key,value in (('namespace','/tmp/bad'),('manifest_sha256','bad'),('boot_id','bad')):
            args=self.params();args[key]=value
            with self.assertRaises(ValueError):o.render(**args)
        args=self.params();args['owners'][o.OWNER_PATHS[0]]['pid']=True
        with self.assertRaises(ValueError):o.render(**args)

    def test_complete_prefixed_records_and_no_partial_inference(self):
        raw=b'noise\n[0,0] QFP R 2 16\nQFP R 3 16\nQFP R 9 1'
        out=self.space['records'](raw,0,False)
        self.assertEqual([(x['event'],x['value']) for x in out],[(2,16),(3,16)])
        self.assertEqual(out[0]['byte_offset'],6)
        self.assertEqual(out[0]['line_sha256'],hashlib.sha256(b'[0,0] QFP R 2 16').hexdigest())
        self.assertEqual(self.space['records'](b'QFP R 2 65536\nQFP R 0 1\nQFP R 2 1 trailing\n',0,False),[])

    def test_tail_first_fragment_discarded(self):
        out=self.space['records'](b'partial QFP R 2 4\nQFP R 3 4\n',100,True)
        self.assertEqual(len(out),1);self.assertEqual(out[0]['event'],3)

    def test_missing_small_and_gapped_log_snapshots(self):
        snapshot=self.space['snapshot']
        self.assertFalse(snapshot('logs/runtime.stdout')['present'])
        raw=b'QFP R 1 27\n';self.put('logs/runtime.stdout',raw)
        result=snapshot('logs/runtime.stdout')
        self.assertEqual(result['prefix_sha256'],hashlib.sha256(raw).hexdigest())
        self.assertEqual(result['tail_bytes'],0);self.assertFalse(result['complete_final_log'])
        raw=b'QFP R 1 27\n'+b'x'*(400*1024)+b'\nQFP R 2 18\n'
        self.put('logs/runtime.stdout',raw);result=snapshot('logs/runtime.stdout')
        self.assertEqual(result['prefix_bytes'],262144);self.assertEqual(result['tail_bytes'],65536)
        self.assertEqual([(x['event'],x['value']) for x in result['qfp']],[(1,27),(2,18)])
        self.assertGreater(result['uncaptured_middle_bytes'],0)

    def test_partial_marker_across_region_boundary_not_invented(self):
        raw=b'x'*(262144-6)+b'QFP R 2 8\nQFP R 3 8\n'
        self.put('sim.log',raw);result=self.space['snapshot']('sim.log')
        self.assertEqual([(x['event'],x['value']) for x in result['qfp']],[(3,8)])

    def test_append_after_read_is_reported_not_atomic(self):
        path=self.put('sim.log',b'QFP R 2 2\n');calls=[];real=os.fstat
        def growing(fd):
            calls.append(1)
            if len(calls)==2:
                with path.open('ab') as f:f.write(b'QFP R 3 2\n')
            return real(fd)
        self.space['os'].fstat=growing
        result=self.space['snapshot']('sim.log')
        self.assertGreater(result['bytes_after_read'],result['observed_bytes'])
        self.assertEqual(len(result['qfp']),1);self.assertFalse(result['atomic_snapshot'])

    def test_shrink_during_read_fails_closed(self):
        path=self.put('sim.log',b'QFP R 2 2\n');calls=[];real=os.fstat
        def shrinking(fd):
            calls.append(1)
            if len(calls)==2:path.write_bytes(b'')
            return real(fd)
        self.space['os'].fstat=shrinking
        with self.assertRaisesRegex(ValueError,'growing log identity'):self.space['snapshot']('sim.log')


if __name__=='__main__':
    with patch.object(socket,'socket',side_effect=AssertionError('No network')), \
         patch.object(subprocess,'Popen',side_effect=AssertionError('No process')):
        unittest.main()
