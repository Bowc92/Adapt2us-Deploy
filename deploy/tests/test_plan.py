import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from plan import plan,build_report,GATES

class PlannerTest(unittest.TestCase):
    def setUp(self):
        self.target={"product":"crm","host":"crm.example.org","repository":"owner/crm",
                     "branch":"main","root":"cloud","provider":"workers","project":"crm",
                     "owner":"wrangler_manual"}
        self.evidence={**dict.fromkeys(GATES,True),"commit":"a"*40,"target":dict(self.target),
                       "additional_cost_cents":0,"rollback_reference":"prior-version"}
    def test_default_block(self):
        self.assertEqual(plan(self.target)["status"],"blocked")
        self.assertEqual(plan(self.target)["commands"],[])
    def test_ready_not_executed(self):
        r=plan(self.target,self.evidence)
        self.assertEqual(r["status"],"ready_for_independent_review")
        self.assertFalse(r["executed"])
        self.assertEqual(r["commands"][0][-1],"crm")
    def test_every_gate_required(self):
        for gate in GATES:
            self.assertEqual(plan(self.target,{**self.evidence,gate:False})["status"],"blocked")
    def test_cost_and_evidence_bound(self):
        for e in ({**self.evidence,"additional_cost_cents":1},{**self.evidence,"additional_cost_cents":False},
                  {**self.evidence,"target":{}},{**self.evidence,"commit":"main"}):
            self.assertEqual(plan(self.target,e)["commands"],[])
    def test_path_and_project_injection(self):
        for change in ({"root":"../other"},{"root":"C:/other"},{"project":"--bad"},{"owner":["cloudflare_git","github_actions"]}):
            t={**self.target,**change}
            self.assertEqual(plan(t,{**self.evidence,"target":t})["commands"],[])
    def test_duplicate_target(self):
        with self.assertRaises(ValueError):
            build_report({"version":1,"targets":[self.target,self.target]}, {})
    def test_git_owner_no_duplicate_command(self):
        t={**self.target,"owner":"cloudflare_git"}
        self.assertEqual(plan(t,{**self.evidence,"target":t})["commands"],[])
    def test_pages_output_required(self):
        t={**self.target,"provider":"pages"}
        self.assertEqual(plan(t,{**self.evidence,"target":t})["status"],"blocked")
        t["output"]="dist"
        self.assertEqual(plan(t,{**self.evidence,"target":t})["commands"][0][-1],"main")
