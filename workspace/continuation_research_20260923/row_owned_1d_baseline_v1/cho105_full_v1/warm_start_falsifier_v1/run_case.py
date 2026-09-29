"""Reuse qualified capture runner; change only explicit warm initializations."""
import argparse
import adapter,prepare

def main(expected,case_id):
 p=prepare.verify(expected);prepare.helpers();seeds=prepare.archive(prepare.checked(p['seeds']))
 adapter.need(set(seeds)=={'q','s','t'},'Only own previous endpoints')
 old=adapter.load(*adapter.PINS['additional_runner'],'warm_capture_runner')
 old.HERE=prepare.HERE;old.__file__=__file__;old.prepare=prepare
 old.projected=lambda plan,policy,guard:adapter.projected(plan,seeds['q'],guard)
 old.auxiliary=lambda plan:adapter.auxiliary(plan,seeds['s'],seeds['t'])
 return old.main(expected,case_id)
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--plan-sha256',required=True);a.add_argument('--case-id',choices=[c['case_id'] for c in prepare.CASES],required=True);x=a.parse_args();raise SystemExit(main(x.plan_sha256,x.case_id))
