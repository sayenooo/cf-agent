import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from cf_agent.cloud_practice import configuration,run_batch
from cf_agent.study import validate_plan

class CloudPracticeTests(unittest.TestCase):
    def test_budget_preflight(self):
        p=configuration("test",3,"cpp",1,"1","1","2")
        preview=validate_plan(p,[{}, {}, {}])
        self.assertEqual(preview["maximum_calls"],6)
        self.assertTrue(preview["full_worst_case_fits"])
        p["budget"]["max_usd"]="0.00001"
        self.assertFalse(validate_plan(p,[{}, {}, {}])["full_worst_case_fits"])
    def test_invalid_count_and_repair(self):
        for n,r in [(0,1),(32,1),(1,3)]:
            with self.assertRaises(ValueError):
                configuration("test",n,"cpp",r,"1","1","2")
    def test_incomplete_checkpoint(self):
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)
            with patch("cf_agent.cloud_practice.trial",side_effect=RuntimeError("not saved")):
                with self.assertRaises(RuntimeError):
                    run_batch(out,[{"id":"4A"}],{"language":"cpp","repairs":1,"timeout":3},None)
            self.assertIn("RuntimeError",(out/"incomplete.json").read_text())
            self.assertFalse((out/"metrics.json").exists())
