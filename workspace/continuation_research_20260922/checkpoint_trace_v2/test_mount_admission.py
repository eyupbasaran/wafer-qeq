"""Adversarial offline tests; no process observation, signal, or network call."""
import hashlib
import json
from pathlib import Path
import stat
from types import SimpleNamespace
import unittest
from unittest import mock
import mount_admission_adapter as a

HERE=Path(__file__).resolve().parent
IMAGE='/home/ubuntu/software/cerebras/sdk/cs_sdk/sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif'


class FakePath:
    def __init__(self,name,data):self.value=name;self.data=data
    def __truediv__(self,name):return FakePath(self.value+'/'+str(name),self.data)
    @property
    def name(self):return self.value.rsplit('/',1)[-1]
    def read_text(self):return self.data[self.value]
    def read_bytes(self):return self.data[self.value]


class MountAdmissionTests(unittest.TestCase):
    def setUp(self):
        self.fields=['S','1','5277']+['0']*19
        self.fields[19]='691426'
        self.data={'/proc/sys/kernel/random/boot_id':'41b13af5-1e8d-451a-95b9-897015cb561b\n',
                   '/proc/5277/status':'Name:\tsquashfuse_ll\nUid:\t1000\t1000\t1000\t1000\n',
                   '/proc/5277/mountinfo':'540 537 0:51 / /var/lib/apptainer/mnt/session/rootfs ro,nosuid,nodev,relatime shared:438 - fuse.squashfuse_ll squashfuse_ll ro,user_id=1000,group_id=1000,allow_other\n'}
        self.scope={'hashlib':hashlib,'os':SimpleNamespace(),'PROC':FakePath('/proc',self.data),'SDK_IMAGE':IMAGE}
        exec(a.FRAGMENT,self.scope)
        self.record=dict(self.scope['PRESERVED_MOUNT_PIN'])
        self.data['/proc/5277/cmdline']=b'\0'.join(s.encode() for s in self.scope['PRESERVED_MOUNT_ARGV'])+b'\0'
        self.reset_stat()
        self.links={'/proc/5277/exe':self.scope['PRESERVED_MOUNT_EXE'],
                    '/proc/5277/fd/3':IMAGE,'/proc/5277/fd/4':IMAGE}
        self.meta=SimpleNamespace(st_mode=stat.S_IFREG|0o444,st_dev=8,st_ino=123,st_size=3456897024)
        self.stats={IMAGE:self.meta,'/proc/5277/fd/3':self.meta,'/proc/5277/fd/4':self.meta}
        self.scope['os'].readlink=lambda path:self.links[path.value]
        self.scope['os'].stat=lambda path,**kw:self.stats[path if isinstance(path,str) else path.value]

    def reset_stat(self):self.data['/proc/5277/stat']='5277 (squashfuse_ll) '+' '.join(self.fields)
    def admitted(self):return self.scope['verified_preserved_sdk_mount'](FakePath('/proc/5277',self.data),self.record)

    def test_exact_observed_mount_passes(self):self.assertTrue(self.admitted())

    def test_each_process_pin_is_required(self):
        for name in self.record:
            with self.subTest(name=name):
                original=self.record[name];self.record[name]=original+1 if isinstance(original,int) else original+'x'
                self.assertFalse(self.admitted());self.record[name]=original

    def test_boot_change_rejected(self):
        self.data['/proc/sys/kernel/random/boot_id']='other';self.assertFalse(self.admitted())

    def test_rw_mount_rejected(self):
        self.data['/proc/5277/cmdline']=self.data['/proc/5277/cmdline'].replace(b',ro,',b',rw,')
        self.assertFalse(self.admitted())

    def test_extra_or_missing_argv_rejected(self):
        raw=self.data['/proc/5277/cmdline']
        for altered in (raw+b'\0',raw[:-1],raw+b'--extra\0',raw.replace(b'/proc/self/fd/3',b'/proc/self/fd/4')):
            self.data['/proc/5277/cmdline']=altered;self.assertFalse(self.admitted())

    def test_executable_path_rejected(self):
        self.links['/proc/5277/exe']+='.other';self.assertFalse(self.admitted())

    def test_read_only_observed_mount_required(self):
        raw=self.data['/proc/5277/mountinfo']
        for altered in ('',raw.replace('rootfs ro,','rootfs rw,'),raw.replace('squashfuse_ll ro,','squashfuse_ll rw,'),
                        raw.replace('fuse.squashfuse_ll','fuse.other'),raw+raw):
            self.data['/proc/5277/mountinfo']=altered;self.assertFalse(self.admitted())

    def test_fd_image_path_rejected(self):
        for fd in ('3','4'):
            key='/proc/5277/fd/'+fd;self.links[key]=IMAGE+' (deleted)'
            self.assertFalse(self.admitted());self.links[key]=IMAGE

    def test_fd_inode_device_size_and_regular_type_required(self):
        for fd in ('3','4'):
            for key,value in [('st_ino',124),('st_dev',9),('st_size',3456897023),('st_mode',stat.S_IFDIR|0o555)]:
                meta=dict(vars(self.meta));meta[key]=value;path='/proc/5277/fd/'+fd
                self.stats[path]=SimpleNamespace(**meta);self.assertFalse(self.admitted());self.stats[path]=self.meta

    def test_image_symlink_or_wrong_size_rejected(self):
        for field,value in [('st_mode',stat.S_IFLNK|0o777),('st_size',1)]:
            meta=dict(vars(self.meta));meta[field]=value;self.stats[IMAGE]=SimpleNamespace(**meta)
            self.assertFalse(self.admitted());self.stats[IMAGE]=self.meta

    def test_pid_reuse_or_reparent_race_rejected(self):
        for index,value in [(0,'Z'),(1,'2'),(2,'1'),(19,'691427')]:
            old=self.fields[index];self.fields[index]=value;self.reset_stat()
            self.assertFalse(self.admitted());self.fields[index]=old;self.reset_stat()

    def test_effective_uid_change_rejected(self):
        self.data['/proc/5277/status']='Uid:\t1000\t0\t1000\t1000\n';self.assertFalse(self.admitted())

    def test_access_uncertainty_fails_closed(self):
        self.scope['os'].stat=mock.Mock(side_effect=PermissionError('denied'))
        with self.assertRaises(PermissionError):self.admitted()

    def test_missing_fd_with_live_process_is_not_skipped(self):
        original=self.scope['os'].readlink
        for fd in ('3','4'):
            def readlink(path,fd=fd):
                if path.value=='/proc/5277/fd/'+fd:raise FileNotFoundError('closed descriptor')
                return original(path)
            self.scope['os'].readlink=readlink
            self.assertFalse(self.admitted())

    def test_disappeared_process_retains_census_skip(self):
        self.scope['os'].readlink=mock.Mock(side_effect=FileNotFoundError('gone'))
        with mock.patch.object(FakePath,'read_text',side_effect=FileNotFoundError('gone')):
            with self.assertRaises(FileNotFoundError):self.admitted()

    def test_closed_source_derivation(self):
        raw=(HERE/'full-compile-v1/host_admission.py').read_bytes();out=a.adapt(raw)
        self.assertEqual(raw.count(b'verified_preserved_sdk_mount'),0)
        self.assertIn(a.FRAGMENT.encode(),out)
        for old,new in reversed(a.edits()):out=out.replace(new.encode(),old.encode(),1)
        self.assertEqual(raw,out)
        with self.assertRaises(ValueError):a.adapt(raw+b'\n')

    def test_evidence_and_original_image_authentication_order(self):
        raw=(HERE/'mount-inspection-v1/result.json').read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(),a.EVIDENCE_SHA)
        evidence=json.loads(raw);self.assertEqual(evidence['remote_writes'],0)
        self.assertEqual(evidence['argv'],self.scope['PRESERVED_MOUNT_ARGV'])
        self.assertTrue(any('rootfs ro,' in row and 'fuse.squashfuse_ll' in row for row in evidence['mountinfo']))
        source=(HERE/'full-compile-v1/remote_compile.py').read_text()
        self.assertLess(source.index('require(sha(IMAGE)'),source.index('monitor.inspect("before"'))

    def test_classify_exception_does_not_extend_owned_groups(self):
        raw=a.adapt((HERE/'full-compile-v1/host_admission.py').read_bytes())
        scope={'__name__':'offline_admission'};exec(compile(raw,'offline','exec'),scope)
        def proc(pid,ppid,comm='python3',uid=1000,pgid=None,start=10):
            return dict(pid=pid,ppid=ppid,comm=comm,uid=uid,pgid=pid if pgid is None else pgid,start_ticks=start)
        rows=[proc(1,0,'systemd',0),proc(99,1),proc(100,99),dict(self.record,verified_preserved_sdk_mount=True)]
        self.assertEqual(scope['classify'](rows,99,(100,10)),[])
        # A new helper or child of the admitted mount remains foreign.
        rows.append(proc(5278,5277,'squashfuse_ll'))
        self.assertEqual([p['pid'] for p in scope['classify'](rows,99,(100,10))],[5278])
        text=raw.decode()
        self.assertIn("owned = {p['pid'] for p in records if p['pgid'] == pgid}",text)
        for forbidden in ('kill(', 'killpg(', 'signal.', 'subprocess.', '.write_', '.open('):
            self.assertNotIn(forbidden,a.FRAGMENT)


if __name__=='__main__':unittest.main(verbosity=2)
