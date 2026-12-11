import json
import tempfile
import unittest
from pathlib import Path
from cf_agent.ablation import list_studies
from cf_agent import __version__

class ReleaseTests(unittest.TestCase):
    def test_version(self):
        self.assertEqual(__version__,"1.0.0rc1")
    def test_study_discovery(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            d=root/"completed";d.mkdir()
            report={"models":{"model-a":{"confidence":{},"metrics":{}}},"comparisons":[],"budget":{}}
            (d/"comparison.json").write_text(json.dumps(report))
            self.assertEqual(list_studies(root)[0]["id"],"completed")
            (d/"incomplete.json").write_text("{}")
            self.assertEqual(list_studies(root),[])
