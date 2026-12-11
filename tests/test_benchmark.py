import json
import tempfile
import unittest
from pathlib import Path
from cf_agent.benchmark import pass_at_k, aggregate, trial, validate, DEFAULT
from cf_agent.testing import CompilationError

class BenchmarkTests(unittest.TestCase):
    def test_estimator(self):
        self.assertAlmostEqual(pass_at_k(5,2,1),.4)
        self.assertAlmostEqual(pass_at_k(5,2,2),.7)
        self.assertEqual(pass_at_k(2,1,2),1)
        self.assertEqual(pass_at_k(2,0,2),0)
        with self.assertRaises(ValueError): pass_at_k(1,1,2)
    def test_manifest(self):
        self.assertEqual(len(validate(json.loads(DEFAULT.read_text()))),3)
    def test_holdout_never_feedback(self):
        t={"id":"x","dev":[{"input":"dev","output":"ok"}],"holdout":[{"input":"secret","output":"ok"}]}
        seen=[]
        def provider(kind,task,language,index,code,feedback):
            seen.append((kind,feedback))
            return ("bad" if kind=="generate" else "good"),None
        def runner(path,inputs,timeout):
            return [{"stdout":"ok" if path.read_text()=="good" else "wrong","stderr":"","status":"OK"} for x in inputs]
        with tempfile.TemporaryDirectory() as d:
            r=trial(t,0,"cpp",provider,Path(d)/"trial",1,3,runner)
            self.assertFalse(r["initial"]["holdout"]["passed"])
            self.assertTrue(r["final"]["holdout"]["passed"])
            self.assertNotIn("secret",json.dumps(seen))
            m=aggregate([r],1,1)
            self.assertEqual(m["pass_at_1"],0)
            self.assertEqual(m["repair_success_rate"],1)
            self.assertIsNone(m["token_usage"]["total_tokens"])
    def test_holdout_failure_does_not_trigger_repair(self):
        t={"id":"x","dev":[{"input":"dev","output":"ok"}],"holdout":[{"input":"secret","output":"ok"}]}
        def provider(kind,*args):
            self.assertEqual(kind,"generate")
            return "code",None
        def runner(path,inputs,timeout):
            return [{"stdout":"ok" if x=="dev" else "bad","stderr":"","status":"OK"} for x in inputs]
        with tempfile.TemporaryDirectory() as d:
            r=trial(t,0,"cpp",provider,Path(d)/"trial",2,3,runner)
            self.assertEqual(r["repairs"],0)
            self.assertFalse(r["final"]["holdout"]["passed"])
            self.assertIsNone(aggregate([r],1,2)["repair_success_rate"])
