import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from cf_agent.night import NightQueue,plan

def settings():
    return {"practice":True,"authorize_paid":True,"count":1,"model":"test-model","language":"cpp",
            "max_usd":"1","input_rate":"1","output_rate":"2","api_key":"mock-key"}

class NightTests(unittest.TestCase):
    def test_confirmation(self):
        d=settings();d["authorize_paid"]=False
        with self.assertRaises(ValueError): plan(d)
    def test_small_budget(self):
        d=settings();d["max_usd"]="0.000001"
        with self.assertRaises(ValueError): plan(d)
    def test_background_draft(self):
        with tempfile.TemporaryDirectory() as tmp:
            q=NightQueue(Path(tmp))
            class Fake:
                def __init__(self,model,budget,key): self.b=budget
                def generate(self,t,l):
                    self.b.reserve("test-model",{"statement":"x"})
                    self.b.settle({"input_tokens":1,"output_tokens":1,"total_tokens":2})
                    return {"code":"int main(){}","explanation":"fixture","proof":"fixture","complexity":"O(1)"}
            with patch("cf_agent.night.public_api",return_value=[{"id":4,"phase":"FINISHED"}]),patch("cf_agent.night.NightProvider",Fake):
                q.start(settings())
                q.thread.join(5)
            state=q.status()
            self.assertEqual(state["status"],"completed")
            self.assertEqual(state["results"][0]["status"],"DRAFT")
            self.assertEqual(q.result("4A")["code"],"int main(){}")
            self.assertNotIn("mock-key",(q.folder/"status.json").read_text())
            self.assertEqual(NightQueue(Path(tmp)).status()["status"],"completed")
    def test_failed_verification(self):
        with tempfile.TemporaryDirectory() as tmp:
            q=NightQueue(Path(tmp))
            with patch("cf_agent.night.public_api",return_value=[]),patch("cf_agent.night.NightProvider") as p:
                q.start(settings())
                q.thread.join(5)
                p.assert_not_called()
            self.assertEqual(q.status()["status"],"failed")
