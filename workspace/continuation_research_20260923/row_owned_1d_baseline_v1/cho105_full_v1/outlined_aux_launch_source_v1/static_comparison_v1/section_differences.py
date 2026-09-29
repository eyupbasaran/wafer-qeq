"""Explain whole-ELF differences without reclassifying the static-size result."""
import json
import audit as a
def main():
 p=a.HERE/'result-v2/result.json';r=a.read(p)
 a.need(r['status']=='PASS_MATCHED_STATIC_COMPARISON_COMPLETED','Completed matched static audit')
 plan=a.raw(a.HERE.parent/'PLAN.md')
 a.need(b'at least 25% reduction' in plan,'Preserved prospective25% criterion')
 rows=[]
 for row in r['owners']:
  x=a.PARENT/'attempt-v1/retrieved/build'/row['parent_file'];y=a.CHILD/'attempt-v1/retrieved/build'/row['outlined_file']
  for path in (x,y):a.need(a.identity(a.raw(path))==r['inputs'][str(path)],'Previously authenticated ELF')
  xs,ys=a.sections(a.raw(x)),a.sections(a.raw(y))
  names=sorted(set(xs)|set(ys))
  differences={n:dict(parent=xs.get(n),outlined=ys.get(n)) for n in names if xs.get(n)!=ys.get(n)}
  rows.append(dict(owner=row['owner'],whole_ELF_bytes_identical=row['entire_ELF_bytes_identical'],different_sections=differences))
 for path,pin in a.TRACK.items():a.need(a.identity(path.read_bytes())==pin,'Stable input')
 result=dict(status='PASS_ELF_DIFFERENCE_DESCRIPTION_ONLY',static_result=a.identity(p.read_bytes()),prospective_plan=a.identity(plan),
  identical_whole_ELF_count=sum(row['whole_ELF_bytes_identical'] for row in rows),compute_ELF_count=35,
  different_section_names=sorted({n for row in rows for n in row['different_sections']}),owners=rows,
  no_runtime_or_new_compilation=True,all_allocated_low_sections_unchanged=r['all35_allocated_section_records_and_payloads_identical'])
 with (a.HERE/'result-v2/section-differences.json').open('x') as f:json.dump(result,f,indent=2)
 print(json.dumps({k:v for k,v in result.items() if k!='owners'},indent=2))
if __name__=='__main__':main()
