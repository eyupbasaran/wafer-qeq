"""Preserved source tests plus additive candidate-freeze checks; no scientific execution."""
import ast
import unittest
from unittest.mock import patch
import derive
import freeze
import test_source

class Tests(test_source.Tests):
    def test_no_remote_actions_or_candidate_freeze(self):
        # The reviewed original test remains byte-preserved; its pre-generation
        # absence condition becomes an exact frozen-inventory check after generation.
        raw=derive.read(derive.HERE/'derive.py').decode();tree=ast.parse(raw)
        modules={n.names[0].name for n in tree.body if isinstance(n,ast.Import)}
        self.assertFalse(modules&{'subprocess','paramiko','cerebras'})
        for token in ('SdkRuntime','subprocess.run','cslc','ssh.exe'):self.assertNotIn(token,raw)
        target=derive.HERE/'candidate-v1'
        if target.exists():
            report=freeze.candidate_check(target)
            self.assertEqual(report['status'],'PASS_FROZEN_ABI5_SOURCE_CANDIDATE_ONLY')
            self.assertEqual(report['unchanged_sources'],1002)

    def test_reviewed_bytes_and_extended_ABI(self):
        p,op,pilot,source,fragment,review=freeze.reviewed();abi=freeze.abi(op,pilot)
        self.assertEqual(len(abi),19);self.assertEqual(abi['operator_lifecycle'],dict(extent=4,dtype='u4',bytes=16))
        for name,n in [('pilot_input_bits',6),('pilot_status',24),('pilot_vectors',12),('pilot_scalars',12),('pilot_snapshots',9),('pilot_time',6)]:
            self.assertEqual(abi[name]['extent'],n)
        self.assertEqual(freeze.ident(source['kernel.csl'])['sha256'],freeze.KERNEL_SHA)
        self.assertEqual(freeze.ident(fragment),review['files']['solver_math.csl'])

    def test_wrong_review_or_nonexclusive_target_fails_before_derivation(self):
        with patch.object(freeze,'reviewed',side_effect=AssertionError('Must reject before any parent read')):
            with self.assertRaises(ValueError):freeze.generate(derive.HERE/'candidate-v1','0'*64)
            with self.assertRaises(ValueError):freeze.generate(derive.HERE/'candidate-v2',freeze.REVIEW_SHA)
        raw=derive.read(derive.HERE/'freeze.py').decode()
        for token in ('subprocess','SdkRuntime','cslc','ssh.exe','rmtree','unlink('):self.assertNotIn(token,raw)

if __name__=='__main__':unittest.main(verbosity=2)
