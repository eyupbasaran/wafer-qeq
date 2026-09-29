import unittest
import numpy as np
import verify as v

def wire(ticks,padding=0):
 out=np.zeros(30,dtype='<u4')
 for i,t in enumerate(ticks):
  for j in range(3):out[3*i+j]=np.uint32(((t>>(16*j))&65535)|padding)
 return out

class Tests(unittest.TestCase):
 def test_begin_pairs_and_gaps(self):
  x=v.decode(wire([100,110,112,132,135,165,169,209,214,264]),0)
  self.assertEqual(x['pairs'],[10,20,30,40,50]);self.assertEqual(x['between_pair_gaps'],[2,3,4,5])
  self.assertEqual(x['first_to_last_stamp_cycles'],164);self.assertEqual(x['excluded_between_pair_cycles'],14)
 def test_step_and_upper_padding(self):
  a=wire([10,12,15,19,20,25]);b=a|np.uint32(0xbeef0000)
  self.assertEqual(v.decode(a,1),v.decode(b,1));self.assertEqual(v.decode(b,1)['pairs'],[2,4,5,0,0])
 def test_48bit_wrap(self):
  x=v.decode(wire([v.MOD-5,v.MOD-2,v.MOD-1,2,4,8]),2)
  self.assertEqual(x['pairs'],[3,3,4,0,0]);self.assertEqual(x['first_to_last_stamp_cycles'],13)
 def test_unused_lower_clock_rejected(self):
  a=wire([10,12,15,19,20,25]);a[18]=1
  with self.assertRaises(ValueError):v.decode(a,1)
 def test_zero_and_reverse_rejected(self):
  for times in ([1,1,2,3,4,5],[5,4,6,7,8,9]):
   with self.assertRaises(ValueError):v.decode(wire(times),1)
 def test_aggregate_and_missing_entry(self):
  begin=v.decode(wire([1,2,3,5,6,9,10,14,15,20]),0)
  step=v.decode(wire([1,2,3,5,6,9]),1);rows=[begin]+[step]*24
  got=v.aggregate(rows);self.assertEqual(got['processing'],84);self.assertEqual(got['metadata_and_entry_validation'],25)
  self.assertEqual(got['reset'],50);self.assertEqual(got['sum_of_measured_segments'],159)
  with self.assertRaises(ValueError):v.aggregate(rows[:-1])

if __name__=='__main__':unittest.main()
