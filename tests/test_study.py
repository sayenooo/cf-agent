import json
import tempfile
import unittest
from pathlib import Path
from cf_agent.budget import Budget,BudgetExceeded
from cf_agent.statistics_eval import confidence,compare_models
from cf_agent.study import validate_plan

def config():
    return {"max_calls":2,"max_tokens":5000,"max_usd":"1","reserve_input_tokens":2000,
            "max_output_tokens":500,"rates_per_million":{"a":{"input":"1","output":"2"}}}

def row(t,i,b,f):
    return {"task":str(t),"sample":i,"initial":{"holdout":{"passed":b}},"final":{"holdout":{"passed":f}}}

class StudyTests(unittest.TestCase):
    def test_reservation_and_settlement(self):
        with tempfile.TemporaryDirectory() as d:
            b=Budget(config(),Path(d)/"ledger")
            b.reserve("a",{"input":"x"})
            b.settle({"input_tokens":10,"output_tokens":5,"total_tokens":15})
            self.assertEqual(b.summary()["accounted_tokens"],15)
            self.assertEqual(b.summary()["estimated_usd"],"0.000020")
            b.reserve("a",{})
            b.settle({"input_tokens":10,"output_tokens":5,"total_tokens":15})
            with self.assertRaises(BudgetExceeded): b.reserve("a",{})
    def test_usd_cap(self):
        with tempfile.TemporaryDirectory() as d:
            c=config();c["max_usd"]="0.0001"
            b=Budget(c,Path(d)/"ledger")
            with self.assertRaises(BudgetExceeded): b.reserve("a",{})
            self.assertEqual(b.calls,0)
    def test_unknown_usage(self):
        with tempfile.TemporaryDirectory() as d:
            b=Budget(config(),Path(d)/"ledger")
            b.reserve("a",{})
            with self.assertRaises(BudgetExceeded): b.settle(None)
            with self.assertRaises(BudgetExceeded): b.reserve("a",{})
            self.assertEqual(b.tokens,2500)
    def test_bootstrap(self):
        a=[row(t,0,t%2==0,True) for t in range(6)]
        c=confidence(a,1,reps=100)
        self.assertEqual(c["final_pass"]["estimate"],1)
        self.assertTrue(c["final_pass"]["degenerate"])
        self.assertEqual(c,confidence(a,1,reps=100))
        self.assertIsNone(confidence(a[:2],1,reps=100)["pass_at_1"]["low"])
    def test_paired(self):
        a=[row(t,0,False,False) for t in range(6)]
        b=[row(t,0,True,True) for t in range(6)]
        self.assertEqual(compare_models(a,b,1,reps=100)["final_pass"]["estimate"],1)
        with self.assertRaises(ValueError): compare_models(a,b[:-1],1,reps=100)
    def test_plan(self):
        p={"models":["a"],"language":"cpp","timeout":3,"n":1,"k":1,"repairs":1,"budget":config()}
        self.assertTrue(validate_plan(p,[{}])["full_worst_case_fits"])
        self.assertFalse(validate_plan(p,[{},{}])["full_worst_case_fits"])
