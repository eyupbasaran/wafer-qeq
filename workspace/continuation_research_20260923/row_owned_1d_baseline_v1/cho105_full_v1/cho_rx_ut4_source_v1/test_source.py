"""Source contracts and in-flight resource census only; no native emulation."""
import re,unittest
import derive as d

def body(s,name):
 matches=re.findall(r'fn '+name+r'\(base: u16\) void \{(.*?)\n\}',s,re.S)
 if len(matches)!=1:raise ValueError('Unique helper')
 return matches[0]
def microthread(s,name):return int(re.search(r'const '+name+r' = @get_ut_id\((\d+)\);',s).group(1))
def census(s):
 answer={}
 for direction in ('west','east','north','south'):
  b=body(s,'exchange_recv_'+direction);ids=re.findall(r'\.ut_id = (\w+)',b)
  if ids:
   if ids!=['exchange_in_ut','exchange_in_ut']:raise ValueError('Complete consistent receive overrides')
   u=microthread(s,'exchange_in_ut')
  else:u=int(re.search(r'const iq_recv_'+direction+r' = @get_input_queue\((\d+)\)',s).group(1))
  answer[direction]=u
 return answer
class Source(unittest.TestCase):
 def test_exact_two_parents_and_artifacts(self):
  for variant in d.VARIANTS:
   meta,old,new,carried=d.collect(variant)
   self.assertEqual(len(old),39);self.assertEqual(set(carried),d.ARTIFACTS)
   self.assertEqual(new['kernel.csl'].replace(d.NEWDECL,d.DECL).replace(d.NEWLOAD,d.LOAD).replace(d.NEWMOV,d.MOV),old['kernel.csl'])
   self.assertTrue(all(new[n]==old[n] for n in old if n!='kernel.csl'))
 def test_old_collision_new_all_directions(self):
  for v in d.VARIANTS:
   _,old,new,_=d.collect(v);s=old['kernel.csl'].decode();t=new['kernel.csl'].decode()
   self.assertEqual(census(s),dict(west=2,east=4,north=6,south=5))
   self.assertEqual(census(t),{n:4 for n in ('west','east','north','south')})
   self.assertEqual(microthread(t,'exchange_out_ut'),2)
   self.assertIn('@activate(SEND_TASK); @activate(RECV_TASK);',t)
 def test_destination_is_memory_only_and_source_override(self):
  for v in d.VARIANTS:
   _,_,new,_=d.collect(v);s=new['kernel.csl'].decode()
   for direction in ('west','east','north','south'):
    b=body(s,'exchange_recv_'+direction)
    self.assertIn('@load_to_dsr(exchange_dest_dsr_recv,',b)
    lines=[x for x in b.splitlines() if '@load_to_dsr(exchange_dest_dsr_recv,' in x]
    self.assertEqual(len(lines),1);self.assertNotIn('.ut_id',lines[0])
    self.assertIn('.activate = RECV_TASK, .ut_id = exchange_in_ut',b)
 def test_partial_or_double_correction_rejected(self):
  old=d.collect('abi6')[1]['kernel.csl'];new=d.correct(old)
  for invalid in (new,old.replace(d.LOAD,d.NEWLOAD,1),old.replace(d.MOV,b'// missing receive',1)):
   with self.assertRaises(ValueError):d.correct(invalid)
  with self.assertRaises(ValueError):census(new.decode().replace('.ut_id = exchange_in_ut','.ut_id = exchange_out_ut',1))
 def test_serial_receive_and_retirement_not_changed(self):
  for v in d.VARIANTS:
   _,old,new,_=d.collect(v);s=new['kernel.csl'].decode()
   self.assertIn('if (exchange_send_retired and exchange_recv_retired)',s)
   self.assertIn('!exchange_send_retired or !exchange_recv_retired',s)
   self.assertIn('exchange_recv_state == 0',s);self.assertIn('exchange_recv_state == 1',s)
   for marker in ('task exchange_recv_task()','task exchange_stage_task()','fn begin_exact_gather()'):
    a=s.index(marker);b=s.index('\n}',a)+2
    o=old['kernel.csl'].decode();oa=o.index(marker);ob=o.index('\n}',oa)+2
    self.assertEqual(s[a:b],o[oa:ob])
 def test_collective_and_memcpy_phase_resources(self):
  for v in d.VARIANTS:
   _,_,new,_=d.collect(v);s=new['kernel.csl'].decode()
   self.assertIn('.input_queues = [1]u16{3}, .output_queues = [1]u16{6}',s)
   self.assertTrue({2,4}.isdisjoint({0,1,3,6}))
   self.assertEqual(s.count('.activate = SEND_TASK, .ut_id = exchange_out_ut'),4)
   self.assertEqual(s.count(d.NEWMOV.decode()),4)
if __name__=='__main__':unittest.main()
