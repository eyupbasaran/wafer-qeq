"""Source-bound in-flight resource census; no native transport simulation."""
import re,unittest
import prepare as p
def function(s,name):
    return re.search(r'fn '+name+r'\(length: u16\) void \{(.*?)\n\}',s,re.S).group(1)
def ut(s,name):return int(re.search(r'const '+name+r' = @get_ut_id\((\d+)\);',s).group(1))
def census(s):
    tx=ut(s,'exchange_out_ut');answer={}
    for direction in ('west','east','north','south'):
        body=function(s,'recv_'+direction)
        selected=re.findall(r'\.ut_id = (\w+)',body)
        if selected:
            if selected!=['exchange_in_ut','exchange_in_ut']:raise ValueError('Mismatched receive descriptor/instruction UT')
            rx=ut(s,'exchange_in_ut')
        else:rx=int(re.search(r'const iq_recv_'+direction+r' = @get_input_queue\((\d+)\)',s).group(1))
        answer[direction]=(tx,rx)
    return answer
class Source(unittest.TestCase):
    def test_exact_reversal_and_only_kernel_change(self):
        m,ss,_=p.derive();self.assertEqual(len(ss),16)
        for n,new in ss.items():
            old=(p.PARENT/'source'/n).read_bytes()
            if n=='kernel.csl':self.assertEqual(new.replace(p.NEWDECL,p.DECL).replace(p.NEWLOAD,p.LOAD).replace(p.NEWMOV,p.MOV),old)
            else:self.assertEqual(new,old)
        self.assertEqual(p.ident((p.PARENT/'metadata.npz').read_bytes()),m['metadata_archive'])
        self.assertEqual(p.ident((p.PARENT/'initializer-manifest.json').read_bytes()),m['initializer_manifest'])
    def test_old_collision_and_all_four_new_receive_directions(self):
        old=(p.PARENT/'source/kernel.csl').read_text();new=p.correct(old.encode()).decode()
        self.assertEqual(census(old)['west'],(2,2))
        self.assertEqual(census(new),{k:(2,4) for k in ('west','east','north','south')})
        for a,b in census(new).values():self.assertNotEqual(a,b)
        # Both horizontal and vertical stages may run one TX and one RX at once.
        for sends,receives in [(('east','west'),('west','east')),(('south','north'),('north','south'))]:
            for send in sends:
                body=function(new,'send_'+send)
                self.assertEqual(body.count('.ut_id = exchange_out_ut'),2)
                for recv in receives:self.assertNotEqual(ut(new,'exchange_out_ut'),census(new)[recv][1])
    def test_no_missing_or_inconsistent_override(self):
        old=(p.PARENT/'source/kernel.csl').read_bytes();new=p.correct(old)
        for value in [new,new.replace(p.NEWLOAD,p.LOAD,1)]:
            with self.assertRaises(ValueError):p.correct(value)
        with self.assertRaises(ValueError):census(new.decode().replace('.ut_id = exchange_in_ut','.ut_id = exchange_out_ut',1))
    def test_disjoint_reduction_resources_and_retirement_guards_unchanged(self):
        _,ss,_=p.derive();s=ss['kernel.csl'].decode()
        self.assertIn('.input_queues = [1]u16{3}, .output_queues = [1]u16{6}',s)
        self.assertTrue({2,4}.isdisjoint({3,6}))
        self.assertIn('!send_retired or !recv_retired or send_in_flight or recv_in_flight',s)
        self.assertIn('if (send_retired and recv_retired) { stage_pending = true; @activate(STAGE_TASK); }',s)
        self.assertIn('if (!census_ok() or busy or send_in_flight or recv_in_flight)',s)
        self.assertIn('sys_mod.unblock_cmd_stream(); return;',s)
        self.assertIn('if (active or busy or send_in_flight or recv_in_flight)',s)
    def test_retained_memcpy_default_resources_exclude_RX4(self):
        root=p.HERE.parents[2]/'halo_transport_prototype_20260909/v1/resource-inspection-v1'
        # Primary retained library text supports queue0 data/queue1 command;
        # this is source evidence, not a claim that the new binary compiled.
        h=(root/'007-memcpyh2d.csl').read_text();d=(root/'006-memcpyd2h.csl').read_text();w=(root/'005-memcpy.csl').read_text()
        self.assertIn('input queue 0: data',h);self.assertIn('output queue 0: data',d)
        self.assertIn('cmd color (C22) needs to bind an input queue 1',w)
        self.assertNotIn('@get_ut_id(4)',h+d+w)
        self.assertTrue({2,4}.isdisjoint({0,1}))
if __name__=='__main__':unittest.main()
