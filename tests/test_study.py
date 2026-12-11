import json
import tempfile
import unittest
from pathlib import Path
from decimal import Decimal
from unittest.mock import patch
from cf_agent.study import main as study_main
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
            self.assertEqual(Decimal(b.summary()["estimated_usd"]),Decimal("0.000020"))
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

    def test_token_limit_before_call(self):
        with tempfile.TemporaryDirectory() as d:
            c=config()
            c["max_tokens"]=2499
            b=Budget(c,Path(d)/"ledger")
            with self.assertRaises(BudgetExceeded): b.reserve("a",{})
            self.assertEqual(b.calls,0)
    def test_over_reservation_stops(self):
        with tempfile.TemporaryDirectory() as d:
            b=Budget(config(),Path(d)/"ledger")
            b.reserve("a",{})
            with self.assertRaises(BudgetExceeded):
                b.settle({"input_tokens":2001,"output_tokens":1,"total_tokens":2002})
            with self.assertRaises(BudgetExceeded): b.reserve("a",{})
    def test_complete_study_mock(self):
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp)
            p={"models":["a","b"],"language":"cpp","timeout":3,"n":1,"k":1,"repairs":0,"budget":config()}
            p["budget"]["rates_per_million"]["b"]={"input":"1","output":"2"}
            p["budget"]["max_calls"]=10
            p["budget"]["max_tokens"]=25000
            tasks=[{"id":f"{i}A","url":f"https://codeforces.com/problemset/problem/{i}/A","statement":"fixture","dev":[{"input":"1","output":"1"}],"holdout":[{"input":"2","output":"2"}]} for i in range(1,6)]
            (d/"plan.json").write_text(json.dumps(p))
            (d/"manifest.json").write_text(json.dumps({"tasks":tasks}))
            class Fake:
                def __init__(self,model,budget): self.model,self.budget=model,budget
            def fake_trial(t,i,lang,provider,folder,repairs,timeout):
                provider.budget.reserve(provider.model,{"input":"fixture"})
                u={"input_tokens":10,"output_tokens":5,"total_tokens":15}
                provider.budget.settle(u)
                r=row(t["id"],i,provider.model=="b",provider.model=="b")
                r["initial"]["development"]={"compiled":True}
                r.update(repairs=0,calls=[{"kind":"generate","ms":1,"usage":u}],testing_ms=2,elapsed_ms=3)
                return r
            args=["study","--plan",str(d/"plan.json"),"--manifest",str(d/"manifest.json"),"--out",str(d/"out"),"--execute","--practice"]
            with patch("sys.argv",args),patch("cf_agent.study.public_api",return_value=[{"id":i,"phase":"FINISHED"} for i in range(1,6)]),patch("cf_agent.study.Live",Fake),patch("cf_agent.study.trial",fake_trial):
                self.assertEqual(study_main(),0)
            result=json.loads((d/"out"/"comparison.json").read_text())
            self.assertEqual(result["comparisons"][0]["confidence"]["final_pass"]["estimate"],1)
            self.assertEqual(result["budget"]["calls"],10)
            self.assertFalse((d/"out"/"incomplete.json").exists())
